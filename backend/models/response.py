# backend/models/response.py
# Standard API response models.

from pydantic import BaseModel
from typing import Optional, Any


class UploadResponse(BaseModel):
    """Response returned after a successful file upload."""
    job_id: str
    filename: str
    message: str = "File uploaded and processing started"


class DriveResponse(BaseModel):
    """Response returned after a Google Drive job is queued."""
    job_id: str
    url: str
    message: str = "Google Drive URL queued for processing"


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    service: str
    version: str


class ErrorResponse(BaseModel):
    """Standard error response."""
    detail: str
    code: Optional[int] = None
