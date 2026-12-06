import re
from typing import List, Dict, Any, Optional
import logging

from app.utils import regex_patterns as rp
from app.utils import validators as vd

logger = logging.getLogger(__name__)


class DeclarationExtractor:
    """Convert raw OCR text into structured Legal Metrology declarations."""

    def __init__(self):
        pass

    # ------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------
    def extract(self, ocr_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        ocr_results: list of { text, confidence, bounding_box }

        Returns a dict of declaration_type -> declaration object.
        """
        # Flatten OCR into a single normalized block for pattern searching
        joined_text = "\n".join(item.get("text", "") for item in ocr_results)

        declarations: Dict[str, Any] = {}

        declarations["mrp"] = self._extract_mrp(ocr_results, joined_text)
        declarations["net_quantity"] = self._extract_net_quantity(ocr_results, joined_text)
        declarations["manufacturer"] = self._extract_manufacturer(ocr_results, joined_text)
        declarations["packer"] = self._extract_packer(ocr_results, joined_text)
        declarations["importer"] = self._extract_importer(ocr_results, joined_text)
        declarations["generic_name"] = self._extract_generic_name(ocr_results)
        declarations["packing_date"] = self._extract_date(ocr_results, joined_text)
        declarations["consumer_care"] = self._extract_consumer_care(ocr_results, joined_text)
        declarations["country_of_origin"] = self._extract_country_of_origin(ocr_results, joined_text)
        declarations["unit_sale_price"] = self._extract_usp(ocr_results, joined_text)
        declarations["address"] = self._extract_address(ocr_results, joined_text)

        return declarations

    # ------------------------------------------------------------
    # MRP
    # ------------------------------------------------------------
    def _extract_mrp(self, ocr_results, joined_text) -> Dict[str, Any]:
        for pattern in rp.MRP_PATTERNS:
            for item in ocr_results:
                text = item.get("text", "")
                m = pattern.search(text)
                if m:
                    value = vd.normalize_mrp_value(m.group(1))
                    if value is None:
                        continue
                    inclusive = bool(rp.INCLUSIVE_TAX_PATTERN.search(text)) \
                        or bool(rp.INCLUSIVE_TAX_PATTERN.search(joined_text))
                    return {
                        "value": value,
                        "currency": "INR",
                        "raw_text": text.strip(),
                        "inclusive_of_taxes": inclusive,
                        "confidence": float(item.get("confidence", 0.0)),
                        "bounding_box": item.get("bounding_box"),
                    }
        return {"value": None, "confidence": 0.0, "raw_text": None}

    # ------------------------------------------------------------
    # Net Quantity
    # ------------------------------------------------------------
    def _extract_net_quantity(self, ocr_results, joined_text) -> Dict[str, Any]:
        for item in ocr_results:
            text = item.get("text", "")
            m = rp.QUANTITY_PATTERN.search(text)
            if m:
                raw_value = m.group(1).replace(",", ".")
                try:
                    value = float(raw_value)
                except ValueError:
                    continue
                unit = vd.normalize_unit(m.group(2))
                return {
                    "value": value,
                    "unit": unit,
                    "raw_text": text.strip(),
                    "confidence": float(item.get("confidence", 0.0)),
                    "bounding_box": item.get("bounding_box"),
                    "valid_unit": vd.is_valid_quantity_unit(unit),
                }
        return {"value": None, "unit": None, "confidence": 0.0, "raw_text": None}

    # ------------------------------------------------------------
    # Manufacturer / Packer / Importer
    # ------------------------------------------------------------
    def _extract_manufacturer(self, ocr_results, joined_text) -> Dict[str, Any]:
        return self._extract_role(ocr_results, rp.MANUFACTURER_KEYWORDS)

    def _extract_packer(self, ocr_results, joined_text) -> Dict[str, Any]:
        return self._extract_role(ocr_results, rp.PACKER_KEYWORDS)

    def _extract_importer(self, ocr_results, joined_text) -> Dict[str, Any]:
        return self._extract_role(ocr_results, rp.IMPORTER_KEYWORDS)

    def _extract_role(self, ocr_results, keywords) -> Dict[str, Any]:
        for item in ocr_results:
            text = item.get("text", "")
            lower = text.lower()
            for kw in keywords:
                if kw in lower:
                    # The value is whatever follows the keyword
                    idx = lower.find(kw) + len(kw)
                    value = text[idx:].strip(" :,-")
                    if not value:
                        # Try next line
                        value = self._next_line_after(ocr_results, item, keywords)
                    if value:
                        return {
                            "value": value,
                            "raw_text": text.strip(),
                            "confidence": float(item.get("confidence", 0.0)),
                            "bounding_box": item.get("bounding_box"),
                        }
        return {"value": None, "confidence": 0.0, "raw_text": None}

    def _next_line_after(self, ocr_results, current_item, keywords) -> Optional[str]:
        """Return the next OCR line if it looks like an entity name."""
        try:
            idx = ocr_results.index(current_item)
        except ValueError:
            return None
        for nxt in ocr_results[idx + 1: idx + 3]:
            txt = nxt.get("text", "").strip()
            # Skip if it looks like another keyword (Mfd by, Packed by, etc.)
            if any(kw in txt.lower() for kw in
                   rp.MANUFACTURER_KEYWORDS + rp.PACKER_KEYWORDS + rp.IMPORTER_KEYWORDS):
                continue
            if txt and len(txt) > 3:
                return txt
        return None

    # ------------------------------------------------------------
    # Generic / Product Name
    # ------------------------------------------------------------
    def _extract_generic_name(self, ocr_results) -> Dict[str, Any]:
        # Heuristic: the largest-text line (highest confidence + top of image)
        # that isn't a keyword line.
        if not ocr_results:
            return {"value": None, "confidence": 0.0}

        banned_prefixes = (
            "mrp", "net qty", "net quantity", "mfd", "manufactured",
            "packed", "imported", "country", "made in", "consumer",
            "customer", "best before", "use by", "usp", "unit sale",
            "m.r.p", "maximum retail",
        )

        candidates = []
        for item in ocr_results:
            text = (item.get("text") or "").strip()
            if len(text) < 3:
                continue
            if any(text.lower().startswith(p) for p in banned_prefixes):
                continue
            # Filter out pure numbers
            if re.fullmatch(r"[0-9\s\.\-/]+", text):
                continue
            candidates.append(item)

        if not candidates:
            return {"value": None, "confidence": 0.0}

        # Score by (confidence * area of bbox)
        def score(item):
            bbox = item.get("bounding_box") or {}
            area = (bbox.get("width", 1) or 1) * (bbox.get("height", 1) or 1)
            return item.get("confidence", 0) * area

        best = max(candidates, key=score)
        return {
            "value": best.get("text", "").strip(),
            "confidence": float(best.get("confidence", 0.0)),
            "bounding_box": best.get("bounding_box"),
        }

    # ------------------------------------------------------------
    # Date (Mfg / Packing / Best Before)
    # ------------------------------------------------------------
    def _extract_date(self, ocr_results, joined_text) -> Dict[str, Any]:
        for item in ocr_results:
            text = item.get("text", "")
            for pattern in rp.DATE_PATTERNS:
                m = pattern.search(text)
                if m:
                    return {
                        "value": m.group(1),
                        "raw_text": text.strip(),
                        "confidence": float(item.get("confidence", 0.0)),
                        "bounding_box": item.get("bounding_box"),
                    }
        return {"value": None, "confidence": 0.0, "raw_text": None}

    # ------------------------------------------------------------
    # Consumer Care
    # ------------------------------------------------------------
    def _extract_consumer_care(self, ocr_results, joined_text) -> Dict[str, Any]:
        email = None
        phone = None
        keywords_found = False
        best_conf = 0.0
        best_bbox = None

        for item in ocr_results:
            text = item.get("text", "")
            lower = text.lower()

            if any(kw in lower for kw in rp.CONSUMER_CARE_KEYWORDS):
                keywords_found = True
                best_conf = max(best_conf, float(item.get("confidence", 0.0)))
                best_bbox = item.get("bounding_box") or best_bbox

            m = rp.EMAIL_PATTERN.search(text)
            if m and not email:
                email = m.group(0)
                best_conf = max(best_conf, float(item.get("confidence", 0.0)))

            if not phone:
                m2 = rp.PHONE_PATTERN_TOLLFREE.search(text) or rp.PHONE_PATTERN.search(text)
                if m2 and vd.is_valid_phone(m2.group(0)):
                    phone = m2.group(0)
                    best_conf = max(best_conf, float(item.get("confidence", 0.0)))

        present = bool(keywords_found or email or phone)

        return {
            "present": present,
            "email": email,
            "phone": phone,
            "keywords_found": keywords_found,
            "confidence": best_conf if present else 0.0,
            "bounding_box": best_bbox,
        }

    # ------------------------------------------------------------
    # Country of Origin
    # ------------------------------------------------------------
    def _extract_country_of_origin(self, ocr_results, joined_text) -> Dict[str, Any]:
        # "Made in India" — direct match
        for item in ocr_results:
            text = item.get("text", "")
            m = rp.COUNTRY_OF_ORIGIN_PATTERN.search(text)
            if m:
                country = m.group(1).strip().rstrip(".,;:")
                return {
                    "value": country,
                    "raw_text": text.strip(),
                    "confidence": float(item.get("confidence", 0.0)),
                    "bounding_box": item.get("bounding_box"),
                }
        return {"value": None, "confidence": 0.0, "raw_text": None}

    # ------------------------------------------------------------
    # Unit Sale Price
    # ------------------------------------------------------------
    def _extract_usp(self, ocr_results, joined_text) -> Dict[str, Any]:
        for item in ocr_results:
            text = item.get("text", "")
            m = rp.USP_PATTERN.search(text)
            if m:
                value = vd.normalize_mrp_value(m.group(1))
                return {
                    "value": value,
                    "currency": "INR",
                    "raw_text": text.strip(),
                    "confidence": float(item.get("confidence", 0.0)),
                    "bounding_box": item.get("bounding_box"),
                }
        return {"value": None, "confidence": 0.0, "raw_text": None}

    # ------------------------------------------------------------
    # Address (PIN code + keyword context)
    # ------------------------------------------------------------
    def _extract_address(self, ocr_results, joined_text) -> Dict[str, Any]:
        for item in ocr_results:
            text = item.get("text", "")
            if rp.PINCODE_PATTERN.search(text) and len(text) > 10:
                return {
                    "value": text.strip(),
                    "raw_text": text.strip(),
                    "confidence": float(item.get("confidence", 0.0)),
                    "bounding_box": item.get("bounding_box"),
                }
        return {"value": None, "confidence": 0.0, "raw_text": None}