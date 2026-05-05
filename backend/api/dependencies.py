# backend/api/dependencies.py
# Shared FastAPI dependencies injected into route handlers.

import os
from fastapi import Header, HTTPException
from backend.core.config import settings


async def verify_upload_dir():
    """Ensure the upload directory exists before accepting files."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


async def get_output_dir() -> str:
    """Return the absolute path to the output directory."""
    output_dir = os.path.abspath(settings.OUTPUT_DIR)
    os.makedirs(output_dir, exist_ok=True)
    return output_dir
