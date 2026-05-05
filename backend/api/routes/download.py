# backend/api/routes/download.py
import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()

# Project root is 3 levels up from this file (backend/api/routes/download.py)
_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )
)
_OUTPUT_DIR = os.path.join(_PROJECT_ROOT, "output")


@router.get("/download/{filename:path}")
def download_file(filename: str):
    """
    Serve a converted .md file from the flat output/ directory.
    filename may be just "Voter id.md" or include a subfolder (legacy).
    """
    # Strip any leading slashes or path separators
    filename = filename.lstrip("/\\")

    file_path = os.path.join(_OUTPUT_DIR, filename)

    # Security: make sure the resolved path is still inside output/
    file_path = os.path.realpath(file_path)
    output_dir_real = os.path.realpath(_OUTPUT_DIR)
    if not file_path.startswith(output_dir_real):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=404,
            detail=f"File not found: '{filename}'. It may still be processing or the path is wrong."
        )

    return FileResponse(
        path=file_path,
        media_type="text/markdown",
        filename=os.path.basename(file_path),
    )