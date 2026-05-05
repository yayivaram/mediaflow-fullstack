# main.py
# Entry point for the Media-to-Markdown Ingestion Pipeline.
#
# Execution flow:
#   Step 1: Detect the input file (from CLI arg or auto-detect in /data)
#   Step 2: Route to the correct extractor based on file extension
#   Step 3: Extract raw text content from the file
#   Step 4: Clean and convert the text to Markdown
#   Step 5: Save the Markdown output to /output
#
# Usage:
#   python main.py brand.pdf                        # Process a specific file
#   python main.py https://example.com              # Scrape a web page
#   python main.py https://drive.google.com/...     # Download from Google Drive
#   python main.py                                  # Auto-detect first file in /data

import sys
import os
from urllib.parse import urlparse

# Load environment variables from .env file (if present)
from dotenv import load_dotenv
load_dotenv()

# Import pipeline components
from utils.file_handler import FileHandler
from extract.pdf_extractor import PDFExtractor
from transform.markdown_converter import MarkdownConverter
from transform.text_cleaner import clean_text
from utils.logger import log_info, log_warning, log_error

# Phase 2–5 extractors
from extract.audio_extractor import AudioExtractor
from extract.video_extractor import VideoExtractor
from extract.image_extractor import ImageExtractor
from extract.web_extractor import WebExtractor

# Phase 6 extractor
from extract.pptx_extractor import PptxExtractor

# Phase 7: Google Drive
from pipeline.utils.drive_processor import is_drive_url, process_drive_folder
from pipeline.extract.drive_extractor import DriveExtractor


# ---------------------------------------------------------------------------
# AUTO-DETECT INPUT
# ---------------------------------------------------------------------------
def auto_detect_input(data_folder="data"):
    SUPPORTED_EXTENSIONS = [
        '.pdf',
        '.mp3', '.wav', '.m4a', '.ogg',
        '.mp4', '.mov', '.avi', '.mkv',
        '.png', '.jpg', '.jpeg', '.tiff', '.bmp',
        '.ppt', '.pptx'
    ]

    if not os.path.exists(data_folder):
        os.makedirs(data_folder)
        print(f"📁 Created missing folder: {data_folder}/")
        print("❌ No input file found. Please drop a file into the data/ folder.")
        exit(1)

    for filename in os.listdir(data_folder):
        ext = os.path.splitext(filename)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            detected_path = os.path.join(data_folder, filename)
            print(f"🔍 Auto-detected file: {detected_path}")
            return detected_path

    print("❌ No supported file found in data/ folder.")
    print("💡 Supported types: PDF, MP3, WAV, MP4, MOV, PNG, JPG, PPTX")
    exit(1)


