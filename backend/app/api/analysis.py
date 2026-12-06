
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from pathlib import Path
import uuid
import os

from app.services.image_processor import ImageProcessor
from app.services.ocr_service import OCRService
from app.services.declaration_extractor import DeclarationExtractor
from app.services.rule_engine import RuleEngine
from app.services.annotation_service import AnnotationService
from app.core.config import settings

router = APIRouter(prefix="/api/v1/analysis", tags=["Analysis"])

image_processor = ImageProcessor()
ocr_service = OCRService()
extractor = DeclarationExtractor()
rule_engine = RuleEngine()
annotator = AnnotationService()


class AnalysisRequest(BaseModel):
    image_path: str
    product_category: Optional[str] = "general"


class QualityResponse(BaseModel):
    quality_score: float
    status: str
    recommendation: str
    metrics: Dict[str, Any]


class OCRResponse(BaseModel):
    text: str
    confidence: float
    bounding_box: Dict[str, float]


class AnalysisResponse(BaseModel):
    analysis_id: str
    image_path: str
    annotated_image_path: Optional[str] = None
    annotated_image_url: Optional[str] = None
    quality: QualityResponse
    ocr_results: List[OCRResponse]
    declarations: Dict[str, Any]
    compliance: Dict[str, Any]


def resolve_image_path(image_path: str) -> Path:
    """
    Resolve uploaded image paths consistently on Windows and Linux.
    Supports absolute paths and paths relative to the backend directory.
    """
    normalized_path = image_path.replace("\\", "/")
    path = Path(normalized_path)

    if path.is_absolute() and path.exists():
        return path

    candidates = [
        path,
        Path(settings.UPLOAD_DIR) / path.name,
        Path.cwd() / path,
    ]

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate.resolve()

    raise HTTPException(
        status_code=404,
        detail=f"Image not found: {image_path}"
    )


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_image(request: AnalysisRequest):

    image_file = resolve_image_path(request.image_path)
    image_path = str(image_file)

    try:
        # Analyze image quality
        quality = image_processor.analyze_image_quality(image_path)

        # Extract text using OCR
        ocr_results = ocr_service.extract_text(image_path)

        # Extract declarations
        declarations = extractor.extract(ocr_results)

        # Evaluate compliance
        compliance = rule_engine.evaluate(
            declarations,
            request.product_category or "general"
        )

        # Generate annotated image
        annotation_id = uuid.uuid4().hex[:8]
        annotated_filename = f"annotated_{annotation_id}.jpg"

        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        annotated_path = upload_dir / annotated_filename

        annotated_image_path = None
        annotated_image_url = None

        try:
            annotator.annotate(
                image_path,
                declarations,
                compliance.get("findings", []),
                str(annotated_path),
            )

            if annotated_path.exists():
                annotated_image_path = str(annotated_path.resolve())

                # Relative URL works on both local and deployed backend.
                annotated_image_url = f"/uploads/{annotated_filename}"

        except Exception:
            import logging
            logging.getLogger(__name__).exception(
                "Image annotation failed"
            )

        return AnalysisResponse(
            analysis_id=str(uuid.uuid4()),
            image_path=image_path,
            annotated_image_path=annotated_image_path,
            annotated_image_url=annotated_image_url,
            quality=QualityResponse(**quality),
            ocr_results=[
                OCRResponse(**result) for result in ocr_results
            ],
            declarations=declarations,
            compliance=compliance,
        )

    except HTTPException:
        raise

    except Exception as e:
        import logging
        logging.getLogger(__name__).exception(
            "Image analysis failed"
        )

        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )


@router.post("/quality")
async def analyze_quality(request: AnalysisRequest):

    image_file = resolve_image_path(request.image_path)

    return image_processor.analyze_image_quality(str(image_file))


@router.post("/ocr")
async def extract_text(request: AnalysisRequest):

    image_file = resolve_image_path(request.image_path)

    results = ocr_service.extract_text(str(image_file))

    return {
        "ocr_results": results,
        "total_texts": len(results)
    }


@router.post("/declarations")
async def extract_declarations(request: AnalysisRequest):

    image_file = resolve_image_path(request.image_path)

    ocr_results = ocr_service.extract_text(str(image_file))
    declarations = extractor.extract(ocr_results)

    return {
        "declarations": declarations
    }
