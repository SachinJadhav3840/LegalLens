from fastapi import APIRouter, UploadFile, File, HTTPException
import uuid

from app.services.upload_service import UploadService
from app.schemas.upload import UploadResponse

router = APIRouter(prefix="/api/v1/uploads", tags=["Uploads"])
upload_service = UploadService()


@router.post("/", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
    """Upload a product image for inspection."""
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
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/")
async def list_uploads():
    """List all uploaded files."""
    files = []
    upload_dir = upload_service.upload_dir
    for file_path in upload_dir.iterdir():
        if file_path.is_file():
            files.append({
                "filename": file_path.name,
                "size": file_path.stat().st_size,
                "created": file_path.stat().st_ctime,
            })
    return {"files": files}