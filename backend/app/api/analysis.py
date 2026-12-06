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


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_image(request: AnalysisRequest):
    image_path = request.image_path
    if not Path(image_path).exists():
        raise HTTPException(status_code=404, detail=f"Image not found: {image_path}")

    try:
        quality = image_processor.analyze_image_quality(image_path)
        ocr_results = ocr_service.extract_text(image_path)
        declarations = extractor.extract(ocr_results)
        compliance = rule_engine.evaluate(declarations, request.product_category or "general")

        annotation_id = uuid.uuid4().hex[:8]
        annotated_filename = f"annotated_{annotation_id}.jpg"
        annotated_path = os.path.join(settings.UPLOAD_DIR, annotated_filename)
        annotated_url = None
        try:
            annotator.annotate(
                image_path,
                declarations,
                compliance.get("findings", []),
                annotated_path,
            )
            annotated_url = f"http://localhost:8000/uploads/{annotated_filename}"
        except Exception:
            annotated_path = None
            annotated_url = None

        return AnalysisResponse(
            analysis_id=str(uuid.uuid4()),
            image_path=image_path,
            annotated_image_path=annotated_path,
            annotated_image_url=annotated_url,
            quality=QualityResponse(**quality),
            ocr_results=[OCRResponse(**r) for r in ocr_results],
            declarations=declarations,
            compliance=compliance,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/quality")
async def analyze_quality(request: AnalysisRequest):
    image_path = request.image_path
    if not Path(image_path).exists():
        raise HTTPException(status_code=404, detail=f"Image not found: {image_path}")
    return image_processor.analyze_image_quality(image_path)


@router.post("/ocr")
async def extract_text(request: AnalysisRequest):
    image_path = request.image_path
    if not Path(image_path).exists():
        raise HTTPException(status_code=404, detail=f"Image not found: {image_path}")
    results = ocr_service.extract_text(image_path)
    return {"ocr_results": results, "total_texts": len(results)}


@router.post("/declarations")
async def extract_declarations(request: AnalysisRequest):
    image_path = request.image_path
    if not Path(image_path).exists():
        raise HTTPException(status_code=404, detail=f"Image not found: {image_path}")
    ocr_results = ocr_service.extract_text(image_path)
    declarations = extractor.extract(ocr_results)
    return {"declarations": declarations}