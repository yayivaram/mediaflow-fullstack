# MediaFlow — Full Project Reference Document
> Paste this into a new Claude conversation to get errors fixed.

---

## 🗂️ Project Structure

```
mdfiles/                                  ← project root
├── app.py                                # PRIMARY entry point — FastAPI v2.0.0, serves UI + API on :8000
├── main.py                               # CLI-only entry point — run pipeline directly from terminal
├── requirements.txt                      # All Python dependencies (unpinned for CLI; pinned block for backend)
├── docker-compose.yml                    # Docker: backend (:8000) + frontend (:3000)
├── .env.example                          # Root-level env template
│
├── pipeline/                             # Backend pipeline package (used by backend/ routes)
│   ├── __init__.py
│   ├── extract/
│   │   ├── base_extractor.py             # Abstract base — all extractors inherit this
│   │   ├── pdf_extractor.py              # PDF → text  (pdfplumber)
│   │   ├── audio_extractor.py            # Audio → text  (openai-whisper)
│   │   ├── video_extractor.py            # Video → text  (moviepy + ffmpeg + whisper)
│   │   ├── image_extractor.py            # Image → text  (easyocr)
│   │   ├── pptx_extractor.py             # PowerPoint → text  (python-pptx)
│   │   ├── web_extractor.py              # URL → text  (requests + beautifulsoup4)
│   │   └── drive_extractor.py            # Google Drive → download folder  (gdown)
│   ├── transform/
│   │   ├── text_cleaner.py               # Normalises raw text
│   │   └── markdown_converter.py         # Converts cleaned text → Markdown
│   └── utils/
│       ├── drive_processor.py            # Drive + Web URL helpers; process_drive_folder(); process_web_url()
│       ├── file_handler.py               # FileHandler class (used by main.py CLI)
│       └── logger.py
│
├── extract/                              # Root-level extractors — used ONLY by main.py (CLI)
│   ├── base_extractor.py
│   ├── pdf_extractor.py
│   ├── audio_extractor.py
│   ├── video_extractor.py
│   ├── image_extractor.py
│   ├── pptx_extractor.py
│   └── web_extractor.py
│
├── transform/                            # Root-level transform — used ONLY by main.py (CLI)
│   ├── text_cleaner.py
│   └── markdown_converter.py
│
├── utils/                                # Root-level utils — used ONLY by main.py (CLI)
│   ├── file_handler.py
│   └── logger.py
│
├── backend/
│   ├── main.py                           # Standalone backend entry point (API only, no UI)
│   ├── .env.example                      # Backend env template
│   ├── api/routes/
│   │   ├── upload.py                     # POST /api/upload
│   │   ├── jobs.py                       # GET /api/jobs, GET /api/jobs/{id}
│   │   ├── download.py                   # GET /api/download/{file}
│   │   └── drive.py                      # POST /api/drive  (handles Drive AND web URLs)
│   ├── services/
│   │   ├── job_manager.py                # JSON-file-backed job store (jobs.json)
│   │   └── pipeline_service.py           # Background thread runners (file, drive, web)
│   ├── models/
│   │   ├── job.py
│   │   └── response.py
│   └── core/
│       ├── config.py                     # Settings class — reads from env vars / .env
│       └── cors.py                       # setup_cors() helper
│
├── frontend/                             # Next.js 14 frontend (optional — separate from UI served by app.py)
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   └── src/
│
├── output/                               # ALL .md output files saved here (flat — no subfolders)
├── data/                                 # Input files + drive_downloads/ temp folder
├── static/                               # CSS, JS assets served by app.py
└── templates/index.html                  # Single-page UI (served by app.py)
```

---

## 🔄 Full Data Flow

### A) File Upload (POST /api/upload)

```
User uploads file via UI
        ↓
POST /api/upload   (backend/api/routes/upload.py)
        ↓
Validates extension against settings.SUPPORTED_EXTENSIONS
Saves file to backend/data/uploads/<name>_<timestamp>.<ext>
        ↓
create_job(filename, ext)   (backend/services/job_manager.py)
start_pipeline(job_id, file_path, filename)   (backend/services/pipeline_service.py)
        ↓
run_pipeline() runs in background daemon thread
        ↓
  progress=20  "Extracting content..."
  get_extractor(ext, file_path) → correct extractor
    ├── .pdf   → PDFExtractor(path).extract()  → list[str] joined
    ├── audio  → AudioExtractor().extract(path)
    ├── video  → VideoExtractor().extract(path)
    ├── image  → ImageExtractor().extract(path)
    └── .pptx  → PptxExtractor().extract(path)
        ↓
  progress=50  clean_text(raw_text)
  progress=75  MarkdownConverter(title).convert([cleaned])
  progress=90  Save → output/<title>.md   (flat, no subfolder)
  progress=100 update_job(done, preview, output_file, word_count, char_count)
        ↓
Frontend polls GET /api/jobs/{id} → displays result
```

