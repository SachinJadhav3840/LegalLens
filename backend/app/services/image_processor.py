import cv2
import numpy as np
from pathlib import Path
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Service for image preprocessing and quality analysis"""

    def read_image(self, image_path: str) -> np.ndarray:
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")
        return image

    def save_image(self, image: np.ndarray, output_path: str) -> str:
        cv2.imwrite(output_path, image)
        return output_path

    def resize_image(self, image: np.ndarray, max_width: int = 1920, max_height: int = 1080) -> np.ndarray:
        height, width = image.shape[:2]
        scale = min(max_width / width, max_height / height, 1.0)
        if scale < 1.0:
            new_width = int(width * scale)
            new_height = int(height * scale)
            image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
        return image

    def denoise(self, image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 3:
            return cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)
        return cv2.fastNlMeansDenoising(image, None, 10, 7, 21)

    def enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 3:
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            lab = cv2.merge((l, a, b))
            return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(image)

    def sharpen(self, image: np.ndarray) -> np.ndarray:
        kernel = np.array([[-1, -1, -1],
                           [-1,  9, -1],
                           [-1, -1, -1]])
        return cv2.filter2D(image, -1, kernel)

    def deskew(self, image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        lines = cv2.HoughLines(edges, 1, np.pi / 180, threshold=100)
        if lines is not None:
            angles = []
            for line in lines:
                rho, theta = line[0]
                angle = theta * 180 / np.pi
                if angle < 45:
                    angles.append(angle)
                elif angle > 135:
                    angles.append(angle - 180)
            if angles:
                median_angle = np.median(angles)
                if abs(median_angle) > 0.5:
                    h, w = image.shape[:2]
                    center = (w // 2, h // 2)
                    rotation_matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
                    image = cv2.warpAffine(
                        image, rotation_matrix, (w, h),
                        borderMode=cv2.BORDER_CONSTANT,
                        borderValue=(255, 255, 255),
                    )
        return image

    def preprocess(self, image_path: str, output_path: str = None) -> Dict[str, Any]:
        image = self.read_image(image_path)
        original_shape = image.shape
        steps = []

        image = self.resize_image(image)
        steps.append("resized")
        image = self.deskew(image)
        steps.append("deskewed")
        image = self.denoise(image)
        steps.append("denoised")
        image = self.enhance_contrast(image)
        steps.append("contrast_enhanced")
        image = self.sharpen(image)
        steps.append("sharpened")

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
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        blur_score = min(laplacian_var / 100, 1.0)

        brightness = np.mean(gray)
        brightness_score = 1.0 - abs(brightness - 127) / 127

        contrast = np.std(gray)
        contrast_score = min(contrast / 60, 1.0)

        height, width = gray.shape
        resolution_score = min((width * height) / (1920 * 1080), 1.0)

        quality_score = float(np.mean([blur_score, brightness_score, contrast_score, resolution_score]) * 100)

        if quality_score >= 70:
            quality_status = "good"
            recommendation = "Image suitable for OCR"
        elif quality_score >= 50:
            quality_status = "acceptable"
            recommendation = "Image quality may affect OCR accuracy. Consider capturing a clearer image."
        else:
            quality_status = "poor"
            recommendation = "Image quality is too low for reliable OCR. Please capture a clearer image."

        return {
            "quality_score": round(quality_score, 2),
            "blur_score": round(blur_score * 100, 2),
            "brightness_score": round(brightness_score * 100, 2),
            "contrast_score": round(contrast_score * 100, 2),
            "resolution_score": round(resolution_score * 100, 2),
            "status": quality_status,
            "recommendation": recommendation,
            "metrics": {
                "laplacian_variance": round(laplacian_var, 2),
                "brightness_value": round(brightness, 2),
                "contrast_value": round(contrast, 2),
                "resolution": f"{width}x{height}",
            },
        }