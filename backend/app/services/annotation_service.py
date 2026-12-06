import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class AnnotationService:
    """Draw compliance findings on the uploaded image."""

    COLORS = {
        "PASS":           (74, 222, 128),
        "REVIEW":         (0, 204, 255),
        "VIOLATION":      (68, 68, 239),
        "NOT_APPLICABLE": (148, 163, 184),
        "INFO":           (246, 130, 59),
    }

    FIELD_TO_DECL_KEY = {
        "mrp": "mrp",
        "net_quantity": "net_quantity",
        "manufacturer": "manufacturer",
        "generic_name": "generic_name",
        "packing_date": "packing_date",
        "consumer_care": "consumer_care",
        "country_of_origin": "country_of_origin",
        "unit_sale_price": "unit_sale_price",
        "address": "address",
    }

    def annotate(
        self,
        image_path: str,
        declarations: Dict[str, Any],
        findings: List[Dict[str, Any]],
        output_path: str,
    ) -> str:
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        h, w = image.shape[:2]
        violations = [f for f in findings if f.get("status") == "VIOLATION"]
        reviews = [f for f in findings if f.get("status") == "REVIEW"]
        missing = [f.get("rule_name", "") for f in violations]

        # ----- Build canvas: banner + image + legend -----
        banner_h = (30 + 22 * len(missing)) if missing else 0
        legend_h = 40
        canvas = np.full((banner_h + h + legend_h, w, 3), 255, dtype=np.uint8)

        # Draw banner
        if missing:
            canvas[:banner_h, :6] = (68, 68, 239)
            font = cv2.FONT_HERSHEY_SIMPLEX
            cv2.putText(canvas, "MISSING DECLARATIONS:", (16, 22),
                        font, 0.55, (68, 68, 239), 2, cv2.LINE_AA)
            for i, name in enumerate(missing):
                y = 46 + i * 22
                cv2.putText(canvas, f"  • {name[:100]}", (24, y),
                            font, 0.5, (60, 60, 60), 1, cv2.LINE_AA)

        # Paste original image below banner
        canvas[banner_h:banner_h + h, 0:w] = image

        # Draw boxes on canvas (coordinates offset by banner_h)
        for finding in findings:
            field = finding.get("field")
            status = finding.get("status", "INFO")
            decl_key = self.FIELD_TO_DECL_KEY.get(field)
            if not decl_key:
                continue
            decl = declarations.get(decl_key) or {}
            bbox = decl.get("bounding_box")
            if not bbox and field == "manufacturer":
                for alt in ("packer", "importer"):
                    alt_decl = declarations.get(alt) or {}
                    if alt_decl.get("bounding_box"):
                        bbox = alt_decl["bounding_box"]
                        break
            if not bbox:
                continue

            color = self.COLORS.get(status, self.COLORS["INFO"])
            x1, y1 = int(bbox.get("x1", 0)), int(bbox.get("y1", 0)) + banner_h
            x2, y2 = int(bbox.get("x2", 0)), int(bbox.get("y2", 0)) + banner_h
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 3)
            self._label(canvas, x1, y1, finding.get("rule_name", ""), color)

        # Draw legend at bottom
        legend_y0 = banner_h + h
        canvas[legend_y0:, :] = (30, 30, 30)
        font = cv2.FONT_HERSHEY_SIMPLEX
        x = 20
        for label, color in [("PASS", self.COLORS["PASS"]),
                             ("REVIEW", self.COLORS["REVIEW"]),
                             ("VIOLATION", self.COLORS["VIOLATION"])]:
            cv2.rectangle(canvas, (x, legend_y0 + 12), (x + 16, legend_y0 + 28), color, -1)
            cv2.putText(canvas, label, (x + 22, legend_y0 + 25),
                        font, 0.5, (230, 230, 230), 1, cv2.LINE_AA)
            x += 130

        cv2.imwrite(output_path, canvas)
        logger.info(f"Annotated image saved to {output_path}")
        return output_path

    def _label(self, canvas, x1, y1, text, color):
        text = (text or "")[:40]
        if not text:
            return
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale, thick = 0.55, 1
        (tw, th), _ = cv2.getTextSize(text, font, scale, thick)

        ly = y1 - 8 if y1 - th - 12 > 0 else y1 + th + 8
        chip = canvas.copy()
        cv2.rectangle(chip, (x1, ly - th - 6), (x1 + tw + 12, ly + 6), color, -1)
        cv2.addWeighted(chip, 0.85, canvas, 0.15, 0, canvas)

        text_color = (0, 0, 0) if color in (self.COLORS["PASS"], self.COLORS["REVIEW"], self.COLORS["INFO"]) else (255, 255, 255)
        cv2.putText(canvas, text, (x1 + 6, ly), font, scale, text_color, thick, cv2.LINE_AA)