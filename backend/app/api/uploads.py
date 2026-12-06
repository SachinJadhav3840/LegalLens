
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import uuid
import logging

from app.services.upload_service import UploadService
from app.schemas.upload import UploadResponse
from app.core.config import settings

router = APIRouter(prefix="/api/v1/uploads", tags=["Uploads"])

logger = logging.getLogger(__name__)

upload_service = UploadService()


@router.post("/", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
    """Upload a product image for inspection."""

    if not file or not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No image file was provided."
        )

    allowed_extensions = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
        ".bmp",
        ".tif",
        ".tiff",
    }

    extension = Path(file.filename).suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Please upload JPG, JPEG, PNG, WEBP, BMP or TIFF."
        )

    try:
        result = await upload_service.save_upload(file)

        return UploadResponse(
            image_id=str(uuid.uuid4()),
            filename=result["filename"],
            original_name=result["original_name"],
            file_path=result["file_path"],
            file_size=result["file_size"],
            content_type=result["content_type"],
            status="uploaded",
            uploaded_at=result["uploaded_at"],
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.exception("Image upload failed")

        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {str(e)}"
        )


@router.get("/")
async def list_uploads():
    """List all uploaded files."""

    try:
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        files = []

        for file_path in upload_dir.iterdir():
            if file_path.is_file() and not file_path.name.startswith("annotated_"):
                files.append({
                    "filename": file_path.name,
                    "size": file_path.stat().st_size,
                    "created": file_path.stat().st_ctime,
                })

        files.sort(
            key=lambda item: item["created"],
            reverse=True
        )

        return {
            "total": len(files),
            "files": files,
        }

    except Exception:
        logger.exception("Unable to list uploaded files")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve uploaded files."
        )
