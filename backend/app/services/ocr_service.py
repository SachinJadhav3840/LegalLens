
import logging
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

    def extract_text(self, image_path: str) -> List[Dict[str, Any]]:
        self._initialize_engine()

        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        height, width = image.shape[:2]

        # Keep image dimensions manageable for a 512 MB instance.
        max_dimension = 1800
        scale = min(1.0, max_dimension / max(height, width))

        if scale < 1.0:
            image = cv2.resize(
                image,
                (int(width * scale), int(height * scale)),
                interpolation=cv2.INTER_AREA,
            )

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Mild contrast enhancement without expensive denoising.
        gray = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8),
        ).apply(gray)

        data = pytesseract.image_to_data(
            gray,
            lang="eng",
            config="--oem 1 --psm 11",
            output_type=Output.DICT,
            timeout=90,
        )

        # Tesseract returns individual words. Group them into lines
        # because LegalLens declaration extraction searches complete lines.
        lines = {}

        count = len(data["text"])

        for i in range(count):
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
            x1, y1 = line["x1"], line["y1"]
            x2, y2 = line["x2"], line["y2"]

            results.append({
                "text": " ".join(line["words"]),
                "confidence": sum(line["confidences"])
                / len(line["confidences"]),
                "bounding_box": {
                    "x1": float(x1),
                    "y1": float(y1),
                    "x2": float(x2),
                    "y2": float(y2),
                    "width": float(x2 - x1),
                    "height": float(y2 - y1),
                },
            })

        logger.info("Tesseract extracted %d text lines", len(results))
        return results
