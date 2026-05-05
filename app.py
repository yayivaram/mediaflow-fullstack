import os
import sys
import threading
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import time
from urllib.parse import urlparse

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

app = Flask(
    __name__,
    template_folder=os.path.join(PROJECT_ROOT, 'templates'),
    static_folder=os.path.join(PROJECT_ROOT, 'static')
)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024

DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')

# In-memory job store
jobs = {}

SUPPORTED_EXTENSIONS = [
    '.pdf',
    '.mp3', '.wav', '.m4a', '.ogg',
    '.mp4', '.mov', '.avi', '.mkv',
    '.png', '.jpg', '.jpeg', '.tiff', '.bmp',
    '.ppt', '.pptx',
]

FILE_TYPE_MAP = {
    '.pdf':  ('PDF Document', '📄'),
    '.mp3':  ('Audio File',   '🎵'),
    '.wav':  ('Audio File',   '🎵'),
    '.m4a':  ('Audio File',   '🎵'),
    '.ogg':  ('Audio File',   '🎵'),
    '.mp4':  ('Video File',   '🎬'),
    '.mov':  ('Video File',   '🎬'),
    '.avi':  ('Video File',   '🎬'),
    '.mkv':  ('Video File',   '🎬'),
    '.png':  ('Image File',   '🖼️'),
    '.jpg':  ('Image File',   '🖼️'),
    '.jpeg': ('Image File',   '🖼️'),
    '.tiff': ('Image File',   '🖼️'),
    '.bmp':  ('Image File',   '🖼️'),
    '.ppt':  ('PowerPoint',   '📊'),
    '.pptx': ('PowerPoint',   '📊'),
}


def extract_text(ext, file_path):
    if ext == '.pdf':
        from extract.pdf_extractor import PDFExtractor
        extractor = PDFExtractor(file_path)
        pages = extractor.extract()
        return "\n\n".join(pages)
    elif ext in ['.mp3', '.wav', '.m4a', '.ogg']:
        from extract.audio_extractor import AudioExtractor
        return AudioExtractor().extract(file_path)
    elif ext in ['.mp4', '.mov', '.avi', '.mkv']:
        from extract.video_extractor import VideoExtractor
        return VideoExtractor().extract(file_path)
    elif ext in ['.png', '.jpg', '.jpeg', '.tiff', '.bmp']:
        from extract.image_extractor import ImageExtractor
        return ImageExtractor().extract(file_path)
    elif ext in ['.ppt', '.pptx']:
        from extract.pptx_extractor import PptxExtractor
        return PptxExtractor().extract(file_path)
    else:
        raise Exception(f"Unsupported file type: {ext}")


def run_pipeline(job_id, file_path, filename):
    try:
        ext = os.path.splitext(filename)[1].lower()

        jobs[job_id].update({'progress': 10, 'message': 'Loading extractor...'})
        jobs[job_id].update({'progress': 30, 'message': 'Extracting content...'})
        raw_text = extract_text(ext, file_path)

        jobs[job_id].update({'progress': 60, 'message': 'Cleaning text...'})
        from transform.text_cleaner import clean_text
        if isinstance(raw_text, list):
            cleaned = [clean_text(page) for page in raw_text]
        else:
            cleaned = clean_text(raw_text)

        jobs[job_id].update({'progress': 80, 'message': 'Converting to Markdown...'})
        from transform.markdown_converter import MarkdownConverter
        title = os.path.splitext(filename)[0]
        converter = MarkdownConverter(title=title)

        if isinstance(raw_text, list):
            markdown = converter.convert(raw_text)
        else:
            markdown = converter.convert([cleaned])

        jobs[job_id].update({'progress': 90, 'message': 'Saving output...'})
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        output_filename = f"{title}.md"
        output_path = os.path.join(OUTPUT_DIR, output_filename)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown)

        jobs[job_id].update({
            'status': 'done',
            'progress': 100,
            'message': 'Conversion complete!',
            'output_file': output_filename,
            'preview': markdown[:3000],
            'word_count': len(markdown.split()),
            'char_count': len(markdown),
        })

    except Exception as e:
        jobs[job_id].update({
            'status': 'error',
            'progress': 0,
            'message': f'Error: {str(e)}',
        })