### B) Google Drive URL (POST /api/drive, type=drive)

```
User submits Google Drive URL via UI
        ↓
POST /api/drive   (backend/api/routes/drive.py)
        ↓
is_drive_url(url) validates it   (pipeline/utils/drive_processor.py)
        ↓
create_job(url, "drive")   (backend/services/job_manager.py)
start_drive_pipeline(job_id, url)   (backend/services/pipeline_service.py)
        ↓
run_drive_pipeline() runs in background daemon thread
        ↓
  progress=10  "Connecting to Google Drive..."
  DriveExtractor().extract(url)
    ├── /folders/ URL  →  gdown.download_folder()  →  data/drive_downloads/
    └── /file/d/  URL  →  gdown.download()         →  data/drive_downloads/
  Returns: path to data/drive_downloads/
        ↓
  progress=60  "Converting files to Markdown..."
  process_drive_folder(download_folder, url)
    ├── get_all_files()  — recursive os.walk, skip hidden/temp files
    ├── For each file:
    │     extract_file(path, ext)
    │       ├── .pdf   → PDFExtractor(path).extract()  → list[str] joined
    │       ├── audio  → AudioExtractor().extract(path)
    │       ├── video  → VideoExtractor().extract(path)
    │       ├── image  → ImageExtractor().extract(path)
    │       └── .pptx  → PptxExtractor().extract(path)
    │     clean_text(raw)   (pipeline/transform/text_cleaner.py)
    │     MarkdownConverter(title).convert([cleaned])
    │     Save → output/<title>.md   ← FLAT output/, collision-safe timestamp suffix
    └── shutil.rmtree(download_folder)   — cleanup temp files
  Returns: {total, converted, skipped, output_folder="output", md_files}
        ↓
  progress=100  update_job(done, preview, summary, drive_folder="output")
        ↓
Frontend polls GET /api/jobs/{id} → displays result
```

### C) Web URL (POST /api/drive, type=web or auto-detected)

```
User submits http/https URL via UI
        ↓
POST /api/drive   (backend/api/routes/drive.py)
        ↓
is_web_url(url) validates it   (pipeline/utils/drive_processor.py)
        ↓
create_job(url, "web")
start_web_pipeline(job_id, url)
        ↓
run_web_pipeline() runs in background daemon thread
        ↓
  progress=20  "Fetching web page..."
  process_web_url(url)   (pipeline/utils/drive_processor.py)
    ├── WebExtractor().extract(url)  — requests + BeautifulSoup
    ├── clean_text(raw)
    ├── slug = sanitised URL → title
    ├── MarkdownConverter(title).convert([cleaned])
    └── Save → output/<slug>.md   (collision-safe timestamp suffix)
  Returns: {converted=1, output_folder="output", md_files}
        ↓
  progress=100  update_job(done, preview, output_file)
```

### D) CLI (python main.py)

```
python main.py [file_or_url]
        ↓
auto_detect_input(data/)  OR  resolve CLI arg
        ↓
get_extractor(input_path)  →  correct extractor
        ↓
extractor.extract()  →  raw text / list[str]
        ↓
clean_text()  →  MarkdownConverter().convert()
        ↓
FileHandler.save_markdown()  →  output/<title>.md
```

---

## 📄 FILE: app.py  *(primary entry point)*

```python
# Serves BOTH the UI (templates/index.html) AND the full REST API
# from one FastAPI application on http://localhost:8000
# Version: 2.0.0

import sys, os
_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from backend.api.routes import upload, jobs, download, drive
from backend.core.config import settings

app = FastAPI(title="MediaFlow", version="2.0.0", docs_url="/docs", redoc_url="/redoc")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(upload.router,   prefix="/api", tags=["Upload"])
app.include_router(jobs.router,     prefix="/api", tags=["Jobs"])
app.include_router(download.router, prefix="/api", tags=["Download"])
app.include_router(drive.router,    prefix="/api", tags=["Google Drive"])

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "mediaflow", "version": "2.0.0"}

# Serve static assets
app.mount("/static",  StaticFiles(directory=os.path.join(_ROOT, "static")),  name="static")
app.mount("/outputs", StaticFiles(directory=os.path.join(_ROOT, "output")),  name="outputs")

# Serve the single-page UI for all non-API routes
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def serve_ui():
    with open(os.path.join(_ROOT, "templates", "index.html"), "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host=os.getenv("HOST", "0.0.0.0"), port=port, reload=True)
```

