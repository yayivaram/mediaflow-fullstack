# transform/markdown_converter.py
# Responsible for cleaning raw extracted text and converting it into
# structured, readable Markdown format.

import re


class MarkdownConverter:
    """
    Cleans raw text extracted from a PDF and converts it into Markdown format.

    Conversion rules applied:
      - ALL CAPS lines are treated as section headings (## Heading)
      - Lines starting with '-' or '•' are treated as bullet points
      - Remaining lines are wrapped as clean paragraphs
      - Page separators (---) are inserted between pages
      - A main title (# filename) is added at the top
    """

    def __init__(self, title: str):
        """
        Initialize the converter with the document title.

        Args:
            title (str): The base filename (without extension) used as the main heading.
        """
        self.title = title

    def clean_text(self, raw_text: str) -> str:
        """
        Clean a single page's raw text by removing extra whitespace,
        normalizing line breaks, and stripping blank lines.

        Args:
            raw_text (str): The raw text extracted from a PDF page.

        Returns:
            str: Cleaned text with normalized spacing and no blank lines.
        """
        # Normalize Windows-style line endings to Unix-style
        text = raw_text.replace('\r\n', '\n').replace('\r', '\n')

        # Split into individual lines for processing
        lines = text.split('\n')

        cleaned_lines = []
        for line in lines:
            # Strip leading/trailing whitespace from each line
            stripped = line.strip()

            # Skip completely empty or whitespace-only lines
            if stripped:
                # Collapse multiple internal spaces into a single space
                normalized = re.sub(r' {2,}', ' ', stripped)
                cleaned_lines.append(normalized)

        # Rejoin the cleaned lines with single newlines
        return '\n'.join(cleaned_lines)

    def convert_line_to_markdown(self, line: str) -> str:
        """
        Convert a single cleaned line into its appropriate Markdown representation.

        Rules:
          - ALL CAPS line (3+ chars, no lowercase) → ## Heading
          - Line starting with '-' or '•' → markdown bullet point
          - Everything else → plain paragraph text

        Args:
            line (str): A single cleaned line of text.

        Returns:
            str: The line formatted as Markdown.
        """
        # Check if the line is ALL CAPS (heading detection)
        # Conditions: at least 3 characters, contains letters, no lowercase letters
        stripped = line.strip()

        if len(stripped) >= 3 and stripped.upper() == stripped and re.search(r'[A-Z]', stripped):
            # Format as a level-2 Markdown heading
            return f"## {stripped.title()}"

        # Check if the line is already a bullet point (starts with - or •)
        if stripped.startswith('-') or stripped.startswith('•'):
            # Normalize bullet: replace • with - for consistent Markdown
            bullet_content = stripped.lstrip('-•').strip()
            return f"- {bullet_content}"

        # Default: treat as a regular paragraph line
        return stripped

    def convert(self, pages: list[str]) -> str:
        """
        Convert a list of page text strings into a single Markdown document.

        Steps:
          1. Add the main document title at the top
          2. For each page: clean the text, convert each line to Markdown
          3. Insert a page separator (---) between pages

        Args:
            pages (list[str]): List of raw text strings, one per PDF page.

        Returns:
            str: The complete Markdown document as a single string.
        """
        # Start the document with the main title heading
        markdown_parts = [f"# {self.title}", ""]

        for page_index, raw_page_text in enumerate(pages):
            # Step 1: Clean the raw page text
            cleaned = self.clean_text(raw_page_text)

            if not cleaned:
                # Skip pages that are empty after cleaning
                continue

            # Step 2: Convert each line to its Markdown equivalent
            lines = cleaned.split('\n')
            markdown_lines = []

            for line in lines:
                if line.strip():
                    md_line = self.convert_line_to_markdown(line)
                    markdown_lines.append(md_line)

            # Join the converted lines into a page block
            page_block = '\n'.join(markdown_lines)
            markdown_parts.append(page_block)

            # Step 3: Add a page separator after each page (except the last)
            if page_index < len(pages) - 1:
                markdown_parts.append("\n---\n")

        # Combine all parts into the final Markdown document
        return '\n'.join(markdown_parts)
