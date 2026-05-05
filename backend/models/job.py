# backend/models/job.py
# Pydantic models for job data structures.

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class JobStatus(str):
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"
    ERROR = "error"


class Job(BaseModel):
    """Represents a single conversion job."""
    id: str
    filename: str
    filetype: str
    icon: str
    status: str                    # queued | processing | done | error
    progress: int                  # 0–100
    message: str
    output_file: Optional[str] = None
    preview: Optional[str] = None
    word_count: int = 0
    char_count: int = 0
    created_at: str
    error: Optional[str] = None


class JobCreate(BaseModel):
    """Input model for creating a job (internal use)."""
    filename: str
    ext: str
