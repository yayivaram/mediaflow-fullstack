import uuid, json, os
from datetime import datetime

_JOBS_FILE = os.path.join(os.path.dirname(__file__), "jobs.json")

def _load():
    if os.path.exists(_JOBS_FILE):
        with open(_JOBS_FILE, "r") as f:
            return json.load(f)
    return {}

def _save(jobs):
    with open(_JOBS_FILE, "w") as f:
        json.dump(jobs, f, indent=2)

def create_job(source: str, filetype: str):
    jobs = _load()
    job_id = str(uuid.uuid4())
    job = {
        "id": job_id,
        "source": source,
        "filetype": filetype,
        "status": "queued",
        "progress": 0,
        "message": "Queued...",
        "created_at": datetime.utcnow().isoformat(),
    }
    jobs[job_id] = job
    _save(jobs)
    return job

def get_job(job_id: str):
    return _load().get(job_id)

def get_all_jobs():
    return list(_load().values())

def update_job(job_id: str, **updates):
    jobs = _load()
    if job_id in jobs:
        jobs[job_id].update(updates)
        _save(jobs)

def delete_job(job_id: str):
    jobs = _load()
    if job_id in jobs:
        del jobs[job_id]
        _save(jobs)
        return True
    return False