---

## 📄 FILE: backend/core/config.py

```python
import os
from dotenv import load_dotenv
load_dotenv()

class Settings:
    APP_NAME: str = "MediaFlow API"
    APP_VERSION: str = "2.0.0"
    APP_DESCRIPTION: str = "Media to Markdown Conversion Pipeline"

    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    RELOAD: bool = os.getenv("RELOAD", "true").lower() == "true"

    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")

    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "backend/data/uploads")
    OUTPUT_DIR: str = os.getenv("OUTPUT_DIR", "output")
    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", str(500 * 1024 * 1024)))

    SUPPORTED_EXTENSIONS: set[str] = {
        ".pdf",
        ".mp3", ".wav", ".m4a", ".ogg",
        ".mp4", ".mov", ".avi", ".mkv",
        ".png", ".jpg", ".jpeg", ".tiff", ".bmp",
        ".ppt", ".pptx",
    }

settings = Settings()
```

---

## 📄 FILE: backend/services/job_manager.py  *(JSON-file-backed — NOT in-memory)*

```python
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
        "source": source,       # ← filename OR url (not split into filename/filetype/icon)
        "filetype": filetype,   # ← ext string or "drive" or "web"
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
    return list(_load().values())   # ← returns list, not dict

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
```

> ⚠️ **Critical differences from old version:**
> - Jobs are **persisted to `backend/services/jobs.json`** — survive server restarts
> - `create_job()` takes `source` (not `filename`) — stores the raw filename or URL
> - `get_all_jobs()` returns a **`list`**, not a `dict`
> - No `FILE_TYPES` map, no `icon` field in job schema

---

## 📄 FILE: backend/api/routes/drive.py  *(handles Drive AND web URLs)*

```python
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

    # Auto-detect URL type
    if request.url_type == "drive" or is_drive_url(url):
        if not is_drive_url(url):
            raise HTTPException(status_code=400,
                detail="Invalid Google Drive URL. Must be from drive.google.com or docs.google.com.")
        job = create_job(url, "drive")
        start_drive_pipeline(job["id"], url)
        return {"job_id": job["id"], "url": url, "type": "drive",
                "message": "Google Drive URL queued for processing"}

    elif request.url_type == "web" or is_web_url(url):
        job = create_job(url, "web")
        start_web_pipeline(job["id"], url)
        return {"job_id": job["id"], "url": url, "type": "web",
                "message": "Web URL queued for processing"}

    else:
        raise HTTPException(status_code=400,
            detail="Invalid URL. Must be a Google Drive link or a valid http/https web URL.")
```

---

## 📄 FILE: backend/services/pipeline_service.py

