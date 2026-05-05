# backend/core/config.py
# Application configuration — reads from environment variables / .env file.

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Central configuration for the MediaFlow backend."""

    # App metadata
    APP_NAME: str = "MediaFlow API"
    APP_VERSION: str = "2.0.0"
    APP_DESCRIPTION: str = "Media to Markdown Conversion Pipeline"

    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    RELOAD: bool = os.getenv("RELOAD", "true").lower() == "true"

    # CORS — comma-separated list of allowed origins
    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")

    # File storage
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "backend/data/uploads")
    OUTPUT_DIR: str = os.getenv("OUTPUT_DIR", "output")

    # Max upload size in bytes (default: 500 MB)
    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", str(500 * 1024 * 1024)))

    # Supported file extensions
    SUPPORTED_EXTENSIONS: set[str] = {
        ".pdf",
        ".mp3", ".wav", ".m4a", ".ogg",
        ".mp4", ".mov", ".avi", ".mkv",
        ".png", ".jpg", ".jpeg", ".tiff", ".bmp",
        ".ppt", ".pptx",
    }


# Singleton instance used throughout the app
settings = Settings()
