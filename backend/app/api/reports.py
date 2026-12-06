
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
import logging

from app.services.report_generator import ReportGenerator
from app.services.inspection_store import store
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])
generator = ReportGenerator()


@router.post("/{inspection_id}/pdf")
async def generate_pdf(inspection_id: str):
    inspection = store.get(inspection_id)

    if not inspection:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    try:
        path = generator.generate(inspection)

        store.attach_report(
            inspection_id,
            pdf_path=path
        )

        report_id = Path(path).stem

        return {
            "report_id": report_id,
            "inspection_id": inspection_id,
            "pdf_path": path,
            "download_url": (
                f"/api/v1/reports/{report_id}/download"
            ),
        }

    except Exception as e:
        logger.exception("PDF generation failed")

        raise HTTPException(
            status_code=500,
            detail=f"PDF generation failed: {e}"
        )


@router.get("/{report_id}/download")
async def download_report(report_id: str):
    path = Path(settings.REPORT_DIR) / f"{report_id}.pdf"

    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    return FileResponse(
        str(path),
        media_type="application/pdf",
        filename=f"{report_id}.pdf",
    )
