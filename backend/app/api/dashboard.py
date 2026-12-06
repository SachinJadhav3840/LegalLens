
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

from app.services.inspection_store import store


router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"]
)


class SaveInspectionRequest(BaseModel):
    product_category: Optional[str] = None
    product_name: Optional[str] = None

    overall_status: str = "REVIEW"
    compliance_score: float = 0.0

    image_path: Optional[str] = None
    annotated_image_url: Optional[str] = None

    ocr_results: List[Dict[str, Any]] = Field(default_factory=list)
    violations: List[Dict[str, Any]] = Field(default_factory=list)

    declarations: Optional[Dict[str, Any]] = None
    compliance: Optional[Dict[str, Any]] = None


@router.get("/summary")
async def get_summary():
    return store.summary()


@router.get("/inspections")
async def list_inspections():
    return {
        "inspections": store.list_all()
    }


@router.post("/inspections")
async def save_inspection(payload: SaveInspectionRequest):
    try:
        return store.create(payload.model_dump())
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save inspection: {str(e)}"
        )


@router.get("/inspections/{inspection_id}")
async def get_inspection(inspection_id: str):
    item = store.get(inspection_id)

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    return item


@router.delete("/inspections/{inspection_id}")
async def delete_inspection(inspection_id: str):
    ok = store.delete(inspection_id)

    if not ok:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    return {
        "deleted": inspection_id
    }


@router.delete("/inspections")
async def clear_all_inspections():
    count = store.clear_all()

    return {
        "deleted_count": count
    }
