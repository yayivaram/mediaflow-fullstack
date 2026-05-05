# backend/main.py
# FastAPI application entry point for the MediaFlow backend.
#
# Run with:
#   cd mediaflow
#   python -m backend.main
# OR:
#   cd mediaflow/backend
#   python main.py

import sys
import os

# ---------------------------------------------------------------------------
# PATH SETUP
# Ensure the mediaflow/ root is on sys.path so that:
#   - `pipeline.*` imports work from anywhere
#   - `backend.*` imports work when running as a module
# ---------------------------------------------------------------------------
_MEDIAFLOW_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _MEDIAFLOW_ROOT not in sys.path:
    sys.path.insert(0, _MEDIAFLOW_ROOT)

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.core.config import settings
from backend.core.cors import setup_cors
from backend.api.routes import upload, jobs, download, drive

# ---------------------------------------------------------------------------
# APP INSTANCE
# ---------------------------------------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# MIDDLEWARE
# ---------------------------------------------------------------------------
setup_cors(app)

# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------
app.include_router(upload.router,   prefix="/api", tags=["Upload"])
app.include_router(jobs.router,     prefix="/api", tags=["Jobs"])
app.include_router(download.router, prefix="/api", tags=["Download"])
app.include_router(drive.router,    prefix="/api", tags=["Google Drive"])

# ---------------------------------------------------------------------------
# STATIC FILES — serve converted .md files directly
# ---------------------------------------------------------------------------
_OUTPUT_DIR = os.path.join(_MEDIAFLOW_ROOT, "output")
os.makedirs(_OUTPUT_DIR, exist_ok=True)
app.mount("/outputs", StaticFiles(directory=_OUTPUT_DIR), name="outputs")

# ---------------------------------------------------------------------------
# HEALTH CHECK
# ---------------------------------------------------------------------------
@app.get("/api/health", tags=["Health"])
async def health():
    """Quick liveness check for load balancers and monitoring."""
    return {
        "status": "ok",
        "service": "mediaflow-api",
        "version": settings.APP_VERSION,
    }


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint — redirects users to the API docs."""
    return {
        "message": "Welcome to MediaFlow API 🚀",
        "docs": "/docs",
        "health": "/api/health",
    }


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    print("🚀 Starting MediaFlow Backend...")
    print(f"📡 API running at: http://localhost:{settings.PORT}")
    print(f"📚 Docs at:        http://localhost:{settings.PORT}/docs")
    print(f"🔄 Reload:         {settings.RELOAD}")
    print()

    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD,
    )
