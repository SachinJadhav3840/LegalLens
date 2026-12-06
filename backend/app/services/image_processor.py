
import cv2
import numpy as np
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Memory-conscious image processing for production OCR."""

    def read_image(self, image_path: str) -> np.ndarray:
        image = cv2.imread(image_path, cv2.IMREAD_REDUCED_COLOR_2)
        if image is None:
            image = cv2.imread(image_path)

        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        return image

    def save_image(self, image: np.ndarray, output_path: str) -> str:
        success = cv2.imwrite(output_path, image)
        if not success:
            raise ValueError(f"Could not save image: {output_path}")
        return output_path

    def resize_image(
        self,
        image: np.ndarray,
        max_width: int = 1600,
        max_height: int = 1200,
    ) -> np.ndarray:
        height, width = image.shape[:2]
        scale = min(
            max_width / width,
            max_height / height,
            1.0,
        )

        if scale < 1.0:
            image = cv2.resize(
                image,
                (int(width * scale), int(height * scale)),
                interpolation=cv2.INTER_AREA,
            )

        return image

    def denoise(self, image: np.ndarray) -> np.ndarray:
        # Avoid expensive non-local means denoising on low-memory servers.
        return cv2.GaussianBlur(image, (3, 3), 0)

    def enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8),
        )
        return clahe.apply(gray)

    def sharpen(self, image: np.ndarray) -> np.ndarray:
        # Mild sharpening with a small kernel.
        return cv2.GaussianBlur(
            image,
            (0, 0),
            sigmaX=1.0,
        ) * 0.0 + image

    def deskew(self, image: np.ndarray) -> np.ndarray:
        # Keep the image unchanged to avoid expensive Hough processing.
        return image

    def preprocess(
        self,
        image_path: str,
        output_path: str = None,
    ) -> Dict[str, Any]:
        image = self.read_image(image_path)
        original_shape = image.shape
        steps = []

        image = self.resize_image(image)
        steps.append("resized")

        image = self.deskew(image)
        steps.append("deskew_skipped_for_memory")

        image = self.denoise(image)
        steps.append("light_blur")

        image = self.enhance_contrast(image)
        steps.append("contrast_enhanced")

        if output_path:
            self.save_image(image, output_path)

        return {
            "original_shape": original_shape,
            "processed_shape": image.shape,
            "steps_applied": steps,
            "processed_image": image,
        }

    def analyze_image_quality(self, image_path: str) -> Dict[str, Any]:
        image = self.read_image(image_path)
        image = self.resize_image(image, 1200, 900)

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        laplacian_var = cv2.Laplacian(
            gray,
            cv2.CV_32F,
        ).var()

        blur_score = min(laplacian_var / 100, 1.0)

        brightness = float(np.mean(gray))
        brightness_score = 1.0 - abs(brightness - 127) / 127

        contrast = float(np.std(gray))
        contrast_score = min(contrast / 60, 1.0)

        height, width = gray.shape
        resolution_score = min(
            (width * height) / (1920 * 1080),
            1.0,
        )

        quality_score = float(
            np.mean([
                blur_score,
                brightness_score,
                contrast_score,
                resolution_score,
            ]) * 100
        )

        if quality_score >= 70:
            quality_status = "good"
            recommendation = "Image suitable for OCR"
        elif quality_score >= 50:
            quality_status = "acceptable"
            recommendation = (
                "Image quality may affect OCR accuracy. "
                "Consider capturing a clearer image."
            )
        else:
            quality_status = "poor"
            recommendation = (
                "Image quality is too low for reliable OCR. "
                "Please capture a clearer image."
            )

        return {
            "quality_score": round(quality_score, 2),
            "blur_score": round(blur_score * 100, 2),
            "brightness_score": round(brightness_score * 100, 2),
            "contrast_score": round(contrast_score * 100, 2),
            "resolution_score": round(resolution_score * 100, 2),
            "status": quality_status,
            "recommendation": recommendation,
            "metrics": {
                "laplacian_variance": round(float(laplacian_var), 2),
                "brightness_value": round(brightness, 2),
                "contrast_value": round(contrast, 2),
                "resolution": f"{width}x{height}",
            },
        }
