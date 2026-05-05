# backend/core/cors.py
# CORS middleware configuration for the FastAPI app.
# Allows the Next.js frontend (localhost:3000) to call the API.

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.core.config import settings


def setup_cors(app: FastAPI) -> None:
    """
    Attach CORSMiddleware to the FastAPI application.

    Allows:
      - Origins defined in settings.CORS_ORIGINS (default: localhost:3000)
      - All HTTP methods (GET, POST, PUT, DELETE, OPTIONS)
      - All headers (including Authorization, Content-Type)
      - Credentials (cookies / auth headers)

    Args:
        app (FastAPI): The FastAPI application instance.
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
