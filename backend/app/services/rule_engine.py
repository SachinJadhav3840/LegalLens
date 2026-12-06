import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import date
import logging

logger = logging.getLogger(__name__)

RULES_FILE = Path(__file__).parent.parent / "rules" / "legal_rules.json"


class RuleEngine:
    """Loads versioned rules from JSON and evaluates declarations."""

    def __init__(self, rules_file: Path = RULES_FILE):
        self.rules_file = rules_file
        self._load_rules()

    def _load_rules(self):
        with open(self.rules_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.version = data.get("version", "unknown")
        self.rules: List[Dict[str, Any]] = data.get("rules", [])
        logger.info(f"Loaded {len(self.rules)} rules — version {self.version}")

    def evaluate(self, declarations: Dict[str, Any],
                 product_category: str = "general") -> Dict[str, Any]:
        findings = []

        for rule in self.rules:
            # Skip e-commerce-only rules for retail inspection
            if rule.get("category") == "ecommerce_only":
                continue

            # Skip rules whose effective_from is in the future
            eff = rule.get("effective_from")
            if eff:
                try:
                    if date.fromisoformat(eff) > date.today():
                        continue
                except ValueError:
                    pass

            finding = self._evaluate_rule(rule, declarations)
            findings.append(finding)

        overall = self._overall_status(findings)
        score = self._compliance_score(findings)

        return {
            "rule_version": self.version,
            "overall_status": overall,
            "compliance_score": score,
            "findings": findings,
        }

    # ------------------------------------------------------------
    # Per-rule evaluation
    # ------------------------------------------------------------
    def _evaluate_rule(self, rule: Dict[str, Any], decl: Dict[str, Any]) -> Dict[str, Any]:
        field = rule["field"]
        value = self._get_field_value(rule, decl)

        validation = rule.get("validation", {})
        vtype = validation.get("type")

        status = "REVIEW"
        reason = ""
        confidence = 0.0

        if vtype == "presence":
            if value is None:
                if rule.get("required", True):
                    status = "VIOLATION"
                    reason = f"'{rule['rule_name']}' not detected on package"
                else:
                    status = "NOT_APPLICABLE"
                    reason = "Not applicable"
            else:
                status = "PASS"
                confidence = self._confidence_of(rule, decl)

        elif vtype == "quantity_format":
            q = decl.get("net_quantity") or {}
            if q.get("value") is None:
                status = "VIOLATION"
                reason = "Net quantity not detected"
            elif not q.get("valid_unit", False):
                status = "VIOLATION"
                reason = f"Non-standard unit: {q.get('unit')}"
            else:
                status = "PASS"
                confidence = float(q.get("confidence", 0.0))

        elif vtype == "mrp_with_tax_statement":
            mrp = decl.get("mrp") or {}
            if mrp.get("value") is None:
                status = "VIOLATION"
                reason = "MRP not detected"
            elif not mrp.get("inclusive_of_taxes"):
                status = "REVIEW"
                reason = "'Inclusive of all taxes' statement not detected"
                confidence = float(mrp.get("confidence", 0.0))
            else:
                status = "PASS"
                confidence = float(mrp.get("confidence", 0.0))

        elif vtype == "consumer_care_contact":
            cc = decl.get("consumer_care") or {}
            if not cc.get("present"):
                status = "VIOLATION"
                reason = "Consumer care details not detected"
            elif not (cc.get("email") or cc.get("phone")):
                status = "REVIEW"
                reason = "Consumer care keyword found but no email/phone"
                confidence = float(cc.get("confidence", 0.0))
            else:
                status = "PASS"
                confidence = float(cc.get("confidence", 0.0))

        elif vtype == "usp_format":
            usp = decl.get("unit_sale_price") or {}
            mrp = decl.get("mrp") or {}
            if usp.get("value") is None:
                status = "NOT_APPLICABLE"
                reason = "USP not declared (optional unless MRP != USP)"
            elif mrp.get("value") and usp.get("value") == mrp.get("value"):
                status = "NOT_APPLICABLE"
                reason = "USP equals MRP — declaration not required"
            else:
                status = "PASS"
                confidence = float(usp.get("confidence", 0.0))

        elif vtype == "font_size_review":
            status = "REVIEW"
            reason = "Font size measurement requires calibrated reference — manual review"

        elif vtype == "skip_for_retail":
            status = "NOT_APPLICABLE"
            reason = "Rule applies to e-commerce listings only"

        return {
            "rule_id": rule["rule_id"],
            "rule_name": rule["rule_name"],
            "legal_reference": rule.get("legal_reference"),
            "severity": rule.get("severity", "MEDIUM"),
            "field": field,
            "status": status,
            "reason": reason,
            "confidence": confidence,
            "detected_value": self._stringify_value(value),
        }

    # ------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------
    def _get_field_value(self, rule, decl):
        fields = [rule["field"]] + rule.get("also_accepts", [])
        for f in fields:
            entry = decl.get(f)
            if entry:
                if isinstance(entry, dict) and entry.get("value"):
                    return entry
                if isinstance(entry, dict) and entry.get("present"):
                    return entry
        return None

    def _confidence_of(self, rule, decl):
        v = self._get_field_value(rule, decl)
        if isinstance(v, dict):
            return float(v.get("confidence", 0.0))
        return 0.0

    def _stringify_value(self, v):
        if v is None:
            return None
        if isinstance(v, dict):
            return v.get("value")
        return str(v)

    def _overall_status(self, findings):
        statuses = [f["status"] for f in findings]
        if "VIOLATION" in statuses:
            return "VIOLATION"
        if "REVIEW" in statuses:
            return "REVIEW"
        if all(s == "NOT_APPLICABLE" for s in statuses):
            return "NOT_APPLICABLE"
        return "PASS"

    def _compliance_score(self, findings):
        weights = {"PASS": 1.0, "REVIEW": 0.5, "VIOLATION": 0.0, "NOT_APPLICABLE": None}
        scores = []
        for f in findings:
            w = weights.get(f["status"])
            if w is not None:
                scores.append(w)
        if not scores:
            return 0.0
        return round(sum(scores) / len(scores) * 100, 2)