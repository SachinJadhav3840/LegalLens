import json
import logging
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

RULES_FILE = Path(__file__).parent.parent / "rules" / "legal_rules.json"


class RuleEngine:
    """Loads versioned rules and evaluates package declarations."""

    def __init__(self, rules_file: Path = RULES_FILE):
        self.rules_file = rules_file
        self._load_rules()

    def _load_rules(self):
        with open(self.rules_file, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.version = data.get("version", "unknown")
        self.rules: List[Dict[str, Any]] = data.get("rules", [])

        logger.info(
            "Loaded %s rules — version %s",
            len(self.rules),
            self.version,
        )

    def evaluate(
        self,
        declarations: Dict[str, Any],
        product_category: str = "general",
    ) -> Dict[str, Any]:

        findings = []

        for rule in self.rules:

            if rule.get("category") == "ecommerce_only":
                continue

            effective_from = rule.get("effective_from")

            if effective_from:
                try:
                    if date.fromisoformat(effective_from) > date.today():
                        continue
                except ValueError:
                    logger.warning(
                        "Invalid effective_from date for rule %s",
                        rule.get("rule_id"),
                    )

            findings.append(self._evaluate_rule(rule, declarations))

        return {
            "rule_version": self.version,
            "overall_status": self._overall_status(findings),
            "compliance_score": self._compliance_score(findings),
            "findings": findings,
        }

    def _evaluate_rule(
        self,
        rule: Dict[str, Any],
        declarations: Dict[str, Any],
    ) -> Dict[str, Any]:

        field = rule["field"]
        entry = self._get_field_entry(rule, declarations)
        value = self._get_field_value(rule, declarations)

        validation = rule.get("validation", {})
        validation_type = validation.get("type")

        status = "REVIEW"
        reason = "Manual verification required"
        confidence = 0.0

        if validation_type == "presence":

            if value is None:
                if rule.get("required", True):
                    status = "REVIEW"
                    reason = (
                        "Declaration not detected in the uploaded image. "
                        "Other package sides may contain this information."
                    )
                else:
                    status = "REVIEW"
                    reason = (
                        "Optional or conditional declaration not detected. "
                        "Its applicability needs verification."
                    )

            elif self._requires_review(entry):
                status = "REVIEW"
                reason = (
                    "Declaration detected, but extraction needs verification"
                )
                confidence = self._confidence_of(entry)

            else:
                status = "PASS"
                reason = "Declaration detected"
                confidence = self._confidence_of(entry)

        elif validation_type == "quantity_format":

            quantity = declarations.get("net_quantity") or {}

            if quantity.get("value") is None:
                status = "REVIEW"
                reason = "Net quantity not detected in uploaded image"

            elif self._requires_review(quantity):
                status = "REVIEW"
                reason = "Net quantity detected but needs manual verification"
                confidence = self._confidence_of(quantity)

            elif not quantity.get("valid_unit", False):
                status = "REVIEW"
                reason = (
                    "Quantity detected, but its unit needs manual verification"
                )
                confidence = self._confidence_of(quantity)

            else:
                status = "PASS"
                reason = "Net quantity detected with a recognized unit"
                confidence = self._confidence_of(quantity)

        elif validation_type == "mrp_with_tax_statement":

            mrp = declarations.get("mrp") or {}

            if mrp.get("value") is None:
                status = "REVIEW"
                reason = "MRP not detected in uploaded image"

            elif self._requires_review(mrp):
                status = "REVIEW"
                reason = (
                    "Price detected, but it needs confirmation as the "
                    "declared retail sale price"
                )
                confidence = self._confidence_of(mrp)

            elif not mrp.get("inclusive_of_taxes"):
                status = "REVIEW"
                reason = (
                    "'Inclusive of all taxes' statement not detected; "
                    "manual verification required"
                )
                confidence = self._confidence_of(mrp)

            else:
                status = "PASS"
                reason = "MRP and inclusive-tax statement detected"
                confidence = self._confidence_of(mrp)

        elif validation_type == "consumer_care_contact":

            care = declarations.get("consumer_care") or {}

            if not care.get("present"):
                status = "REVIEW"
                reason = (
                    "Consumer care details not detected in uploaded image. "
                    "Check other package sides."
                )

            elif self._requires_review(care):
                status = "REVIEW"
                reason = "Consumer care extraction needs verification"
                confidence = self._confidence_of(care)

            elif not (care.get("email") or care.get("phone")):
                status = "REVIEW"
                reason = (
                    "Consumer care wording detected, but contact details "
                    "need verification"
                )
                confidence = self._confidence_of(care)

            else:
                status = "PASS"
                reason = "Consumer care contact detected"
                confidence = self._confidence_of(care)

        elif validation_type == "usp_format":

            usp = declarations.get("unit_sale_price") or {}
            mrp = declarations.get("mrp") or {}

            if usp.get("value") is None:
                status = "REVIEW"
                reason = (
                    "Unit sale price not detected. Its applicability "
                    "needs to be checked before deciding compliance."
                )

            elif self._requires_review(usp):
                status = "REVIEW"
                reason = "Unit sale price detected but needs verification"
                confidence = self._confidence_of(usp)

            elif (
                mrp.get("value") is not None
                and usp.get("value") == mrp.get("value")
            ):
                status = "NOT_APPLICABLE"
                reason = "Unit sale price equals MRP"

            else:
                status = "REVIEW"
                reason = (
                    "Unit sale price detected; verify applicability "
                    "and declaration format"
                )
                confidence = self._confidence_of(usp)

        elif validation_type == "font_size_review":

            status = "REVIEW"
            reason = (
                "Font size measurement requires a calibrated reference "
                "and manual verification"
            )

        elif validation_type == "skip_for_retail":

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

    @staticmethod
    def _requires_review(entry):

        if not isinstance(entry, dict):
            return False

        return bool(
            entry.get("requires_review")
            or entry.get("partial_date")
        )

    def _get_field_entry(self, rule, declarations):

        fields = [rule["field"]] + rule.get("also_accepts", [])

        for field in fields:

            entry = declarations.get(field)

            if isinstance(entry, dict):
                if entry.get("value") is not None:
                    return entry

                if entry.get("present"):
                    return entry

            elif entry is not None:
                return entry

        return None

    def _get_field_value(self, rule, declarations):

        entry = self._get_field_entry(rule, declarations)

        if entry is None:
            return None

        if isinstance(entry, dict):
            if entry.get("value") is not None:
                return entry

            if entry.get("present"):
                return entry

            return None

        return entry

    @staticmethod
    def _confidence_of(entry):

        if not isinstance(entry, dict):
            return 0.0

        try:
            return float(entry.get("confidence", 0.0))
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _stringify_value(value):

        if value is None:
            return None

        if isinstance(value, dict):
            return value.get("value")

        return str(value)

    def _overall_status(self, findings):

        if not findings:
            return "REVIEW"

        statuses = [finding["status"] for finding in findings]

        if "VIOLATION" in statuses:
            return "VIOLATION"

        if "REVIEW" in statuses:
            return "REVIEW"

        if all(status == "NOT_APPLICABLE" for status in statuses):
            return "NOT_APPLICABLE"

        return "PASS"

    def _compliance_score(self, findings):

        weights = {
            "PASS": 1.0,
            "REVIEW": 0.5,
            "VIOLATION": 0.0,
            "NOT_APPLICABLE": None,
        }

        scores = [
            weights.get(finding["status"])
            for finding in findings
            if weights.get(finding["status"]) is not None
        ]

        if not scores:
            return 0.0

        return round(sum(scores) / len(scores) * 100, 2)