def run_drive(job_id, url):
    try:
        is_drive = 'drive.google.com' in url or 'docs.google.com' in url

        if is_drive:
            jobs[job_id].update({'progress': 10, 'message': 'Connecting to Google Drive...'})
            from extract.drive_extractor import DriveExtractor
            download_folder = DriveExtractor().extract(url)

            jobs[job_id].update({'progress': 60, 'message': 'Converting files to Markdown...'})
            from pipeline.utils.drive_processor import process_drive_folder
            results = process_drive_folder(download_folder, url)

            # Get only the files converted in this job by checking modification time
            import time
            job_start = time.time()
            md_files = [
                f for f in os.listdir(OUTPUT_DIR)
                if f.endswith('.md') and
                os.path.getmtime(os.path.join(OUTPUT_DIR, f)) >= job_start - 30
            ]

            preview_text = ""
            if md_files:
                with open(os.path.join(OUTPUT_DIR, md_files[0]), 'r', encoding='utf-8') as f:
                    preview_text = f.read()[:3000]

            jobs[job_id].update({
                'status': 'done',
                'progress': 100,
                'message': f"✅ {results['converted']} file(s) converted",
                'output_file': md_files[0] if md_files else None,
                'preview': preview_text,
                'word_count': results['converted'],
                'char_count': results['total'],
            })

        else:
            # Web URL
            jobs[job_id].update({'progress': 20, 'message': 'Scraping web page...'})
            from extract.web_extractor import WebExtractor
            raw_text = WebExtractor().extract(url)

            if not raw_text or not raw_text.strip():
                raise Exception('No readable text could be extracted from this page.')

            jobs[job_id].update({'progress': 60, 'message': 'Cleaning text...'})
            from transform.text_cleaner import clean_text
            cleaned = clean_text(raw_text)

            jobs[job_id].update({'progress': 80, 'message': 'Converting to Markdown...'})
            from urllib.parse import urlparse
            from transform.markdown_converter import MarkdownConverter
            hostname = urlparse(url).hostname or 'webpage'
            title = hostname.replace('www.', '').split('.')[0]
            markdown = MarkdownConverter(title=title).convert([cleaned])

            os.makedirs(OUTPUT_DIR, exist_ok=True)
            output_filename = f"{title}.md"
            output_path = os.path.join(OUTPUT_DIR, output_filename)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(markdown)

            jobs[job_id].update({
                'status': 'done',
                'progress': 100,
                'message': 'Web page converted successfully!',
                'output_file': output_filename,
                'preview': markdown[:3000],
                'word_count': len(markdown.split()),
                'char_count': len(markdown),
            })

    except Exception as e:
        jobs[job_id].update({
            'status': 'error',
            'progress': 0,
            'message': f'Error: {str(e)}',
        })


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/health')
def health():
    return jsonify({'status': 'ok'})


@app.route('/api/jobs')
def get_jobs():
    return jsonify(list(jobs.values()))


@app.route('/api/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'No file selected'}), 400

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return jsonify({'error': f'Unsupported file type: {ext}'}), 400

    original_name = os.path.splitext(secure_filename(file.filename))[0]
    ext = os.path.splitext(secure_filename(file.filename))[1].lower()

    unique_filename = f"{original_name}_{int(time.time())}{ext}"

    os.makedirs(DATA_DIR, exist_ok=True)
    file_path = os.path.join(DATA_DIR, unique_filename)
    file.save(file_path)

    filename = unique_filename

    filetype, fileicon = FILE_TYPE_MAP.get(ext, ('Unknown', '📁'))
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        'status': 'processing',
        'progress': 0,
        'message': 'Starting...',
        'filename': filename,
        'filetype': filetype,
        'fileicon': fileicon,
        'output_file': None,
        'preview': None,
        'word_count': 0,
        'char_count': 0,
        'created_at': datetime.now().strftime('%H:%M:%S'),
    }

    thread = threading.Thread(target=run_pipeline, args=(job_id, file_path, filename))
    thread.daemon = True
    thread.start()

    return jsonify({'job_id': job_id})


@app.route('/api/status/<job_id>')
def status(job_id):
    if job_id not in jobs:
        return jsonify({'error': 'Job not found'}), 404
    return jsonify(jobs[job_id])


@app.route('/api/download/<path:filename>')
def download(filename):
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    return send_file(file_path, as_attachment=True)


@app.route('/api/preview/<job_id>')
def preview(job_id):
    if job_id not in jobs:
        return jsonify({'error': 'Job not found'}), 404
    return jsonify({'preview': jobs[job_id].get('preview', '')})


@app.route('/api/drive', methods=['POST'])
def drive():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data received'}), 400

    url = data.get('url', '').strip()
    url_type = data.get('url_type', '')  # 'drive' or 'web'

    if not url:
        return jsonify({'error': 'No URL provided'}), 400

    is_drive = 'drive.google.com' in url or 'docs.google.com' in url

    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        'status': 'processing',
        'progress': 0,
        'message': 'Starting...',
        'filename': 'Google Drive' if is_drive else urlparse(url).hostname or 'Web Page',
        'filetype': 'Google Drive' if is_drive else 'Web Page',
        'fileicon': '☁️' if is_drive else '🌐',
        'output_file': None,
        'preview': None,
        'word_count': 0,
        'char_count': 0,
        'created_at': datetime.now().strftime('%H:%M:%S'),
    }

    thread = threading.Thread(target=run_drive, args=(job_id, url))
    thread.daemon = True
    thread.start()

    return jsonify({'job_id': job_id})


if __name__ == '__main__':
    c1, c2 = 22, 28
    h = lambda a, b, c, d: a + b*c1 + c + b*c2 + d
    row = lambda a, b: f"| {a:<{c1-1}}| {b:<{c2-1}}|"

    print()
    print(h("+", "-", "+", "+").replace("+--", "+--").replace("--+", "--+"))
    print(f"|{'  MediaFlow - Media to Markdown Pipeline  ':^{c1+c2+1}}|")
    print(h("+", "-", "+", "+"))
    print(row("Label", "URL"))
    print(h("+", "-", "+", "+"))
    print(row("Open Browser", "http://localhost:5000"))
    print(h("+", "-", "+", "+"))
    print(row("Backend", "http://127.0.0.1:5000"))
    print(h("+", "-", "+", "+"))
    print(row("MediaFlow", "http://localhost:5000"))
    print(h("+", "-", "+", "+"))
    print()
    app.run(debug=True, port=5000)