```python
import threading, os, sys

_MEDIAFLOW_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _MEDIAFLOW_ROOT not in sys.path:
    sys.path.insert(0, _MEDIAFLOW_ROOT)

from backend.services.job_manager import update_job


# ── File upload pipeline ───────────────────────────────────────────────────────

def get_extractor(ext: str, file_path: str):
    if ext == ".pdf":
        from pipeline.extract.pdf_extractor import PDFExtractor; return PDFExtractor(file_path)
    elif ext in (".mp3", ".wav", ".m4a", ".ogg"):
        from pipeline.extract.audio_extractor import AudioExtractor; return AudioExtractor()
    elif ext in (".mp4", ".mov", ".avi", ".mkv"):
        from pipeline.extract.video_extractor import VideoExtractor; return VideoExtractor()
    elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".bmp"):
        from pipeline.extract.image_extractor import ImageExtractor; return ImageExtractor()
    elif ext in (".ppt", ".pptx"):
        from pipeline.extract.pptx_extractor import PptxExtractor; return PptxExtractor()
    else:
        raise Exception(f"Unsupported file type: '{ext}'")

def run_pipeline(job_id: str, file_path: str, filename: str) -> None:
    try:
        ext = os.path.splitext(filename)[1].lower()
        update_job(job_id, status="processing", progress=20, message="Extracting content...")
        extractor = get_extractor(ext, file_path)
        raw_text = "\n\n".join(extractor.extract()) if ext == ".pdf" else extractor.extract(file_path)

        if not raw_text or not raw_text.strip():
            update_job(job_id, status="error", progress=0,
                       message="No extractable content found.", error="Empty extraction result"); return

        update_job(job_id, progress=50, message="Cleaning text...")
        from pipeline.transform.text_cleaner import clean_text
        cleaned = clean_text(raw_text)

        update_job(job_id, progress=75, message="Converting to Markdown...")
        from pipeline.transform.markdown_converter import MarkdownConverter
        title = os.path.splitext(filename)[0]
        markdown = MarkdownConverter(title=title).convert([cleaned])

        update_job(job_id, progress=90, message="Saving output...")
        output_dir = os.path.join(_MEDIAFLOW_ROOT, "output")
        os.makedirs(output_dir, exist_ok=True)
        output_file = f"{title}.md"
        with open(os.path.join(output_dir, output_file), "w", encoding="utf-8") as f:
            f.write(markdown)

        update_job(job_id, status="done", progress=100, message="Conversion complete! ✨",
                   output_file=output_file, preview=markdown[:2000],
                   word_count=len(markdown.split()), char_count=len(markdown))
    except Exception as e:
        update_job(job_id, status="error", progress=0,
                   message=f"Pipeline failed: {str(e)}", error=str(e))


# ── Google Drive pipeline ──────────────────────────────────────────────────────

def run_drive_pipeline(job_id: str, drive_url: str) -> None:
    try:
        update_job(job_id, status="processing", progress=10, message="Connecting to Google Drive...")
        from pipeline.extract.drive_extractor import DriveExtractor
        update_job(job_id, progress=30, message="Downloading files from Drive...")
        download_folder = DriveExtractor().extract(drive_url)   # ← returns FOLDER PATH, not text

        update_job(job_id, progress=60, message="Converting files to Markdown...")
        from pipeline.utils.drive_processor import process_drive_folder
        results = process_drive_folder(download_folder, drive_url)

        if results["converted"] == 0:
            update_job(job_id, status="error", progress=0,
                       message=f"No files converted. {results['skipped']} skipped.",
                       error="Zero files converted"); return

        summary = f"✅ {results['converted']} file(s) converted"
        if results["skipped"] > 0:
            summary += f", {results['skipped']} skipped"

        output_dir = os.path.join(_MEDIAFLOW_ROOT, "output")
        md_files = results.get("md_files", [])
        preview_text, first_output_file = "", None

        if md_files:
            first_output_file = md_files[0]   # just filename, no subfolder prefix
            first_path = os.path.join(output_dir, md_files[0])
            if os.path.exists(first_path):
                with open(first_path, "r", encoding="utf-8") as f:
                    content = f.read()
                preview_text = f"### 📄 {md_files[0]}\n{content[:1500]}"
                if len(md_files) > 1:
                    preview_text += "\n\n---\n### Other files:\n" + "".join(f"- {m}\n" for m in md_files[1:])

        update_job(job_id, status="done", progress=100, message=summary,
                   output_file=first_output_file, preview=preview_text,
                   word_count=results["converted"], char_count=results["total"],
                   drive_folder="output")   # ← always "output" (flat)
    except Exception as e:
        update_job(job_id, status="error", progress=0,
                   message=f"Drive pipeline failed: {str(e)}", error=str(e))


# ── Web URL pipeline ───────────────────────────────────────────────────────────

def run_web_pipeline(job_id: str, url: str) -> None:
    try:
        update_job(job_id, status="processing", progress=20, message="Fetching web page...")
        from pipeline.utils.drive_processor import process_web_url
        results = process_web_url(url)

        output_dir = os.path.join(_MEDIAFLOW_ROOT, "output")
        md_files = results.get("md_files", [])
        preview_text, first_output_file = "", None

        if md_files:
            first_output_file = md_files[0]
            first_path = os.path.join(output_dir, md_files[0])
            if os.path.exists(first_path):
                with open(first_path, "r", encoding="utf-8") as f:
                    content = f.read()
                preview_text = f"### 🌐 {md_files[0]}\n{content[:1500]}"

        update_job(job_id, status="done", progress=100,
                   message="✅ Web page converted to Markdown!",
                   output_file=first_output_file, preview=preview_text,
                   word_count=results["converted"], char_count=1)
    except Exception as e:
        update_job(job_id, status="error", progress=0,
                   message=f"Web pipeline failed: {str(e)}", error=str(e))


# ── Thread starters ────────────────────────────────────────────────────────────

def start_pipeline(job_id: str, file_path: str, filename: str) -> None:
    threading.Thread(target=run_pipeline, args=(job_id, file_path, filename), daemon=True).start()

def start_drive_pipeline(job_id: str, drive_url: str) -> None:
    threading.Thread(target=run_drive_pipeline, args=(job_id, drive_url), daemon=True).start()

def start_web_pipeline(job_id: str, url: str) -> None:
    threading.Thread(target=run_web_pipeline, args=(job_id, url), daemon=True).start()
```

