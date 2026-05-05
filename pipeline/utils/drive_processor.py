# pipeline/utils/drive_processor.py
# Processes all downloaded files from Google Drive

import os
import shutil
import time
from urllib.parse import urlparse

# Supported extensions mapped to extractors
EXTRACTOR_MAP = {
    '.pdf': 'pdf',
    '.mp3': 'audio', '.wav': 'audio', '.m4a': 'audio', '.ogg': 'audio',
    '.mp4': 'video', '.mov': 'video', '.avi': 'video', '.mkv': 'video',
    '.png': 'image', '.jpg': 'image', '.jpeg': 'image',
    '.tiff': 'image', '.bmp': 'image',
    '.ppt': 'pptx', '.pptx': 'pptx',
}


def get_all_files(folder_path: str) -> list:
    """Recursively get all files from folder and subfolders."""
    all_files = []
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if not file.startswith('.') and not file.startswith('~'):
                all_files.append(os.path.join(root, file))
    return all_files


def process_drive_folder(download_folder: str, drive_url: str) -> dict:
    """
    Process all downloaded files from Google Drive.
    Routes each file to correct extractor and converts to markdown.

    Returns:
        dict with conversion results
    """
    print(f"\n🔄 Processing downloaded files...")

    # Always save to project root /output folder
    project_root = os.path.dirname(
        os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
    )
    output_folder = os.path.join(project_root, 'output')
    os.makedirs(output_folder, exist_ok=True)

    print(f"📂 Output folder: output/")

    # Get all files
    all_files = get_all_files(download_folder)

    if not all_files:
        print("⚠️  No files found in download.")
        return {
            'total': 0,
            'converted': 0,
            'skipped': 0,
            'output_folder': 'output'
        }

    print(f"📊 Found {len(all_files)} file(s)\n")

    converted = 0
    skipped = 0

    for file_path in all_files:
        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()

        if ext not in EXTRACTOR_MAP:
            print(f"   ⏭️  Skipped: {filename} (unsupported type)")
            skipped += 1
            continue

        print(f"   📄 Processing: {filename}")

        try:
            raw_text = extract_file(file_path, ext)

            from transform.text_cleaner import clean_text
            cleaned = clean_text(raw_text)

            from transform.markdown_converter import MarkdownConverter
            title = os.path.splitext(filename)[0]
            converter = MarkdownConverter(title=title)
            markdown = converter.convert([cleaned])

            output_filename = f"{title}.md"
            output_path = os.path.join(output_folder, output_filename)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(markdown)

            print(f"      ✅ Saved: {output_filename}")
            converted += 1

        except Exception as e:
            print(f"      ❌ Failed: {str(e)}")
            skipped += 1

    # Cleanup downloaded files
    print(f"\n🗑️  Cleaning up temp files...")
    shutil.rmtree(download_folder, ignore_errors=True)

    print(f"\n✅ Done!")
    print(f"   Converted: {converted}")
    print(f"   Skipped:   {skipped}")
    print(f"   Output:    output/")

    return {
        'total': len(all_files),
        'converted': converted,
        'skipped': skipped,
        'output_folder': 'output'
    }


def extract_file(file_path: str, ext: str) -> str:
    """Route file to correct extractor based on extension."""
    extractor_type = EXTRACTOR_MAP.get(ext)

    if extractor_type == 'pdf':
        from extract.pdf_extractor import PDFExtractor
        extractor = PDFExtractor(file_path)
        pages = extractor.extract()
        return "\n\n".join(pages)

    elif extractor_type == 'audio':
        from extract.audio_extractor import AudioExtractor
        return AudioExtractor().extract(file_path)

    elif extractor_type == 'video':
        from extract.video_extractor import VideoExtractor
        return VideoExtractor().extract(file_path)

    elif extractor_type == 'image':
        from extract.image_extractor import ImageExtractor
        return ImageExtractor().extract(file_path)

    elif extractor_type == 'pptx':
        from extract.pptx_extractor import PptxExtractor
        return PptxExtractor().extract(file_path)

    else:
        raise Exception(f"Unsupported file type: {ext}")


def is_drive_url(url: str) -> bool:
    """Check if the URL is a Google Drive URL."""
    parsed = urlparse(url)
    return parsed.netloc in ("drive.google.com", "docs.google.com")


def is_web_url(url: str) -> bool:
    """Check if the input is any HTTP/HTTPS URL."""
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https")