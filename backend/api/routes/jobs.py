# backend/api/routes/jobs.py
from fastapi import APIRouter, HTTPException
from backend.services.job_manager import get_job, get_all_jobs

router = APIRouter()

@router.get("/jobs")
def list_jobs():
    return get_all_jobs()

@router.get("/jobs/{job_id}")
def get_job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return job