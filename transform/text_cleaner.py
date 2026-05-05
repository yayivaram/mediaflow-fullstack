# transform/text_cleaner.py
#
# Provides a single public function: clean_text(raw_text) → str
#
# PURPOSE:
#   Raw text extracted from audio transcriptions, OCR, or web scraping often
#   contains messy artefacts: extra spaces, repeated blank lines, stray
#   control characters, and Unicode symbols that break Markdown rendering.
#   This module normalises all of that before the text reaches the Markdown
#   converter, so every downstream step works with clean, predictable input.

import re


def clean_text(raw_text: str) -> str:
    """
    Normalise raw extracted text into clean, Markdown-safe plain text.

    Cleaning steps (applied in order):
        1. Strip leading/trailing whitespace from the whole document.
        2. Normalise Windows-style line endings (\\r\\n) to Unix (\\n).
        3. Strip leading/trailing spaces from every individual line.
        4. Collapse runs of multiple spaces on a single line → one space.
        5. Collapse runs of 3+ blank lines → a single blank line.
        6. Remove control characters that break Markdown (except \\n and \\t).
        7. Remove or replace common Unicode symbols that render oddly in MD.

    Args:
        raw_text (str): The unprocessed text string from any extractor.

    Returns:
        str: A clean, normalised text string ready for Markdown conversion.
    """
    if not raw_text:
        return ""

    text = raw_text

    # ------------------------------------------------------------------
    # Step 1: Strip leading/trailing whitespace from the whole document
    # Removes any accidental spaces or newlines at the very start/end.
    # ------------------------------------------------------------------
    text = text.strip()

    # ------------------------------------------------------------------
    # Step 2: Normalise line endings
    # Windows files use \r\n; some tools emit bare \r.
    # Standardise everything to Unix \n so later regex is simpler.
    # ------------------------------------------------------------------
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # ------------------------------------------------------------------
    # Step 3: Strip leading/trailing spaces from each individual line
    # Prevents lines like "   Hello world   " from breaking Markdown
    # indentation rules (4 spaces = code block in Markdown).
    # ------------------------------------------------------------------
    lines = text.split("\n")
    lines = [line.strip() for line in lines]
    text = "\n".join(lines)

    # ------------------------------------------------------------------
    # Step 4: Collapse multiple consecutive spaces on a single line
    # e.g. "Hello    world" → "Hello world"
    # We use a regex that matches 2+ spaces but NOT newlines.
    # ------------------------------------------------------------------
    text = re.sub(r"[ \t]{2,}", " ", text)

    # ------------------------------------------------------------------
    # Step 5: Collapse runs of 3 or more blank lines → one blank line
    # Whisper transcriptions and web scrapers often produce huge gaps.
    # Two consecutive \n characters = one blank line in plain text.
    # ------------------------------------------------------------------
    text = re.sub(r"\n{3,}", "\n\n", text)

    # ------------------------------------------------------------------
    # Step 6: Remove ASCII control characters (except \n and \t)
    # Characters in the range 0x00–0x1F (except \n=0x0A, \t=0x09)
    # are invisible and can corrupt Markdown files.
    # ------------------------------------------------------------------
    text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", text)

    # ------------------------------------------------------------------
    # Step 7: Remove / replace problematic Unicode characters
    # - Zero-width spaces (U+200B) and non-breaking spaces (U+00A0)
    #   are invisible but cause word-wrap and copy-paste issues.
    # - Soft hyphens (U+00AD) appear in some PDF extractions.
    # - Left/right double quotation marks → standard ASCII quotes
    #   so Markdown code blocks and YAML front-matter stay valid.
    # ------------------------------------------------------------------
    # Zero-width and invisible characters → remove
    text = re.sub(r"[\u200B\u200C\u200D\uFEFF]", "", text)

    # Non-breaking space → regular space
    text = text.replace("\u00A0", " ")

    # Soft hyphen → remove
    text = text.replace("\u00AD", "")

    # Curly / "smart" quotes → straight ASCII equivalents
    text = text.replace("\u201C", '"').replace("\u201D", '"')  # " "  → "
    text = text.replace("\u2018", "'").replace("\u2019", "'")  # ' '  → '

    # Em dash / en dash → hyphen-minus (safe in all Markdown parsers)
    text = text.replace("\u2014", "--").replace("\u2013", "-")

    # Ellipsis character → three dots
    text = text.replace("\u2026", "...")

    # ------------------------------------------------------------------
    # Final strip: one last pass to remove any trailing spaces introduced
    # by the replacements above.
    # ------------------------------------------------------------------
    text = text.strip()

    return text
