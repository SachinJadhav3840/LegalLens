
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class UploadResponse(BaseModel):
    image_id: str
    filename: str
    original_name: str
    file_path: str
    file_size: int
    content_type: str
    status: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UploadRequest(BaseModel):
    inspection_id: Optional[str] = None
    product_category: Optional[str] = None