---

## 📄 FILE: pipeline/utils/drive_processor.py

```python
import os, re, shutil, time
from typing import Optional

EXTRACTOR_MAP = {
    ".pdf":  "pdf",
    ".mp3":  "audio", ".wav": "audio", ".m4a": "audio", ".ogg": "audio",
    ".mp4":  "video", ".mov": "video", ".avi": "video", ".mkv": "video",
    ".png":  "image", ".jpg": "image", ".jpeg": "image",
    ".tiff": "image", ".bmp": "image",
    ".ppt":  "pptx",  ".pptx": "pptx",
}

_DRIVE_FILE_ID_PATTERNS = [
    r"drive\.google\.com/file/d/([a-zA-Z0-9_-]+)",
    r"drive\.google\.com/open\?id=([a-zA-Z0-9_-]+)",
    r"docs\.google\.com/\w+/d/([a-zA-Z0-9_-]+)",
    r"/folders/([a-zA-Z0-9_-]+)",
    r"id=([a-zA-Z0-9_-]+)",
]

def extract_file_id(url: str) -> Optional[str]: ...
def to_download_url(url_or_id: str) -> str: ...

def is_drive_url(url: str) -> bool:
    return "drive.google.com" in url or "docs.google.com" in url

def is_web_url(url: str) -> bool:          # ← NEW in current version
    return url.startswith("http://") or url.startswith("https://")

def get_all_files(folder_path: str) -> list:
    """Recursively collect all non-hidden, non-temp files."""
    ...

def extract_file(file_path: str, ext: str) -> str:
    """Route a single file to the correct pipeline extractor."""
    ...

def process_drive_folder(download_folder: str, drive_url: str) -> dict:
    """
    Walk download_folder, extract+convert each supported file to Markdown.
    All output goes directly into output/ (FLAT — no timestamped subfolders).
    Collision-safe: appends _<timestamp> to filename if file already exists.

    Returns: {total, converted, skipped, output_folder="output", md_files}
    """
    # project_root = 3x dirname up from pipeline/utils/drive_processor.py = mdfiles/
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    output_folder = os.path.join(project_root, "output")
    ...

def process_web_url(url: str) -> dict:     # ← NEW in current version
    """
    Extract text from a web URL and convert to Markdown.
    Saves directly into output/ (flat, same as Drive outputs).
    Slug derived from URL; collision-safe timestamp suffix.

    Returns: {converted=1, output_folder="output", md_files=[filename]}
    """
    ...
```

---

## 📄 FILE: pipeline/extract/drive_extractor.py

```python
import os, re, shutil, gdown
from pipeline.extract.base_extractor import BaseExtractor

class DriveExtractor(BaseExtractor):
    """
    Downloads files from Google Drive (single file or entire folder).
    extract() returns the PATH to the download folder (not text).
    The caller (pipeline_service) passes that folder to process_drive_folder().
    """

    def extract(self, input_path: str) -> str:
        """Returns: str — absolute path to data/drive_downloads/ folder."""
        if "drive.google.com" not in input_path and "docs.google.com" not in input_path:
            raise ValueError(f"❌ Invalid Google Drive URL: '{input_path}'")

        # __file__ = pipeline/extract/drive_extractor.py
        # 3x dirname → pipeline/extract/ → pipeline/ → project root (mdfiles/)
        project_root = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
        download_folder = os.path.join(project_root, "data", "drive_downloads")

        if os.path.exists(download_folder):
            shutil.rmtree(download_folder)
        os.makedirs(download_folder, exist_ok=True)

        try:
            if "/folders/" in input_path:
                self._download_folder(input_path, download_folder)
            elif "/file/d/" in input_path or "open?id=" in input_path or "id=" in input_path:
                self._download_single_file(input_path, download_folder)
            else:
                raise ValueError("Invalid Google Drive URL. Must be a file or folder link.")
            return download_folder
        except Exception as e:
            raise RuntimeError(f"Google Drive download failed: {str(e)}") from e

    def _download_single_file(self, url, output_folder):
        file_id = self._extract_id(url)
        gdown.download(id=file_id, output=output_folder + "/", quiet=False, fuzzy=True)

    def _download_folder(self, url, output_folder):
        folder_id = self._extract_id(url)
        gdown.download_folder(id=folder_id, output=output_folder, quiet=False, use_cookies=False)

    def _extract_id(self, url: str) -> str:
        patterns = [
            r"/folders/([a-zA-Z0-9_-]+)",
            r"/file/d/([a-zA-Z0-9_-]+)",
            r"open\?id=([a-zA-Z0-9_-]+)",
            r"id=([a-zA-Z0-9_-]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
```

