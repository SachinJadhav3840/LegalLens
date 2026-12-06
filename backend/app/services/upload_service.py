import uuid
import shutil
from datetime import datetime
from fastapi import UploadFile, HTTPException
from pathlib import Path

from app.core.config import settings


class UploadService:
    """Service for handling file uploads"""

    ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
    ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png', 'image/webp'}

    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def validate_file(self, file: UploadFile) -> None:
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)

        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE // 1024 // 1024}MB",
            )

        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in self.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Allowed: {', '.join(self.ALLOWED_EXTENSIONS)}",
            )

        if file.content_type not in self.ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"MIME type not allowed. Allowed: {', '.join(self.ALLOWED_MIME_TYPES)}",
            )

    def generate_filename(self, original_filename: str) -> str:
        extension = Path(original_filename).suffix
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        return f"{timestamp}_{unique_id}{extension}"

    async def save_upload(self, file: UploadFile) -> dict:
        self.validate_file(file)
        filename = self.generate_filename(file.filename)
        file_path = self.upload_dir / filename

        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

        return {
            "filename": filename,
            "original_name": file.filename,
            "file_path": str(file_path),
            "file_size": file_path.stat().st_size,
            "content_type": file.content_type,
            "uploaded_at": datetime.now().isoformat(),
        }