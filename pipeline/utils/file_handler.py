# pipeline/utils/file_handler.py
# Handles all file system operations:
#   - Ensuring required directories exist
#   - Detecting input PDF files
#   - Saving Markdown output to the /output folder

import os


class FileHandler:
    """
    Manages file system interactions for the ingestion pipeline.

    Responsibilities:
      - Auto-create /data and /output directories if they don't exist
      - Locate the input PDF file (from CLI arg or auto-detect in /data)
      - Save the final Markdown content to /output
    """

    # Default folder names used by the pipeline
    DATA_DIR = "data"
    OUTPUT_DIR = "output"

    def __init__(self):
        """
        Initialize the FileHandler and ensure required directories exist.
        Creates /data and /output folders automatically if missing.
        """
        self._ensure_directory(self.DATA_DIR)
        self._ensure_directory(self.OUTPUT_DIR)

    def _ensure_directory(self, directory: str) -> None:
        """
        Create a directory if it does not already exist.

        Args:
            directory (str): Path to the directory to create.
        """
        if not os.path.exists(directory):
            os.makedirs(directory)
            # Inform the user that a missing folder was auto-created
            print(f"   📁 Created missing directory: {directory}/")

    def get_input_filepath(self, filename: str = None) -> str:
        """
        Resolve the full path to the input PDF file.

        If a filename is provided (from CLI), look for it inside /data.
        If no filename is provided, auto-detect the first PDF in /data.

        Args:
            filename (str, optional): The PDF filename passed via CLI argument.

        Returns:
            str: The full relative path to the PDF file (e.g., "data/brand.pdf").

        Raises:
            FileNotFoundError: If the specified file doesn't exist or no PDFs are found.
        """
        if filename:
            # User specified a filename — build the full path
            filepath = os.path.join(self.DATA_DIR, filename)

            if not os.path.isfile(filepath):
                raise FileNotFoundError(
                    f"❌ Error: File '{filepath}' not found. "
                    f"Please place your PDF inside the '{self.DATA_DIR}/' folder."
                )
            return filepath

        else:
            # No filename given — auto-detect the first PDF in /data
            return self._auto_detect_pdf()

    def _auto_detect_pdf(self) -> str:
        """
        Scan the /data directory and return the path to the first PDF found.

        Returns:
            str: Full relative path to the first PDF file found.

        Raises:
            FileNotFoundError: If no PDF files exist in the /data directory.
        """
        try:
            # List all files in the data directory
            all_files = os.listdir(self.DATA_DIR)
        except Exception as e:
            raise FileNotFoundError(f"❌ Error reading '{self.DATA_DIR}/' directory: {e}")

        # Filter for files ending with .pdf (case-insensitive)
        pdf_files = [f for f in all_files if f.lower().endswith('.pdf')]

        if not pdf_files:
            raise FileNotFoundError(
                f"❌ Error: No PDF files found in '{self.DATA_DIR}/' folder. "
                f"Please add a PDF file and try again."
            )

        # Use the first PDF found (alphabetical order)
        first_pdf = sorted(pdf_files)[0]
        return os.path.join(self.DATA_DIR, first_pdf)

    def get_output_filepath(self, input_filepath: str) -> str:
        """
        Derive the output Markdown file path from the input PDF file path.
        The output filename matches the input filename but with a .md extension.

        Example: data/brand.pdf → output/brand.md

        Args:
            input_filepath (str): The full path to the input PDF file.

        Returns:
            str: The full relative path to the output Markdown file.
        """
        # Extract just the filename from the full path (e.g., "brand.pdf")
        base_filename = os.path.basename(input_filepath)

        # Replace the .pdf extension with .md
        md_filename = os.path.splitext(base_filename)[0] + ".md"

        # Build the full output path inside /output
        return os.path.join(self.OUTPUT_DIR, md_filename)

    def save_markdown(self, content: str, output_filepath: str) -> None:
        """
        Write the Markdown content to the specified output file.

        Args:
            content (str): The complete Markdown document as a string.
            output_filepath (str): The full path where the .md file will be saved.

        Raises:
            IOError: If the file cannot be written due to permissions or disk issues.
        """
        try:
            with open(output_filepath, 'w', encoding='utf-8') as f:
                f.write(content)
        except IOError as e:
            raise IOError(f"❌ Error saving file '{output_filepath}': {e}")

    @staticmethod
    def get_base_name(filepath: str) -> str:
        """
        Extract the base filename without its extension from a full file path.
        Used to generate the document title for the Markdown heading.

        Example: "data/brand.pdf" → "brand"

        Args:
            filepath (str): Full path to the file.

        Returns:
            str: The filename without directory path or extension.
        """
        base = os.path.basename(filepath)          # e.g., "brand.pdf"
        name_without_ext = os.path.splitext(base)[0]  # e.g., "brand"
        return name_without_ext