> ⚠️ **`extract()` returns a folder PATH string, NOT text.** `run_drive_pipeline` must NOT call `.strip()` on it or treat it as extracted content.

---

## 📄 FILE: backend/api/routes/upload.py

```python
# POST /api/upload
@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in settings.SUPPORTED_EXTENSIONS:
        raise HTTPException(400, detail=f"Unsupported file type: '{ext}'.")

    # Save with unique timestamp suffix to avoid collisions
    unique_name = f"{base_name}_{int(time.time())}{ext}"
    file_path = os.path.join(os.path.abspath(settings.UPLOAD_DIR), unique_name)
    # ... write file ...

    job = create_job(unique_name, ext)
    start_pipeline(job["id"], file_path, unique_name)
    return {"job_id": job["id"], "filename": unique_name, "message": "File uploaded and processing started"}
```

---

## 📄 FILE: backend/api/routes/download.py

```python
# GET /api/download/{filename:path}
# _PROJECT_ROOT = 3 dirs up from backend/api/routes/download.py = mdfiles/
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_OUTPUT_DIR = os.path.join(_PROJECT_ROOT, "output")

@router.get("/download/{filename:path}")
def download_file(filename: str):
    """Serve a .md file from the flat output/ directory. Path traversal protected."""
    file_path = os.path.realpath(os.path.join(_OUTPUT_DIR, filename.lstrip("/\\")))
    if not file_path.startswith(os.path.realpath(_OUTPUT_DIR)):
        raise HTTPException(400, detail="Invalid file path.")
    if not os.path.exists(file_path):
        raise HTTPException(404, detail=f"File not found: '{filename}'.")
    return FileResponse(path=file_path, media_type="text/markdown",
                        filename=os.path.basename(file_path))
```

---

## 📄 FILE: pipeline/extract/base_extractor.py

```python
class BaseExtractor:
    def extract(self, input_path: str) -> str:
        raise NotImplementedError(
            f"'{type(self).__name__}' must implement the extract() method."
        )
```

---

## 📄 FILE: pipeline/extract/pdf_extractor.py

```python
import pdfplumber

class PDFExtractor:
    def __init__(self, filepath: str):
        self.filepath = filepath

    def extract(self) -> list[str]:
        """Returns list of strings, one per page. No args needed."""
        pages_text = []
        with pdfplumber.open(self.filepath) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                if text and text.strip():
                    pages_text.append(text)
        return pages_text
```

---

## 📄 FILE: pipeline/extract/audio_extractor.py

```python
import os, whisper
from pipeline.extract.base_extractor import BaseExtractor

SUPPORTED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg"}

class AudioExtractor(BaseExtractor):
    MODEL_SIZE = "base"

    def extract(self, input_path: str) -> str:
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"❌ Audio file not found: '{input_path}'")
        _, ext = os.path.splitext(input_path)
        if ext.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ValueError(f"❌ Unsupported audio format: '{ext}'")
        model = whisper.load_model(self.MODEL_SIZE)
        result = model.transcribe(input_path)
        return result.get("text", "").strip()
```

---

## 📄 FILE: pipeline/extract/video_extractor.py

```python
import os, shutil, subprocess, whisper
from moviepy import VideoFileClip   # ← moviepy v2.x import style
from pipeline.extract.base_extractor import BaseExtractor

class VideoExtractor(BaseExtractor):
    def extract(self, input_path: str) -> str:
        # Saves temp audio to backend/data/temp_audio.wav
        # Converts to 16kHz mono WAV via ffmpeg subprocess
        # Transcribes with whisper "base" model
        # Cleans up temp files in finally block
        ...
```

