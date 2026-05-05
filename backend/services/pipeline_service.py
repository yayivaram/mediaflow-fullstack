# backend/services/pipeline_service.py
import threading
import os
import sys

_MEDIAFLOW_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _MEDIAFLOW_ROOT not in sys.path:
    sys.path.insert(0, _MEDIAFLOW_ROOT)

from backend.services.job_manager import update_job


# ── File upload pipeline ───────────────────────────────────────────────────────

def get_extractor(ext: str, file_path: str):
    if ext == ".pdf":
        from pipeline.extract.pdf_extractor import PDFExtractor
        return PDFExtractor(file_path)
    elif ext in (".mp3", ".wav", ".m4a", ".ogg"):
        from pipeline.extract.audio_extractor import AudioExtractor
        return AudioExtractor()
    elif ext in (".mp4", ".mov", ".avi", ".mkv"):
        from pipeline.extract.video_extractor import VideoExtractor
        return VideoExtractor()
    elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".bmp"):
        from pipeline.extract.image_extractor import ImageExtractor
        return ImageExtractor()
    elif ext in (".ppt", ".pptx"):
        from pipeline.extract.pptx_extractor import PptxExtractor
        return PptxExtractor()
    else:
        raise Exception(f"Unsupported file type: '{ext}'")


def run_pipeline(job_id: str, file_path: str, filename: str) -> None:
    try:
        ext = os.path.splitext(filename)[1].lower()
        update_job(job_id, status="processing", progress=20, message="Extracting content...")
        extractor = get_extractor(ext, file_path)

        if ext == ".pdf":
            raw = extractor.extract()
            raw_text = "\n\n".join(raw)
        else:
            raw_text = extractor.extract(file_path)

        if not raw_text or not raw_text.strip():
            update_job(job_id, status="error", progress=0,
                       message="No extractable content found.", error="Empty extraction result")
            return

        update_job(job_id, progress=50, message="Cleaning text...")
        from pipeline.transform.text_cleaner import clean_text
        cleaned = clean_text(raw_text)

        update_job(job_id, progress=75, message="Converting to Markdown...")
        from pipeline.transform.markdown_converter import MarkdownConverter
        title = os.path.splitext(filename)[0]
        markdown = MarkdownConverter(title=title).convert([cleaned])

        update_job(job_id, progress=90, message="Saving output...")
        # ── All outputs go to the single flat output/ folder ─────────────────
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
    """
    Two-step Drive pipeline:
      1. DriveExtractor.extract(url)  →  returns path to data/drive_downloads/
      2. process_drive_folder(path)   →  converts all files, saves to output/ (flat)
    """
    try:
        update_job(job_id, status="processing", progress=10,
                   message="Connecting to Google Drive...")

        from pipeline.extract.drive_extractor import DriveExtractor
        extractor = DriveExtractor()

        update_job(job_id, progress=30, message="Downloading files from Drive...")
        download_folder = extractor.extract(drive_url)   # ← returns FOLDER PATH, not text

        update_job(job_id, progress=60, message="Converting files to Markdown...")
        from pipeline.utils.drive_processor import process_drive_folder
        results = process_drive_folder(download_folder, drive_url)

        if results["converted"] == 0:
            update_job(job_id, status="error", progress=0,
                       message=(f"No files converted. {results['skipped']} skipped "
                                "(unsupported types or empty content)."),
                       error="Zero files converted")
            return

        summary = f"✅ {results['converted']} file(s) converted"
        if results["skipped"] > 0:
            summary += f", {results['skipped']} skipped"

        # ── All outputs now live in flat output/ ─────────────────────────────
        output_dir = os.path.join(_MEDIAFLOW_ROOT, "output")
        md_files = results.get("md_files", [])
        preview_text = ""
        first_output_file = None

        if md_files:
            first_output_file = md_files[0]   # just filename, no subfolder
            first_path = os.path.join(output_dir, md_files[0])
            if os.path.exists(first_path):
                with open(first_path, "r", encoding="utf-8") as f:
                    content = f.read()
                preview_text = f"### 📄 {md_files[0]}\n{content[:1500]}"
                if len(md_files) > 1:
                    preview_text += "\n\n---\n### Other files:\n"
                    for md in md_files[1:]:
                        preview_text += f"- {md}\n"

        update_job(job_id, status="done", progress=100, message=summary,
                   output_file=first_output_file, preview=preview_text,
                   word_count=results["converted"], char_count=results["total"],
                   drive_folder="output")

    except Exception as e:
        update_job(job_id, status="error", progress=0,
                   message=f"Drive pipeline failed: {str(e)}", error=str(e))


# ── Web URL pipeline ───────────────────────────────────────────────────────────

def run_web_pipeline(job_id: str, url: str) -> None:
    """
    Extracts text from a web URL and converts to Markdown.
    Output saved to the same flat output/ folder as everything else.
    """
    try:
        update_job(job_id, status="processing", progress=20,
                   message="Fetching web page...")

        from pipeline.utils.drive_processor import process_web_url
        results = process_web_url(url)

        output_dir = os.path.join(_MEDIAFLOW_ROOT, "output")
        md_files = results.get("md_files", [])
        preview_text = ""
        first_output_file = None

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