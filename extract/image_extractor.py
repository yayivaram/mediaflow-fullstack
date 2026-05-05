# extract/image_extractor.py
# Phase 4 — Image OCR (Optical Character Recognition)
#
# Extracts text from image files (.png, .jpg, .jpeg, .tiff, .bmp) using
# EasyOCR — a deep-learning-based OCR engine that runs fully locally.
# No API key or internet connection is required.
#
# Supported formats: .png  .jpg  .jpeg  .tiff  .bmp
#
# Library: easyocr
#   Install: pip install easyocr
#   EasyOCR supports 80+ languages. We default to English ('en').
#   On first run it downloads the language model (~100 MB) and caches it.

import os
import easyocr

from extract.base_extractor import BaseExtractor


# Supported image file extensions
SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}

# Languages for OCR — extend this list to add multilingual support
# e.g., ['en', 'fr', 'de'] for English + French + German
OCR_LANGUAGES = ["en"]


class ImageExtractor(BaseExtractor):
    """
    Phase 4 Extractor: Reads text from image files using EasyOCR.

    Inherits from BaseExtractor to guarantee a consistent .extract() interface.

    EasyOCR uses a CRAFT text detector + CRNN recogniser under the hood,
    making it robust against varied fonts, sizes, and image qualities.
    """

    def extract(self, input_path: str) -> str:
        """
        Run OCR on an image file and return all detected text as a string.

        Args:
            input_path (str): Absolute or relative path to the image file.

        Returns:
            str: All detected text joined into a single readable string.
                 Returns a warning message if no text is found in the image.

        Raises:
            FileNotFoundError: If the image file does not exist at input_path.
            ValueError: If the file extension is not a supported image format.
            RuntimeError: If EasyOCR fails to process the image.
        """
        # ------------------------------------------------------------------
        # Validate: file must exist
        # ------------------------------------------------------------------
        if not os.path.exists(input_path):
            raise FileNotFoundError(
                f"❌ Image file not found: '{input_path}'\n"
                "   Please check the path and try again."
            )

        # ------------------------------------------------------------------
        # Validate: extension must be a supported image format
        # ------------------------------------------------------------------
        _, ext = os.path.splitext(input_path)
        ext = ext.lower()
        if ext not in SUPPORTED_IMAGE_EXTENSIONS:
            raise ValueError(
                f"❌ Unsupported image format: '{ext}'\n"
                f"   Supported formats: {', '.join(sorted(SUPPORTED_IMAGE_EXTENSIONS))}"
            )

        # ------------------------------------------------------------------
        # Initialise EasyOCR reader
        # gpu=False ensures CPU-only mode — works on any machine without CUDA.
        # Set gpu=True if you have a compatible NVIDIA GPU for faster OCR.
        # ------------------------------------------------------------------
        print("🔍 Running OCR on image...")

        try:
            reader = easyocr.Reader(OCR_LANGUAGES, gpu=False)
        except Exception as e:
            raise RuntimeError(
                f"❌ Failed to initialise EasyOCR reader: {e}"
            ) from e

        # ------------------------------------------------------------------
        # Run OCR
        # detail=0 returns plain text strings only (no bounding boxes / scores).
        # ------------------------------------------------------------------
        try:
            result = reader.readtext(input_path, detail=0)
        except Exception as e:
            raise RuntimeError(
                f"❌ EasyOCR could not process '{input_path}'.\n"
                f"   The file may be corrupted or in an unsupported colour mode.\n"
                f"   Details: {e}"
            ) from e

        # ------------------------------------------------------------------
        # Handle images with no readable text
        # ------------------------------------------------------------------
        if not result:
            warning = (
                "⚠️  No readable text was found in this image.\n"
                "   The image may be a photograph, illustration, or low-resolution scan."
            )
            print(warning)
            return warning

        # ------------------------------------------------------------------
        # Join all detected text fragments into one clean string
        # Each fragment is a line / word detected by EasyOCR.
        # We join with newlines to preserve rough spatial structure.
        # ------------------------------------------------------------------
        extracted_text = "\n".join(result)

        print("   ✅ Text extracted")
        return extracted_text