> ⚠️ **ffmpeg path**: uses `shutil.which("ffmpeg")` first; falls back to hardcoded `C:\Users\siddh\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe` — **will fail on other machines if ffmpeg is not on PATH**.

---

## 📄 FILE: pipeline/extract/image_extractor.py

```python
import os, easyocr
from pipeline.extract.base_extractor import BaseExtractor

SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}
OCR_LANGUAGES = ["en"]

class ImageExtractor(BaseExtractor):
    def extract(self, input_path: str) -> str:
        reader = easyocr.Reader(OCR_LANGUAGES, gpu=False)
        result = reader.readtext(input_path, detail=0)
        if not result:
            return "⚠️  No readable text was found in this image."
        return "\n".join(result)
```

---

## 📄 FILE: pipeline/extract/pptx_extractor.py

```python
import os
from pptx import Presentation
from pipeline.extract.base_extractor import BaseExtractor

class PptxExtractor(BaseExtractor):
    def extract(self, input_path: str) -> str:
        prs = Presentation(os.path.abspath(input_path))
        # Iterates slides, extracts text frames
        # First text in each slide → "## Slide N: <text>"
        # Returns slides joined by "\n\n---\n\n"
        ...
```

---

## 📄 FILE: pipeline/extract/web_extractor.py

```python
import requests
from bs4 import BeautifulSoup
from pipeline.extract.base_extractor import BaseExtractor

CONTENT_TAGS = ["p", "h1", "h2", "h3", "h4", "li"]
NOISE_TAGS = ["nav", "footer", "script", "style", "header", "aside",
              "form", "button", "iframe", "noscript"]
REQUEST_TIMEOUT = 10

class WebExtractor(BaseExtractor):
    def extract(self, input_path: str) -> str:
        """Fetches URL, strips noise tags, extracts content tags, returns title + body text."""
        # 1. requests.get(url, timeout=10, headers={User-Agent: Chrome})
        # 2. BeautifulSoup parse
        # 3. decompose() NOISE_TAGS
        # 4. get_text() from CONTENT_TAGS
        # 5. Return "# <title>\n\n<body_text>"
        ...
```

---

## 📄 FILE: pipeline/transform/text_cleaner.py

```python
import re

def clean_text(raw_text: str) -> str:
    if not raw_text:
        return ""
    text = raw_text.strip()
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", text)
    text = re.sub(r"[\u200B\u200C\u200D\uFEFF]", "", text)
    text = text.replace("\u00A0", " ").replace("\u00AD", "")
    text = text.replace("\u201C", '"').replace("\u201D", '"')
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u2014", "--").replace("\u2013", "-")
    text = text.replace("\u2026", "...")
    return text.strip()
```

---

## 📄 FILE: pipeline/transform/markdown_converter.py

```python
import re

class MarkdownConverter:
    def __init__(self, title: str):
        self.title = title

    def convert(self, pages: list[str]) -> str:
        """Takes list of page strings, returns full Markdown document."""
        markdown_parts = [f"# {self.title}", ""]
        for page_index, raw_page_text in enumerate(pages):
            cleaned = self.clean_text(raw_page_text)
            if not cleaned:
                continue
            lines = cleaned.split('\n')
            markdown_lines = [self.convert_line_to_markdown(l) for l in lines if l.strip()]
            markdown_parts.append('\n'.join(markdown_lines))
            if page_index < len(pages) - 1:
                markdown_parts.append("\n---\n")
        return '\n'.join(markdown_parts)

    def clean_text(self, raw_text: str) -> str:
        text = raw_text.replace('\r\n', '\n').replace('\r', '\n')
        lines = [re.sub(r' {2,}', ' ', l.strip()) for l in text.split('\n') if l.strip()]
        return '\n'.join(lines)

    def convert_line_to_markdown(self, line: str) -> str:
        stripped = line.strip()
        if len(stripped) >= 3 and stripped.upper() == stripped and re.search(r'[A-Z]', stripped):
            return f"## {stripped.title()}"
        if stripped.startswith('-') or stripped.startswith('•'):
            return f"- {stripped.lstrip('-•').strip()}"
        return stripped
```

---

## 📦 Dependencies (requirements.txt)

