
import re
import logging
from typing import List, Dict, Any

from app.utils import regex_patterns as rp
from app.utils import validators as vd

logger = logging.getLogger(__name__)


class DeclarationExtractor:
    """Convert OCR lines into structured package declarations."""

    def extract(self, ocr_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        ocr_results = ocr_results or []

        joined_text = "\n".join(
            str(item.get("text", ""))
            for item in ocr_results
            if item.get("text")
        )

        return {
            "mrp": self._extract_mrp(ocr_results, joined_text),
            "net_quantity": self._extract_net_quantity(ocr_results, joined_text),
            "manufacturer": self._extract_manufacturer(ocr_results, joined_text),
            "packer": self._extract_packer(ocr_results, joined_text),
            "importer": self._extract_importer(ocr_results, joined_text),
            "generic_name": self._extract_generic_name(ocr_results),
            "packing_date": self._extract_date(ocr_results, joined_text),
            "consumer_care": self._extract_consumer_care(ocr_results, joined_text),
            "country_of_origin": self._extract_country_of_origin(ocr_results, joined_text),
            "unit_sale_price": self._extract_usp(ocr_results, joined_text),
            "address": self._extract_address(ocr_results, joined_text),
        }

    @staticmethod
    def _confidence(item) -> float:
        try:
            value = float(item.get("confidence", 0.0))
            return value / 100.0 if value > 1 else value
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _bbox(item):
        return item.get("bounding_box")

    # ============================================================
    # MRP / PRICE
    # ============================================================

    def _extract_mrp(self, ocr_results, joined_text):
        # First look for an explicitly labelled MRP.
        for item in ocr_results:
            text = str(item.get("text", ""))

            for pattern in rp.MRP_PATTERNS:
                match = pattern.search(text)

                if not match:
                    continue

                value = vd.normalize_mrp_value(match.group(1))
                if value is None:
                    continue

                return {
                    "value": value,
                    "currency": "INR",
                    "raw_text": text.strip(),
                    "inclusive_of_taxes": bool(
                        rp.INCLUSIVE_TAX_PATTERN.search(joined_text)
                    ),
                    "confidence": self._confidence(item),
                    "bounding_box": self._bbox(item),
                    "requires_review": False,
                    "source_label": "explicit_mrp",
                }

        # A generic Price label is a possible price, not confirmed MRP.
        for item in ocr_results:
            text = str(item.get("text", ""))
            match = rp.GENERIC_PRICE_PATTERN.search(text)

            if not match:
                continue

            value = vd.normalize_mrp_value(match.group(1))
            if value is None:
                continue

            return {
                "value": value,
                "currency": "INR",
                "raw_text": text.strip(),
                "inclusive_of_taxes": bool(
                    rp.INCLUSIVE_TAX_PATTERN.search(joined_text)
                ),
                "confidence": self._confidence(item),
                "bounding_box": self._bbox(item),
                "requires_review": True,
                "source_label": "generic_price",
            }

        # Handle a label and amount recognized on separate OCR lines.
        for index, item in enumerate(ocr_results[:-1]):
            text = str(item.get("text", ""))

            if re.search(r"\b(?:MRP|M\.R\.P\.|Price)\b", text, re.I):
                next_item = ocr_results[index + 1]
                next_text = str(next_item.get("text", ""))

                match = re.search(
                    r"(?:Rs\.?|INR|₹)?\s*"
                    r"([0-9][0-9,]*(?:[.,][0-9]{1,2})?)",
                    next_text,
                    re.I,
                )

                if match:
                    value = vd.normalize_mrp_value(match.group(1))

                    if value is not None:
                        return {
                            "value": value,
                            "currency": "INR",
                            "raw_text": text.strip() + " " + next_text.strip(),
                            "inclusive_of_taxes": bool(
                                rp.INCLUSIVE_TAX_PATTERN.search(joined_text)
                            ),
                            "confidence": min(
                                self._confidence(item),
                                self._confidence(next_item),
                            ),
                            "bounding_box": self._bbox(item),
                            "requires_review": True,
                            "source_label": "split_label_value",
                        }

        return {
            "value": None,
            "confidence": 0.0,
            "raw_text": None,
            "requires_review": True,
        }

    # ============================================================
    # NET QUANTITY
    # ============================================================

    def _extract_net_quantity(self, ocr_results, joined_text):
        for item in ocr_results:
            text = str(item.get("text", ""))
            match = rp.QUANTITY_PATTERN.search(text)

            if not match:
                continue

            raw_value = match.group(1).replace(",", ".")

            try:
                value = float(raw_value)
            except ValueError:
                continue

            unit = vd.normalize_unit(match.group(2))

            return {
                "value": value,
                "unit": unit,
                "raw_text": text.strip(),
                "confidence": self._confidence(item),
                "bounding_box": self._bbox(item),
                "valid_unit": vd.is_valid_quantity_unit(unit),
            }

        return {
            "value": None,
            "unit": None,
            "confidence": 0.0,
            "raw_text": None,
        }

    # ============================================================
    # MANUFACTURER / PACKER / IMPORTER
    # ============================================================

    def _extract_manufacturer(self, ocr_results, joined_text):
        return self._extract_role(ocr_results, rp.MANUFACTURER_KEYWORDS)

    def _extract_packer(self, ocr_results, joined_text):
        return self._extract_role(ocr_results, rp.PACKER_KEYWORDS)

    def _extract_importer(self, ocr_results, joined_text):
        return self._extract_role(ocr_results, rp.IMPORTER_KEYWORDS)

    def _extract_role(self, ocr_results, keywords):
        all_keywords = (
            rp.MANUFACTURER_KEYWORDS
            + rp.PACKER_KEYWORDS
            + rp.IMPORTER_KEYWORDS
        )

        for index, item in enumerate(ocr_results):
            text = str(item.get("text", ""))
            lower = text.lower()

            for keyword in sorted(keywords, key=len, reverse=True):
                position = lower.find(keyword.lower())

                if position < 0:
                    continue

                value = text[position + len(keyword):].strip(" :,-")
                inferred_from_next_line = False
                raw_text = text.strip()

                if not value:
                    for next_item in ocr_results[index + 1:index + 3]:
                        next_text = str(next_item.get("text", "")).strip()

                        if not next_text:
                            continue

                        if any(k in next_text.lower() for k in all_keywords):
                            continue

                        value = next_text
                        raw_text = raw_text + " " + next_text
                        inferred_from_next_line = True
                        break

                if value:
                    return {
                        "value": value,
                        "raw_text": raw_text,
                        "confidence": self._confidence(item),
                        "bounding_box": self._bbox(item),
                        "requires_review": inferred_from_next_line,
                    }

        return {
            "value": None,
            "confidence": 0.0,
            "raw_text": None,
            "requires_review": True,
        }

    # ============================================================
    # GENERIC PRODUCT NAME
    # ============================================================

    def _extract_generic_name(self, ocr_results):
        if not ocr_results:
            return {
                "value": None,
                "confidence": 0.0,
                "requires_review": True,
            }

        # Ordered terms make selection deterministic.
        product_terms = (
            "coffee", "biscuits", "biscuit", "cookies", "cookie",
            "chocolate", "toothpaste", "detergent", "shampoo",
            "noodles", "lentils", "namkeen", "masala", "spice",
            "cereal", "snack", "chips", "sugar", "salt", "flour",
            "atta", "rice", "oil", "ghee", "milk", "soap", "tea",
            "pasta", "juice", "water", "honey", "dal",
        )

        banned_phrases = (
            "mrp", "net qty", "net quantity", "mfd",
            "manufactured", "packed", "imported", "country",
            "made in", "consumer", "customer", "best before",
            "use by", "usp", "unit sale", "maximum retail",
            "price", "date of", "ingredients", "nutrition",
            "address", "marketed by", "manufacturer", "batch",
            "lot no", "expiry date", "net weight",
        )

        candidates = []

        for item in ocr_results:
            text = str(item.get("text") or "").strip()

            if len(text) < 3 or len(text) > 100:
                continue

            normalized = re.sub(
                r"[^a-zA-Z ]", " ", text
            ).lower()
            normalized = re.sub(r"\s+", " ", normalized).strip()

            if not normalized:
                continue

            if any(phrase in normalized for phrase in banned_phrases):
                continue

            if re.fullmatch(r"[0-9\s./-]+", text):
                continue

            matched_terms = [
                term for term in product_terms
                if re.search(r"\b" + re.escape(term) + r"\b", normalized)
            ]

            if not matched_terms:
                continue

            confidence = self._confidence(item)
            bbox = item.get("bounding_box") or {}

            area = (
                (bbox.get("width", 1) or 1)
                * (bbox.get("height", 1) or 1)
            )

            score = (
                2.0
                + confidence
                + min(area / 100000.0, 0.15)
            )

            candidates.append((score, item, matched_terms))

        if not candidates:
            return {
                "value": None,
                "confidence": 0.0,
                "requires_review": True,
            }

        candidates.sort(key=lambda candidate: candidate[0], reverse=True)
        _, best, matched_terms = candidates[0]

        selected_term = matched_terms[0]

        return {
            "value": selected_term.capitalize(),
            "raw_text": str(best.get("text", "")).strip(),
            "confidence": self._confidence(best),
            "bounding_box": self._bbox(best),
            "requires_review": False,
        }

    # ============================================================
    # MANUFACTURING / PACKING DATE
    # ============================================================

    def _extract_date(self, ocr_results, joined_text):
        for item in ocr_results:
            text = str(item.get("text", ""))

            for pattern in rp.DATE_PATTERNS:
                match = pattern.search(text)

                if not match:
                    continue

                value = match.group(1).strip()
                partial = bool(
                    re.fullmatch(r"\d{1,2}[\/\-.]\d{2,4}", value)
                )

                return {
                    "value": value,
                    "raw_text": text.strip(),
                    "confidence": self._confidence(item),
                    "bounding_box": self._bbox(item),
                    "partial_date": partial,
                    "requires_review": partial,
                }

        # Search the complete OCR text as a fallback.
        for pattern in rp.DATE_PATTERNS:
            match = pattern.search(joined_text)

            if not match:
                continue

            value = match.group(1).strip()
            partial = bool(
                re.fullmatch(r"\d{1,2}[\/\-.]\d{2,4}", value)
            )

            return {
                "value": value,
                "raw_text": match.group(0),
                "confidence": 0.0,
                "bounding_box": None,
                "partial_date": partial,
                "requires_review": True,
            }

        return {
            "value": None,
            "confidence": 0.0,
            "raw_text": None,
            "requires_review": True,
        }

    # ============================================================
    # CONSUMER CARE
    # ============================================================

    def _extract_consumer_care(self, ocr_results, joined_text):
        email = None
        phone = None
        keywords_found = False
        best_confidence = 0.0
        best_bbox = None

        for item in ocr_results:
            text = str(item.get("text", ""))
            lower = text.lower()
            confidence = self._confidence(item)

            if any(
                keyword in lower
                for keyword in rp.CONSUMER_CARE_KEYWORDS
            ):
                keywords_found = True
                best_confidence = max(best_confidence, confidence)
                best_bbox = self._bbox(item) or best_bbox

            email_match = rp.EMAIL_PATTERN.search(text)
            if email_match and not email:
                email = email_match.group(0)
                best_confidence = max(best_confidence, confidence)

            if not phone:
                phone_match = (
                    rp.PHONE_PATTERN_TOLLFREE.search(text)
                    or rp.PHONE_PATTERN.search(text)
                )

                if phone_match and vd.is_valid_phone(phone_match.group(0)):
                    phone = phone_match.group(0)
                    best_confidence = max(best_confidence, confidence)

        return {
            "present": bool(keywords_found or email or phone),
            "email": email,
            "phone": phone,
            "keywords_found": keywords_found,
            "confidence": best_confidence,
            "bounding_box": best_bbox,
        }

    # ============================================================
    # COUNTRY OF ORIGIN
    # ============================================================

    def _extract_country_of_origin(self, ocr_results, joined_text):
        for item in ocr_results:
            text = str(item.get("text", ""))
            match = rp.COUNTRY_OF_ORIGIN_PATTERN.search(text)

            if match:
                return {
                    "value": match.group(1).strip().rstrip(".,;:"),
                    "raw_text": text.strip(),
                    "confidence": self._confidence(item),
                    "bounding_box": self._bbox(item),
                }

        return {
            "value": None,
            "confidence": 0.0,
            "raw_text": None,
        }

    # ============================================================
    # UNIT SALE PRICE
    # ============================================================

    def _extract_usp(self, ocr_results, joined_text):
        for item in ocr_results:
            text = str(item.get("text", ""))
            match = rp.USP_PATTERN.search(text)

            if not match:
                continue

            value = vd.normalize_mrp_value(match.group(1))
            if value is None:
                continue

            return {
                "value": value,
                "currency": "INR",
                "raw_text": text.strip(),
                "confidence": self._confidence(item),
                "bounding_box": self._bbox(item),
            }

        return {
            "value": None,
            "confidence": 0.0,
            "raw_text": None,
        }

    # ============================================================
    # ADDRESS
    # ============================================================

    def _extract_address(self, ocr_results, joined_text):
        for index, item in enumerate(ocr_results):
            text = str(item.get("text", "")).strip()

            if not rp.PINCODE_PATTERN.search(text):
                continue

            parts = []

            for nearby in ocr_results[max(0, index - 2):index + 1]:
                line = str(nearby.get("text", "")).strip()

                if line and not any(
                    keyword in line.lower()
                    for keyword in (
                        "mrp", "net quantity", "consumer care",
                        "manufactured by", "packed by", "imported by",
                    )
                ):
                    parts.append(line)

            address = ", ".join(dict.fromkeys(parts))

            return {
                "value": address or text,
                "raw_text": text,
                "confidence": self._confidence(item),
                "bounding_box": self._bbox(item),
            }

        return {
            "value": None,
            "confidence": 0.0,
            "raw_text": None,
        }
