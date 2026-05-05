# backend/api/routes/upload.py
# POST /api/upload — accepts a file, saves it, creates a job, starts pipeline.

import os
import time
from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.services.job_manager import create_job
from backend.services.pipeline_service import start_pipeline
from backend.core.config import settings

router = APIRouter()


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a media file and start the conversion pipeline.

    Accepts: PDF, Audio (mp3/wav/m4a/ogg), Video (mp4/mov/avi/mkv),
             Image (png/jpg/jpeg/tiff/bmp), PowerPoint (ppt/pptx)

    Returns:
        {job_id, filename, message}
    """
    # ------------------------------------------------------------------
    # Validate file extension
    # ------------------------------------------------------------------
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    ext = os.path.splitext(file.filename)[1].lower()

    if ext not in settings.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type: '{ext}'. "
                f"Supported: {', '.join(sorted(settings.SUPPORTED_EXTENSIONS))}"
            ),
        )

    # ------------------------------------------------------------------
    # Save file with a unique timestamp suffix to avoid collisions
    # ------------------------------------------------------------------
    base_name = os.path.splitext(file.filename)[0]
    unique_name = f"{base_name}_{int(time.time())}{ext}"

    upload_dir = os.path.abspath(settings.UPLOAD_DIR)
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, unique_name)

    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    # ------------------------------------------------------------------
    # Create job record and launch background pipeline
    # ------------------------------------------------------------------
    job = create_job(unique_name, ext)
    start_pipeline(job["id"], file_path, unique_name)

    return {
        "job_id": job["id"],
        "filename": unique_name,
        "message": "File uploaded and processing started",
    }
