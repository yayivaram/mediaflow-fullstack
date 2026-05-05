# extract/audio_extractor.py
# Phase 2 — Audio Transcription
#
# Converts audio files (.mp3, .wav, .m4a, .ogg) to plain text using
# OpenAI Whisper running entirely on the local machine.
# No API key or internet connection is required for transcription.
#
# Supported formats: .mp3  .wav  .m4a  .ogg
#
# Library: openai-whisper
#   Install: pip install openai-whisper
#   Whisper automatically handles long audio files by splitting them
#   into 30-second chunks internally — no manual chunking needed.

import os
import whisper

from extract.base_extractor import BaseExtractor


# Supported audio file extensions
SUPPORTED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg"}


class AudioExtractor(BaseExtractor):
    """
    Phase 2 Extractor: Transcribes audio files to text using OpenAI Whisper.

    Inherits from BaseExtractor to guarantee a consistent .extract() interface
    across all pipeline extractors.

    The Whisper "base" model offers a good balance between speed and accuracy
    for most use cases. Swap to "small", "medium", or "large" for higher
    accuracy at the cost of more RAM and processing time.
    """

    # Whisper model size — "base" is fast and accurate enough for most audio.
    # Options: "tiny", "base", "small", "medium", "large"
    MODEL_SIZE = "base"

    def extract(self, input_path: str) -> str:
        """
        Transcribe an audio file to plain text using Whisper.

        Args:
            input_path (str): Absolute or relative path to the audio file.

        Returns:
            str: The full transcribed text as a single clean string.

        Raises:
            FileNotFoundError: If the audio file does not exist at input_path.
            ValueError: If the file extension is not a supported audio format.
            RuntimeError: If Whisper fails to read or transcribe the audio.
        """
        # ------------------------------------------------------------------
        # Validate: file must exist
        # ------------------------------------------------------------------
        if not os.path.exists(input_path):
            raise FileNotFoundError(
                f"❌ Audio file not found: '{input_path}'\n"
                "   Please check the path and try again."
            )

        # ------------------------------------------------------------------
        # Validate: extension must be a supported audio format
        # ------------------------------------------------------------------
        _, ext = os.path.splitext(input_path)
        ext = ext.lower()
        if ext not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ValueError(
                f"❌ Unsupported audio format: '{ext}'\n"
                f"   Supported formats: {', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}"
            )

        # ------------------------------------------------------------------
        # Load Whisper model
        # The model is downloaded once and cached locally on first run.
        # ------------------------------------------------------------------
        print("🎙️ Transcribing audio... (this may take a moment)")
        print(f"   Loading Whisper model: '{self.MODEL_SIZE}'")

        try:
            model = whisper.load_model(self.MODEL_SIZE)
        except Exception as e:
            raise RuntimeError(
                f"❌ Failed to load Whisper model '{self.MODEL_SIZE}': {e}"
            ) from e

        # ------------------------------------------------------------------
        # Transcribe the audio file
        # Whisper handles long files automatically via internal chunking.
        # ------------------------------------------------------------------
        try:
            result = model.transcribe(input_path)
        except Exception as e:
            raise RuntimeError(
                f"❌ Whisper could not transcribe '{input_path}'.\n"
                f"   The file may be corrupted or in an unsupported codec.\n"
                f"   Details: {e}"
            ) from e

        # ------------------------------------------------------------------
        # Extract and return the transcribed text
        # ------------------------------------------------------------------
        transcribed_text = result.get("text", "").strip()

        if not transcribed_text:
            print("⚠️  Warning: Whisper returned empty transcription. "
                  "The audio may be silent or inaudible.")
            return ""

        print("   ✅ Transcription complete")
        return transcribed_text
