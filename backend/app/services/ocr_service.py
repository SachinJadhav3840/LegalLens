
import logging
import re
from typing import List, Dict, Any

import cv2
import pytesseract
from pytesseract import Output

logger = logging.getLogger(__name__)


class OCRService:
    """Memory-conscious OCR service using Tesseract."""

    def __init__(self, engine: str = "tesseract"):
        self.engine = "tesseract"
        self._initialized = False

    def _initialize_engine(self):
        if self._initialized:
            return

        try:
            pytesseract.get_tesseract_version()
            self._initialized = True
            logger.info("Tesseract OCR initialized successfully")

        except Exception:
            logger.exception("Tesseract OCR is unavailable")
            raise RuntimeError(
                "Tesseract OCR is not installed or not available."
            )

    def _run_ocr(self, image, psm: int) -> List[Dict[str, Any]]:
        data = pytesseract.image_to_data(
            image,
            lang="eng",
            config=f"--oem 1 --psm {psm}",
            output_type=Output.DICT,
            timeout=90,
        )

        lines = {}

        for i in range(len(data["text"])):
            word = (data["text"][i] or "").strip()

            try:
                confidence = float(data["conf"][i])
            except (ValueError, TypeError):
                continue

            if not word or confidence < 0:
                continue

            key = (
                data["block_num"][i],
                data["par_num"][i],
                data["line_num"][i],
            )

            x = int(data["left"][i])
            y = int(data["top"][i])
            w = int(data["width"][i])
            h = int(data["height"][i])

            if key not in lines:
                lines[key] = {
                    "words": [],
                    "confidences": [],
                    "x1": x,
                    "y1": y,
                    "x2": x + w,
                    "y2": y + h,
                }

            line = lines[key]

            line["words"].append(word)
            line["confidences"].append(confidence / 100.0)

            line["x1"] = min(line["x1"], x)
            line["y1"] = min(line["y1"], y)
            line["x2"] = max(line["x2"], x + w)
            line["y2"] = max(line["y2"], y + h)

        results = []

        for line in lines.values():
            x1 = line["x1"]
            y1 = line["y1"]
            x2 = line["x2"]
            y2 = line["y2"]

            results.append({
                "text": " ".join(line["words"]),
                "confidence": (
                    sum(line["confidences"])
                    / len(line["confidences"])
                ),
                "bounding_box": {
                    "x1": float(x1),
                    "y1": float(y1),
                    "x2": float(x2),
                    "y2": float(y2),
                    "width": float(x2 - x1),
                    "height": float(y2 - y1),
                },
            })

        results.sort(
            key=lambda item: (
                item["bounding_box"]["y1"],
                item["bounding_box"]["x1"],
            )
        )

        return results

    @staticmethod
    def _normalize_text(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", text.lower())

    def _merge_results(self, primary, secondary):
        """
        Keep primary OCR lines and add secondary lines that were
        not already detected. This helps recover small or isolated text.
        """
        merged = list(primary)

        known = {
            self._normalize_text(item["text"])
            for item in primary
        }

        for item in secondary:
            normalized = self._normalize_text(item["text"])

            if not normalized or normalized in known:
                continue

            merged.append(item)
            known.add(normalized)

        merged.sort(
            key=lambda item: (
                item["bounding_box"]["y1"],
                item["bounding_box"]["x1"],
            )
        )

        return merged

    def extract_text(self, image_path: str) -> List[Dict[str, Any]]:
        self._initialize_engine()

        image = cv2.imread(image_path)

        if image is None:
            raise ValueError(
                f"Could not read image: {image_path}"
            )

        height, width = image.shape[:2]

        # Keep image dimensions manageable for Render memory limits.
        max_dimension = 1800

        scale = min(
            1.0,
            max_dimension / max(height, width)
        )

        if scale < 1.0:
            image = cv2.resize(
                image,
                (
                    max(1, int(width * scale)),
                    max(1, int(height * scale)),
                ),
                interpolation=cv2.INTER_AREA,
            )

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        # Improve local contrast before OCR.
        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8),
        )

        enhanced = clahe.apply(gray)

        # Pass 1: structured text, useful for package layouts.
        primary_results = self._run_ocr(
            enhanced,
            psm=6
        )

        # Pass 2: sparse text, useful for isolated small declarations.
        secondary_results = self._run_ocr(
            enhanced,
            psm=11
        )

        # Combine both passes without adding exact duplicate lines.
        results = self._merge_results(
            primary_results,
            secondary_results
        )

        logger.info(
            "OCR completed: PSM 6 found %d lines; "
            "PSM 11 found %d lines; merged result has %d lines",
            len(primary_results),
            len(secondary_results),
            len(results),
        )

        return results
