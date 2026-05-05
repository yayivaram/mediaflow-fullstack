# ⚡ MediaFlow — Media to Markdown Pipeline

A local pipeline that converts **any media type** — PDF, audio, video, image, PowerPoint, web pages, and Google Drive files — into clean, structured **Markdown files**.

Run it via the **web UI** (Flask) or directly from the **command line**.  
All processing runs entirely on your machine. No cloud services, no API keys required (except Google Drive downloads via `gdown`).

---

## ✨ Supported File Types

| Phase | Input Type | Extensions | Technology |
|-------|-----------|------------|------------|
| **Phase 1** | PDF Document | `.pdf` | pdfplumber |
| **Phase 2** | Audio File | `.mp3` `.wav` `.m4a` `.ogg` | OpenAI Whisper (local) |
| **Phase 3** | Video File | `.mp4` `.mov` `.avi` `.mkv` | moviepy + Whisper |
| **Phase 4** | Image / Screenshot | `.png` `.jpg` `.jpeg` `.tiff` `.bmp` | EasyOCR (local) |
| **Phase 5** | Web Page | `https://...` any URL | requests + BeautifulSoup |
| **Phase 6** | PowerPoint | `.ppt` `.pptx` | python-pptx |
| **Phase 7** | Google Drive | `drive.google.com` links | gdown |

---

## 📁 Project Structure

```
mdfiles/
├── app.py                         ← Flask web server (run this for UI)
├── main.py                        ← CLI entry point
├── requirements.txt               ← All Python dependencies
├── .env                           ← Environment variables
├── README.md                      ← This file
│
├── extract/
│   ├── base_extractor.py          ← Abstract base class
│   ├── pdf_extractor.py           ← Phase 1: PDF → text
│   ├── audio_extractor.py         ← Phase 2: Audio → text (Whisper)
│   ├── video_extractor.py         ← Phase 3: Video → audio → text
│   ├── image_extractor.py         ← Phase 4: Image → text (EasyOCR)
│   ├── web_extractor.py           ← Phase 5: URL → text
│   ├── pptx_extractor.py          ← Phase 6: PowerPoint → text
│   └── drive_extractor.py         ← Phase 7: Google Drive → download
│
├── transform/
│   ├── text_cleaner.py            ← Normalises raw text
│   └── markdown_converter.py      ← Converts text to Markdown
│
├── utils/
│   ├── file_handler.py            ← File I/O, directory management
│   └── logger.py                  ← Terminal + pipeline.log logger
│
├── pipeline/
│   └── utils/
│       └── drive_processor.py     ← Routes Drive files to extractors
│
├── templates/
│   └── index.html                 ← Web UI (Flask template)
│
├── static/
│   ├── css/style.css              ← UI styles
│   └── js/main.js                 ← UI logic (polling, jobs, preview)
│
├── data/                          ← Drop input files here (CLI mode)
└── output/                        ← All Markdown outputs saved here
```

---

## 🚀 Installation

### 1. Clone / download the project

```bash
git clone <your-repo-url>
cd mdfiles
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install all dependencies

```bash
pip install -r requirements.txt
```

> **Note:** On first run, Whisper (~140 MB) and EasyOCR (~100 MB) will automatically download their model weights and cache them locally.

### 4. Install FFmpeg (required for audio/video)

- **Windows:** Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH
- **macOS:** `brew install ffmpeg`
- **Linux:** `sudo apt install ffmpeg`

---

## ▶️ Running the Web UI

```bash
python app.py
```

```
+----------------------+----------------------------+
|  MediaFlow - Media to Markdown Pipeline            |
+----------------------+----------------------------+
| Open Browser         | http://localhost:5000      |
+----------------------+----------------------------+
| Backend              | http://127.0.0.1:5000      |
+----------------------+----------------------------+
| MediaFlow            | http://localhost:5000      |
+----------------------+----------------------------+
```

Open `http://localhost:5000` in your browser.

### Web UI Features
- **File Upload** — drag & drop or browse any supported file
- **Links Panel** — paste any Google Drive or web URL
- **Live Processing Queue** — real-time progress animation per job
- **Preview** — view converted Markdown inline
- **Download** — download the `.md` file directly
- **Clear History** — removes completed jobs from UI and backend

