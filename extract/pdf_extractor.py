# extract/pdf_extractor.py
# Responsible for extracting text from PDF files page by page using pdfplumber.
# Returns a list of strings, one per page.

import pdfplumber


class PDFExtractor:
    """
    Extracts text content from a PDF file using pdfplumber.
    Handles multi-page PDFs and skips pages with no extractable text.
    """

    def __init__(self, filepath: str):
        """
        Initialize the extractor with the path to the PDF file.

        Args:
            filepath (str): Full path to the PDF file.
        """
        self.filepath = filepath

    def extract(self) -> list[str]:
        """
        Open the PDF and extract text from each page.

        Returns:
            list[str]: A list where each element is the text content of one page.
                       Pages with no text are skipped (not included in the list).

        Raises:
            FileNotFoundError: If the PDF file does not exist.
            Exception: For any other unrecoverable error during extraction.
        """
        pages_text = []  # Will hold extracted text for each valid page

        try:
            with pdfplumber.open(self.filepath) as pdf:
                total_pages = len(pdf.pages)

                if total_pages == 0:
                    print("⚠️  Warning: PDF has no pages.")
                    return pages_text

                for page_number, page in enumerate(pdf.pages, start=1):
                    try:
                        # Attempt to extract text from the current page
                        text = page.extract_text()

                        if text and text.strip():
                            # Page has valid text — add it to results
                            pages_text.append(text)
                            print(f"   ✅ Page {page_number} extracted")
                        else:
                            # Page exists but has no extractable text (e.g., image-only page)
                            print(f"   ⚠️  Page {page_number} skipped (no text found)")

                    except Exception as page_error:
                        # If a single page fails, skip it and continue with the rest
                        print(f"   ⚠️  Page {page_number} skipped (error: {page_error})")

        except FileNotFoundError:
            # Re-raise so main.py can handle it with a user-friendly message
            raise

        except Exception as e:
            # Catch any other pdfplumber-related errors
            raise Exception(f"Failed to read PDF file: {e}")

        return pages_text
