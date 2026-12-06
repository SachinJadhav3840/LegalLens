
import json
import uuid
import os
import logging
import threading

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional


logger = logging.getLogger(__name__)

# Can be overridden using INSPECTION_STORE_PATH environment variable.
STORE_PATH = Path(
    os.getenv("INSPECTION_STORE_PATH", "./data/inspections.json")
).resolve()

LOCK = threading.RLock()


class InspectionStore:
    """JSON-file-backed inspection storage."""

    def __init__(self):
        self.store_path = STORE_PATH
        self.store_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.store_path.exists():
            self._write([])

    def _read(self) -> List[Dict[str, Any]]:
        """Read inspection records safely."""

        with LOCK:
            try:
                if not self.store_path.exists():
                    return []

                content = self.store_path.read_text(encoding="utf-8")

                if not content.strip():
                    return []

                data = json.loads(content)

                if not isinstance(data, list):
                    raise ValueError("Inspection storage must contain a JSON list.")

                return data

            except json.JSONDecodeError:
                logger.exception("Inspection storage contains invalid JSON.")
                raise RuntimeError(
                    "Inspection data is corrupted. Storage was not overwritten."
                )

            except OSError:
                logger.exception("Unable to read inspection storage.")
                raise RuntimeError("Unable to read inspection storage.")

    def _write(self, data: List[Dict[str, Any]]) -> None:
        """Write records atomically to avoid partially written JSON."""

        with LOCK:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)

            temp_path = self.store_path.with_name(
                f"{self.store_path.name}.{uuid.uuid4().hex}.tmp"
            )

            try:
                with temp_path.open("w", encoding="utf-8") as file:
                    json.dump(
                        data,
                        file,
                        indent=2,
                        ensure_ascii=False,
                        default=str,
                    )
                    file.flush()
                    os.fsync(file.fileno())

                os.replace(temp_path, self.store_path)

            except Exception:
                if temp_path.exists():
                    temp_path.unlink(missing_ok=True)

                logger.exception("Unable to write inspection storage.")
                raise RuntimeError("Unable to save inspection data.")

    def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        with LOCK:
            data = self._read()

            record = {
                "id": str(uuid.uuid4()),
                "created_at": datetime.now(timezone.utc).isoformat(),
                **payload,
            }

            data.append(record)
            self._write(data)

            return record

    def list_all(self) -> List[Dict[str, Any]]:
        return self._read()

    def get(self, inspection_id: str) -> Optional[Dict[str, Any]]:
        for item in self._read():
            if item.get("id") == inspection_id:
                return item

        return None

    def delete(self, inspection_id: str) -> bool:
        with LOCK:
            data = self._read()

            filtered = [
                item for item in data
                if item.get("id") != inspection_id
            ]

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

    def attach_report(
        self,
        inspection_id: str,
        pdf_path: str = None,
        docx_path: str = None,
    ) -> bool:
        """Attach generated report paths to an inspection."""

        with LOCK:
            data = self._read()

            for item in data:
                if item.get("id") == inspection_id:
                    item.setdefault("reports", {})

                    if pdf_path:
                        item["reports"]["pdf_path"] = pdf_path

                    if docx_path:
                        item["reports"]["docx_path"] = docx_path

                    self._write(data)
                    return True

            return False

    def update_annotated_url(
        self,
        inspection_id: str,
        url: str,
    ) -> bool:
        """Update an inspection's annotated image URL."""

        with LOCK:
            data = self._read()

            for item in data:
                if item.get("id") == inspection_id:
                    item["annotated_image_url"] = url
                    self._write(data)
                    return True

            return False

    def summary(self) -> Dict[str, Any]:
        data = self._read()

        total = len(data)

        compliant = sum(
            1 for item in data
            if item.get("overall_status") == "PASS"
        )

        violations = sum(
            1 for item in data
            if item.get("overall_status") == "VIOLATION"
        )

        pending = sum(
            1 for item in data
            if item.get("overall_status") == "REVIEW"
        )

        violation_types: Dict[str, int] = {}

        for item in data:
            for violation in item.get("violations") or []:
                violation_type = violation.get(
                    "type",
                    violation.get("rule_name", "Unknown"),
                )

                violation_types[violation_type] = (
                    violation_types.get(violation_type, 0) + 1
                )

        category_counts: Dict[str, int] = {}

        for item in data:
            category = item.get("product_category") or "Unknown"

            category_counts[category] = (
                category_counts.get(category, 0) + 1
            )

        trends: Dict[str, int] = {}

        for item in data:
            day = item.get("created_at", "")[:10]

            if day:
                trends[day] = trends.get(day, 0) + 1

        return {
            "total": total,
            "compliant": compliant,
            "violations": violations,
            "pending": pending,
            "compliance_rate": (
                round(compliant / total * 100, 2)
                if total else 0
            ),
            "violations_by_type": violation_types,
            "by_category": category_counts,
            "trends": trends,
        }


store = InspectionStore()
