
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import json
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

RULES_FILE = Path(__file__).parent.parent / "rules" / "legal_rules.json"

router = APIRouter(prefix="/api/v1/rules", tags=["Rules"])


class RuleCreate(BaseModel):
    rule_id: str
    rule_name: str
    field: str
    legal_reference: str
    severity: str = "MEDIUM"
    category: str = "mandatory"
    required: bool = True
    validation: Dict[str, Any] = Field(
        default_factory=lambda: {"type": "presence"}
    )
    also_accepts: Optional[List[str]] = None
    effective_from: Optional[str] = None


def _load():
    if not RULES_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail="Legal rules file not found"
        )

    try:
        with open(RULES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        logger.exception("Invalid JSON in legal rules file")
        raise HTTPException(
            status_code=500,
            detail="Legal rules file contains invalid JSON"
        )


def _save(data):
    try:
        with open(RULES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError:
        logger.exception("Could not save legal rules")
        raise HTTPException(
            status_code=500,
            detail="Could not save legal rules"
        )


@router.get("")
async def list_rules():
    data = _load()

    return {
        "version": data.get("version"),
        "last_updated": data.get("last_updated"),
        "rules": data.get("rules", []),
    }


@router.post("")
async def create_rule(rule: RuleCreate):
    data = _load()

    existing_ids = {
        r["rule_id"] for r in data.get("rules", [])
    }

    if rule.rule_id in existing_ids:
        raise HTTPException(
            status_code=400,
            detail=f"Rule ID '{rule.rule_id}' already exists"
        )

    new_rule = rule.model_dump(exclude_none=True)
    data.setdefault("rules", []).append(new_rule)

    _save(data)

    logger.info("Rule added: %s", rule.rule_id)

    return new_rule


@router.delete("/{rule_id}")
async def delete_rule(rule_id: str):
    data = _load()
    rules = data.get("rules", [])

    filtered = [
        rule for rule in rules
        if rule["rule_id"] != rule_id
    ]

    if len(filtered) == len(rules):
        raise HTTPException(
            status_code=404,
            detail=f"Rule '{rule_id}' not found"
        )

    data["rules"] = filtered
    _save(data)

    logger.info("Rule deleted: %s", rule_id)

    return {"deleted": rule_id}
