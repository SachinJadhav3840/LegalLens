import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import threading

STORE_PATH = Path("./data/inspections.json")
LOCK = threading.Lock()


class InspectionStore:
    """Simple JSON-file-backed store for inspections"""

    def __init__(self):
        STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not STORE_PATH.exists():
            STORE_PATH.write_text("[]", encoding="utf-8")

    def _read(self) -> List[Dict[str, Any]]:
        try:
            return json.loads(STORE_PATH.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _write(self, data: List[Dict[str, Any]]) -> None:
        STORE_PATH.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with LOCK:
            data = self._read()
            record = {
                "id": str(uuid.uuid4()),
                "created_at": datetime.now().isoformat(),
                **payload,
            }
            data.append(record)
            self._write(data)
            return record

    def list_all(self) -> List[Dict[str, Any]]:
        return self._read()

    def get(self, inspection_id: str) -> Optional[Dict[str, Any]]:
        for item in self._read():
            if item["id"] == inspection_id:
                return item
        return None

    def delete(self, inspection_id: str) -> bool:
        with LOCK:
            data = self._read()
            filtered = [d for d in data if d["id"] != inspection_id]
            if len(filtered) == len(data):
                return False
            self._write(filtered)
            return True

    def clear_all(self) -> int:
        with LOCK:
            data = self._read()
            count = len(data)
            self._write([])
            return count

    def attach_report(self, inspection_id: str, pdf_path: str = None,
                      docx_path: str = None) -> bool:
        """Attach a generated report path to an inspection record."""
        with LOCK:
            data = self._read()
            for item in data:
                if item["id"] == inspection_id:
                    item.setdefault("reports", {})
                    if pdf_path:
                        item["reports"]["pdf_path"] = pdf_path
                    if docx_path:
                        item["reports"]["docx_path"] = docx_path
                    self._write(data)
                    return True
            return False

    def update_annotated_url(self, inspection_id: str, url: str) -> bool:
        """Update the annotated image URL for an inspection."""
        with LOCK:
            data = self._read()
            for item in data:
                if item["id"] == inspection_id:
                    item["annotated_image_url"] = url
                    self._write(data)
                    return True
            return False

    def summary(self) -> Dict[str, Any]:
        data = self._read()
        total = len(data)
        compliant = sum(1 for d in data if d.get("overall_status") == "PASS")
        violations = sum(1 for d in data if d.get("overall_status") == "VIOLATION")
        pending = sum(1 for d in data if d.get("overall_status") == "REVIEW")

        violation_types: Dict[str, int] = {}
        for d in data:
            for v in d.get("violations", []):
                vtype = v.get("type", v.get("rule_name", "Unknown"))
                violation_types[vtype] = violation_types.get(vtype, 0) + 1

        category_counts: Dict[str, int] = {}
        for d in data:
            cat = d.get("product_category", "Unknown") or "Unknown"
            category_counts[cat] = category_counts.get(cat, 0) + 1

        trends: Dict[str, int] = {}
        for d in data:
            day = d.get("created_at", "")[:10]
            if day:
                trends[day] = trends.get(day, 0) + 1

        return {
            "total": total,
            "compliant": compliant,
            "violations": violations,
            "pending": pending,
            "compliance_rate": round((compliant / total * 100), 2) if total else 0,
            "violations_by_type": violation_types,
            "by_category": category_counts,
            "trends": trends,
        }


store = InspectionStore()