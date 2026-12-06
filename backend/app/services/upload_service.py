
import uuid
import shutil
import logging

from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile, HTTPException

from app.core.config import settings


logger = logging.getLogger(__name__)


class UploadService:
    """Service for securely saving uploaded product images."""

    ALLOWED_EXTENSIONS = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }

    ALLOWED_MIME_TYPES = {
        "image/jpeg",
        "image/png",
        "image/webp",
    }

    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR).resolve()
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def validate_file(self, file: UploadFile) -> None:
        if not file or not file.filename:
            raise HTTPException(
                status_code=400,
                detail="No file was provided."
            )

        extension = Path(file.filename).suffix.lower()

        if extension not in self.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported image format. Upload JPG, JPEG, PNG or WEBP."
            )

        if file.content_type not in self.ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Invalid image MIME type."
            )

        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded image is empty."
            )

        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"File too large. Maximum size: "
                    f"{settings.MAX_UPLOAD_SIZE // (1024 * 1024)} MB."
                )
            )

    def generate_filename(self, original_filename: str) -> str:
        extension = Path(original_filename).suffix.lower()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]

        return f"{timestamp}_{unique_id}{extension}"

    async def save_upload(self, file: UploadFile) -> dict:
        self.validate_file(file)

        filename = self.generate_filename(file.filename)
        file_path = self.upload_dir / filename

        try:
            file.file.seek(0)

            with file_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            if not file_path.exists() or file_path.stat().st_size == 0:
                raise RuntimeError("Uploaded file was not saved correctly.")

            logger.info("Image uploaded successfully: %s", filename)

            return {
                "filename": filename,
                "original_name": file.filename,
                "file_path": str(file_path.resolve()),
                "file_size": file_path.stat().st_size,
                "content_type": file.content_type,
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
            }

        except HTTPException:
            raise

        except Exception as e:
            if file_path.exists():
                file_path.unlink(missing_ok=True)

            logger.exception("Failed to save uploaded image")

            raise HTTPException(
                status_code=500,
                detail=f"Failed to save uploaded image: {str(e)}"
            )