---

## ▶️ Running via CLI

```bash
python main.py brand.pdf                              # PDF
python main.py podcast.mp3                            # Audio
python main.py lecture.mp4                            # Video
python main.py screenshot.png                         # Image
python main.py presentation.pptx                      # PowerPoint
python main.py https://example.com                    # Web URL
python main.py https://drive.google.com/file/d/...    # Google Drive
python main.py                                        # Auto-detect file in data/
```

All outputs are saved to the `output/` folder.

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web UI |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/jobs` | List all jobs |
| `POST` | `/api/upload` | Upload a file for conversion |
| `GET` | `/api/status/<job_id>` | Poll job status |
| `DELETE` | `/api/jobs/<job_id>` | Delete a job |
| `GET` | `/api/download/<filename>` | Download output file |
| `GET` | `/api/preview/<job_id>` | Get markdown preview |
| `POST` | `/api/drive` | Submit Drive or web URL |

---

## 📋 Job Status Flow

```
queued → processing → done
                    → error
```

The frontend polls `/api/status/<job_id>` every 2 seconds until the job reaches `done` or `error`.

---

## 📦 Dependencies

```
flask              — Web server and API
werkzeug           — File upload handling
pdfplumber         — PDF text extraction
python-dotenv      — .env file loading
openai-whisper     — Local audio/video transcription
moviepy            — Video audio extraction
easyocr            — Local image OCR
requests           — HTTP fetching
beautifulsoup4     — HTML parsing
python-pptx        — PowerPoint extraction
gdown              — Google Drive downloads
```

---

## 🔧 Configuration

| Setting | File | Default |
|---------|------|---------|
| Whisper model size | `audio_extractor.py` → `MODEL_SIZE` | `"base"` |
| OCR languages | `image_extractor.py` → `OCR_LANGUAGES` | `["en"]` |
| Web request timeout | `web_extractor.py` → `REQUEST_TIMEOUT` | `10s` |
| Max upload size | `app.py` → `MAX_CONTENT_LENGTH` | `500 MB` |
| Input folder (CLI) | `utils/file_handler.py` → `DATA_DIR` | `data/` |
| Output folder | `utils/file_handler.py` → `OUTPUT_DIR` | `output/` |

### Whisper model sizes

| Model | Speed | Accuracy | RAM |
|-------|-------|----------|-----|
| `tiny` | Fastest | Lower | ~1 GB |
| `base` | Fast | Good ✅ | ~1 GB |
| `small` | Medium | Better | ~2 GB |
| `medium` | Slow | High | ~5 GB |
| `large` | Slowest | Best | ~10 GB |

---

## ➕ How to Add a New Media Type

1. **Create a new extractor** in `extract/`:

```python
# extract/spreadsheet_extractor.py
from extract.base_extractor import BaseExtractor

class SpreadsheetExtractor(BaseExtractor):
    def extract(self, input_path: str) -> str:
        return "extracted text"
```

2. **Add routing** in `main.py` inside `get_extractor()`:

```python
elif ext in (".xlsx", ".csv"):
    return SpreadsheetExtractor()
```

3. **Add routing** in `app.py` inside `extract_text()`:

```python
elif ext in ['.xlsx', '.csv']:
    from extract.spreadsheet_extractor import SpreadsheetExtractor
    return SpreadsheetExtractor().extract(file_path)
```

4. **Add the extension** to `SUPPORTED_EXTENSIONS` and `FILE_TYPE_MAP` in `app.py`.

5. **Add the library** to `requirements.txt`.

---

## 🛠️ Troubleshooting

| Error | Likely Cause | Fix |
|-------|-------------|-----|
| `No text in PPT` | Image-only slides | No text to extract |
| `gdown fuzzy error` | Old gdown version | `pip install --upgrade gdown` |
| `No readable text from page` | JS-rendered or login-gated site | Use a public URL |
| `Drive download failed` | Private file | Make the file public in Drive |
| `FFmpeg not found` | FFmpeg not in PATH | Install FFmpeg and add to PATH |
| `404 on /api/...` | Old cached JS | Hard refresh browser (Ctrl+Shift+R) |

---

## 📄 License

MIT — free to use, modify, and distribute.