# ---------------------------------------------------------------------------
# EXTRACTOR ROUTING
# ---------------------------------------------------------------------------
def get_extractor(input_path: str):
    _, ext = os.path.splitext(input_path)
    ext = ext.lower()

    if ext == ".pdf":
        return PDFExtractor(input_path)
    elif ext in (".mp3", ".wav", ".m4a", ".ogg"):
        return AudioExtractor()
    elif ext in (".mp4", ".mov", ".avi", ".mkv"):
        return VideoExtractor()
    elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".bmp"):
        return ImageExtractor()
    elif ext in ('.ppt', '.pptx'):
        return PptxExtractor()
    elif input_path.startswith("http://") or input_path.startswith("https://"):
        return WebExtractor()
    else:
        log_error(
            f"Unsupported file type: '{ext or input_path}'. "
            "Supported: .pdf | .mp3 .wav .m4a .ogg | "
            ".mp4 .mov .avi .mkv | .png .jpg .jpeg .tiff .bmp | "
            ".ppt .pptx | https://..."
        )
        sys.exit(1)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    print("🚀 Starting Media-to-Markdown Ingestion Pipeline...")
    print()

    file_handler = FileHandler()
    cli_arg = sys.argv[1] if len(sys.argv) > 1 else None

    # -----------------------------------------------------------------------
    # STEP 1: Detect input type and route accordingly
    # -----------------------------------------------------------------------

    is_url = cli_arg and (
        cli_arg.startswith("http://") or cli_arg.startswith("https://")
    )

    # ------------------------------------------------------------------
    # ROUTE A: Google Drive URL — download then process
    # ------------------------------------------------------------------
    if is_url and is_drive_url(cli_arg):
        print(f"☁️  Input detected: Google Drive URL")
        print(f"   {cli_arg}")

        try:
            print("\n📥 Downloading from Google Drive...")
            download_folder = DriveExtractor().extract(cli_arg)

            print("\n📂 Processing downloaded files...")
            results = process_drive_folder(download_folder, cli_arg)

            print(f"✅ Converted: {results['converted']} files")
            print(f"⏭️  Skipped   : {results['skipped']} file(s)")
            print(f"📁 Output folder: output/")

        except Exception as e:
            print(f"❌ Drive processing failed: {e}")
            sys.exit(1)

        sys.exit(0)

    # ------------------------------------------------------------------
    # ROUTE B: Generic web URL — scrape and convert
    # ------------------------------------------------------------------
    elif is_url:
        input_filepath = cli_arg
        print(f"🌐 Input detected: {input_filepath} (type: web)")

    # ------------------------------------------------------------------
    # ROUTE C: Local file — resolve path
    # ------------------------------------------------------------------
    elif cli_arg:
        if os.path.isfile(cli_arg):
            input_filepath = cli_arg
        else:
            candidate = os.path.join(FileHandler.DATA_DIR, cli_arg)
            if os.path.isfile(candidate):
                input_filepath = candidate
            else:
                print(f"❌ File not found: '{cli_arg}'")
                sys.exit(1)

    # ------------------------------------------------------------------
    # ROUTE D: No argument — auto-detect file in /data
    # ------------------------------------------------------------------
    else:
        input_filepath = auto_detect_input(FileHandler.DATA_DIR)

    # -----------------------------------------------------------------------
    # STEP 2: Route to the correct extractor
    # -----------------------------------------------------------------------
    extractor = get_extractor(input_filepath)

    # -----------------------------------------------------------------------
    # STEP 3: Extract raw text
    # -----------------------------------------------------------------------
    _, _ext = os.path.splitext(input_filepath)
    _ext = _ext.lower()

    if _ext == ".pdf":
        _media_label = "PDF"
    elif _ext in (".mp3", ".wav", ".m4a", ".ogg"):
        _media_label = "audio"
    elif _ext in (".mp4", ".mov", ".avi", ".mkv"):
        _media_label = "video"
    elif _ext in (".png", ".jpg", ".jpeg", ".tiff", ".bmp"):
        _media_label = "image"
    elif _ext in (".ppt", ".pptx"):
        _media_label = "PowerPoint"
    elif input_filepath.startswith("http"):
        _media_label = "web"
    else:
        _media_label = "file"

    print(f"📄 Extracting content from: {os.path.basename(input_filepath)} (type: {_media_label})")

    try:
        if _ext == ".pdf":
            extraction_result = extractor.extract()          # returns list[str]
        else:
            extraction_result = extractor.extract(input_filepath)  # returns str
    except FileNotFoundError as e:
        log_error(f"Could not open '{input_filepath}'. File not found.", e)
        sys.exit(1)
    except Exception as e:
        log_error(f"Extraction failed: {e}", e)
        sys.exit(1)

    if not extraction_result or (
        isinstance(extraction_result, str) and not extraction_result.strip()
    ):
        log_warning("No extractable text found. The source may be empty or unreadable.")
        sys.exit(0)

    # -----------------------------------------------------------------------
    # STEP 4: Clean and convert to Markdown
    # -----------------------------------------------------------------------
    print("🧹 Cleaning text...")

    if isinstance(extraction_result, list):
        pages_for_converter = [clean_text(page) for page in extraction_result]
    else:
        pages_for_converter = [clean_text(extraction_result)]

    # Derive document title
    if input_filepath.startswith("http://") or input_filepath.startswith("https://"):
        _hostname = urlparse(input_filepath).hostname or "webpage"
        doc_title = _hostname.replace("www.", "").split(".")[0]
    else:
        doc_title = FileHandler.get_base_name(input_filepath)

    print("✍️  Converting to Markdown...")

    try:
        converter = MarkdownConverter(title=doc_title)
        markdown_content = converter.convert(pages_for_converter)
    except Exception as e:
        log_error(f"Markdown conversion failed: {e}", e)
        sys.exit(1)

    # -----------------------------------------------------------------------
    # STEP 5: Save output
    # -----------------------------------------------------------------------
    output_filepath = file_handler.get_output_filepath(input_filepath)
    print(f"💾 Saving output to: {output_filepath}")

    try:
        file_handler.save_markdown(markdown_content, output_filepath)
    except IOError as e:
        print(e)
        sys.exit(1)

    print(f"\n🎉 Done! Markdown saved at: {output_filepath}")


if __name__ == "__main__":
    main()