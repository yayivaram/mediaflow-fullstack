# utils/logger.py
#
# Centralised logging for the Media-to-Markdown pipeline.
#
# Logs to TWO destinations simultaneously:
#   1. Terminal  — coloured, emoji-prefixed output for human readability
#   2. File      — pipeline.log in the project root for persistent records
#
# Log format: [2024-01-01 12:00:00] LEVEL - Message
#
# Public API:
#   log_info(message)                    — informational progress messages
#   log_warning(message)                 — non-fatal issues worth noting
#   log_error(message, exception=None)   — errors; optionally logs full traceback

import logging
import os
import sys
import traceback

# ---------------------------------------------------------------------------
# WINDOWS UTF-8 TERMINAL FIX
# ---------------------------------------------------------------------------
# On Windows, the default terminal encoding is often CP1252, which cannot
# render emoji or many Unicode characters. We reconfigure stdout/stderr to
# use UTF-8 so that emoji prefixes in log messages display correctly.
# This is a no-op on macOS/Linux where UTF-8 is already the default.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass  # Python < 3.7 — skip silently

if sys.stderr.encoding and sys.stderr.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass


# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

# Log file lives in the project root (one level up from utils/)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE_PATH = os.path.join(_PROJECT_ROOT, "pipeline.log")

# Log record format used by the file handler
_FILE_LOG_FORMAT = "[%(asctime)s] %(levelname)s - %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Logger name — using a named logger avoids polluting the root logger
_LOGGER_NAME = "pipeline"


# ---------------------------------------------------------------------------
# INTERNAL SETUP — runs once when this module is first imported
# ---------------------------------------------------------------------------

def _build_logger() -> logging.Logger:
    """
    Create and configure the pipeline logger with two handlers:
      - StreamHandler  → terminal output
      - FileHandler    → pipeline.log

    Returns:
        logging.Logger: The configured logger instance.
    """
    logger = logging.getLogger(_LOGGER_NAME)

    # Avoid adding duplicate handlers if this module is imported multiple times
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)  # capture everything; handlers filter level

    formatter = logging.Formatter(_FILE_LOG_FORMAT, datefmt=_DATE_FORMAT)

    # ------------------------------------------------------------------
    # Handler 1: File — writes structured log records to pipeline.log
    # mode='a' appends so previous runs are preserved.
    # encoding='utf-8' ensures emoji and Unicode in messages are safe.
    # ------------------------------------------------------------------
    try:
        file_handler = logging.FileHandler(LOG_FILE_PATH, mode="a", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as e:
        # If we can't write the log file, warn on stderr but don't crash
        import sys
        print(f"⚠️  Logger: Could not open log file '{LOG_FILE_PATH}': {e}",
              file=sys.stderr)

    # ------------------------------------------------------------------
    # Handler 2: Terminal — writes to stdout so it appears in the console
    # We do NOT attach a formatter here; the helper functions below
    # print their own coloured/emoji-prefixed lines directly, so the
    # StreamHandler is used only as a pass-through for the raw message.
    # ------------------------------------------------------------------
    # (Terminal output is handled manually in the helper functions below
    #  to allow emoji prefixes and colour without a custom Formatter class.)

    return logger


# Module-level logger instance
_logger = _build_logger()


# ---------------------------------------------------------------------------
# PUBLIC HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def log_info(message: str) -> None:
    """
    Log an informational message.

    Prints to terminal with a ℹ️  prefix and writes to pipeline.log at INFO level.

    Args:
        message (str): The message to log.
    """
    print(f"ℹ️  {message}")
    _logger.info(message)


def log_warning(message: str) -> None:
    """
    Log a warning message for non-fatal issues.

    Prints to terminal with a ⚠️  prefix and writes to pipeline.log at WARNING level.

    Args:
        message (str): The warning message to log.
    """
    print(f"⚠️  WARNING: {message}")
    _logger.warning(message)


def log_error(message: str, exception: Exception = None) -> None:
    """
    Log an error message, optionally including a full exception traceback.

    Prints to terminal with a ❌ prefix and writes to pipeline.log at ERROR level.
    If an exception object is provided, the full traceback is appended to the
    log file entry so developers can diagnose the root cause.

    Args:
        message   (str):       The human-readable error description.
        exception (Exception): Optional — the caught exception whose traceback
                               should be recorded in the log file.
    """
    print(f"❌ ERROR: {message}")

    if exception is not None:
        # Format the full traceback as a string and append it to the message
        tb_lines = traceback.format_exception(
            type(exception), exception, exception.__traceback__
        )
        tb_string = "".join(tb_lines).strip()
        full_message = f"{message}\nTraceback:\n{tb_string}"
        _logger.error(full_message)
    else:
        _logger.error(message)
