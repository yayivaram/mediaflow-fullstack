# backend/api/routes/drive.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.services.job_manager import create_job
from backend.services.pipeline_service import start_drive_pipeline, start_web_pipeline
from pipeline.utils.drive_processor import is_drive_url, is_web_url

router = APIRouter()


class DriveRequest(BaseModel):
    url: str
    url_type: str = "auto"   # "auto" | "drive" | "web"


@router.post("/drive")
async def process_url(request: DriveRequest):
    url = request.url.strip()

    if not url:
        raise HTTPException(status_code=400, detail="URL cannot be empty.")

    # ── Auto-detect URL type ───────────────────────────────────────────────
    if request.url_type == "drive" or is_drive_url(url):
        if not is_drive_url(url):
            raise HTTPException(
                status_code=400,
                detail="Invalid Google Drive URL. Must be from drive.google.com or docs.google.com.",
            )
        job = create_job(url, "drive")
        start_drive_pipeline(job["id"], url)
        return {
            "job_id": job["id"],
            "url": url,
            "type": "drive",
            "message": "Google Drive URL queued for processing",
        }

    elif request.url_type == "web" or is_web_url(url):
        job = create_job(url, "web")
        start_web_pipeline(job["id"], url)
        return {
            "job_id": job["id"],
            "url": url,
            "type": "web",
            "message": "Web URL queued for processing",
        }

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid URL. Must be a Google Drive link or a valid http/https web URL.",
        )