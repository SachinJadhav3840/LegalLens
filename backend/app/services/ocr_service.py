import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class OCRService:
    """Service for Optical Character Recognition (lazy-loaded)"""

    def __init__(self, engine: str = "easyocr"):
        self.engine = engine
        self.ocr = None
        self._initialized = False

    def _initialize_engine(self):
        """Initialize OCR engine lazily on first use"""
        if self._initialized:
            return
        self._initialized = True

        # Try EasyOCR first
        try:
            import easyocr
            logger.info("Initializing EasyOCR...")
            self.ocr = easyocr.Reader(['en'], gpu=False, verbose=False)
            self.engine = "easyocr"
            logger.info("EasyOCR initialized successfully")
            return
        except Exception as e:
            logger.error(f"EasyOCR failed: {e}")

        # Fallback to PaddleOCR
        try:
            from paddleocr import PaddleOCR
            logger.info("Initializing PaddleOCR...")
            self.ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
            self.engine = "paddle"
            logger.info("PaddleOCR initialized successfully")
            return
        except Exception as e:
            logger.error(f"PaddleOCR failed: {e}")

        logger.error("No OCR engine available")
        self.ocr = None
        self.engine = "none"

    def _preprocess_for_ocr(self, image: np.ndarray) -> np.ndarray:
        """Enhance image before OCR for better text detection"""
        # 1. Convert to grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        # 2. Upscale if image is small
        h, w = gray.shape
        if max(h, w) < 1500:
            scale = 1500 / max(h, w)
            gray = cv2.resize(gray, (int(w * scale), int(h * scale)),
                              interpolation=cv2.INTER_CUBIC)

        # 3. Denoise
        gray = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)

        # 4. Increase contrast with CLAHE
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        gray = clahe.apply(gray)

        # 5. Sharpen
        kernel = np.array([[0, -1, 0],
                           [-1, 5, -1],
                           [0, -1, 0]])
        gray = cv2.filter2D(gray, -1, kernel)

        # 6. Back to 3-channel
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    def extract_text(self, image_path: str) -> List[Dict[str, Any]]:
        """Extract text from image using OCR"""
        if not self._initialized:
            self._initialize_engine()

        if self.ocr is None:
            logger.warning("OCR engine not available — returning empty results")
            return []

        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        # Preprocess for better detection
        image = self._preprocess_for_ocr(image)

        try:
            if self.engine == "easyocr":
                result = self.ocr.readtext(
                    image,
                    detail=1,
                    paragraph=False,
                    text_threshold=0.5,
                    low_text=0.3,
                    link_threshold=0.3,
                    canvas_size=2560,
                    mag_ratio=1.5,
                )
                ocr_results = []
                for bbox, text, confidence in result:
                    x_coords = [p[0] for p in bbox]
                    y_coords = [p[1] for p in bbox]
                    x1, x2 = min(x_coords), max(x_coords)
                    y1, y2 = min(y_coords), max(y_coords)
                    ocr_results.append({
                        "text": text,
                        "confidence": float(confidence),
                        "bounding_box": {
                            "x1": float(x1),
                            "y1": float(y1),
                            "x2": float(x2),
                            "y2": float(y2),
                            "width": float(x2 - x1),
                            "height": float(y2 - y1),
                        },
                    })
                return ocr_results

            elif self.engine == "paddle":
                result = self.ocr.ocr(image_path, cls=True)
                if not result or not result[0]:
                    return []
                ocr_results = []
                for line in result[0]:
                    if line:
                        bbox, (text, confidence) = line
                        ocr_results.append({
                            "text": text,
                            "confidence": float(confidence),
                            "bounding_box": {
                                "x1": float(bbox[0][0]),
                                "y1": float(bbox[0][1]),
                                "x2": float(bbox[2][0]),
                                "y2": float(bbox[2][1]),
                                "width": float(bbox[2][0] - bbox[0][0]),
                                "height": float(bbox[2][1] - bbox[0][1]),
                            },
                        })
                return ocr_results

            return []

        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return []

    def extract_text_from_image_array(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """Extract text from image array"""
        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            temp_path = f.name
            cv2.imwrite(temp_path, image)
        try:
            return self.extract_text(temp_path)
        finally:
            os.unlink(temp_path)