```
# CLI (unpinned — flexible)
pdfplumber
python-dotenv
openai-whisper
moviepy
ffmpeg-python
easyocr
requests
beautifulsoup4
python-pptx
gdown==4.7.3          # ← 4.7.3 (was 4.7.1 in old reference)

# Backend (pinned)
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6
pydantic==2.5.0
pdfplumber==0.10.3
openai-whisper==20231117
moviepy==1.0.3
easyocr==1.7.0
python-pptx==0.6.23
requests==2.31.0
beautifulsoup4==4.12.2
gdown==4.7.1
python-dotenv==1.0.0
```

**System requirement:** `ffmpeg` must be installed and on PATH.

---

## 🌐 Frontend (Next.js 14)

Located at `frontend/`. Optional — the main UI is served by `app.py` from `templates/index.html`.

| Item | Value |
|------|-------|
| Framework | Next.js 14 |
| Language | TypeScript |
| Styling | Tailwind CSS v3 |
| Key deps | `react-dropzone`, `react-markdown` |
| Dev server | `npm run dev` → http://localhost:3000 |
| API target | `NEXT_PUBLIC_API_URL=http://localhost:8000/api` |

---

## 🐳 Docker

```yaml
# docker-compose.yml
services:
  backend:   # FastAPI — port 8000
    volumes:
      - ./output:/app/output
      - ./backend/data/uploads:/app/backend/data/uploads
    environment:
      CORS_ORIGINS: http://localhost:3000
      UPLOAD_DIR: backend/data/uploads
      OUTPUT_DIR: output

  frontend:  # Next.js — port 3000
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:8000/api
    depends_on: [backend]
```

---

## ⚙️ Environment Variables (.env / backend/.env)

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Server bind host |
| `PORT` | `8000` | Server port |
| `RELOAD` | `true` | Uvicorn hot-reload |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated allowed origins |
| `UPLOAD_DIR` | `backend/data/uploads` | Where uploaded files are saved |
| `OUTPUT_DIR` | `output` | Where .md files are saved |
| `MAX_UPLOAD_SIZE` | `524288000` (500 MB) | Max upload size in bytes |

---

## ⚠️ Known Issues / Potential Error Sources

| # | File | Issue |
|---|------|-------|
| 1 | `video_extractor.py` | **Hardcoded ffmpeg fallback path** `C:\Users\siddh\...` — fails on any other machine if ffmpeg not on PATH |
| 2 | `pipeline_service.py` `_MEDIAFLOW_ROOT` | Resolves 3 dirs up from `backend/services/` — must equal project root `mdfiles/` |
| 3 | `drive_extractor.py` `extract()` | Returns a **folder path string**, NOT text — `run_drive_pipeline` must NOT call `.strip()` on it |
| 4 | `drive_processor.py` `process_drive_folder()` | `project_root` = 3x `os.path.dirname` up from `pipeline/utils/` = `mdfiles/` — correct |
| 5 | `job_manager.py` | Jobs now persisted to **`backend/services/jobs.json`** — delete this file to reset all jobs |
| 6 | `job_manager.py` `get_all_jobs()` | Returns a **`list`** (not a `dict`) — frontend/callers must handle list format |
| 7 | `drive.py` route | Now imports `start_web_pipeline` and `is_web_url` — if these are missing the server fails at startup |
| 8 | `moviepy` import | `from moviepy import VideoFileClip` — v2.x style; older v1.x uses `from moviepy.editor import VideoFileClip` |
| 9 | `gdown.download_folder()` | May fail on folders with >50 files due to Google rate limiting |
| 10 | Output folder | All outputs go to **flat `output/`** — no `drive_output_<timestamp>/` subfolders anymore |
| 11 | Dual package structure | `extract/`, `transform/`, `utils/` at root are used by `main.py` (CLI only). `pipeline/extract/` etc. are used by the backend. They are separate copies — changes to one do NOT affect the other. |

---

## 🚀 How to Run

### Option A — Single server (UI + API, recommended)
```bash
pip install -r requirements.txt
python app.py
# UI:   http://localhost:8000
# API:  http://localhost:8000/docs
```

### Option B — CLI only
```bash
python main.py brand.pdf        # Process a specific file
python main.py                  # Auto-detect first supported file in data/
python main.py https://openai.com  # Scrape a web page
```

### Option C — Backend API only (no UI)
```bash
cd mdfiles
python -m backend.main
# API: http://localhost:8000/docs
```

### Option D — Full stack with Next.js frontend
```bash
# Terminal 1
python app.py

# Terminal 2
cd frontend
npm install
npm run dev
# Frontend: http://localhost:3000
# API:      http://localhost:8000
```

### Option E — Docker
```bash
docker-compose up --build
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
```
