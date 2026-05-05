# extract/web_extractor.py
# Phase 5 — Web Page Scraping
#
# Fetches a web page from a URL and extracts its meaningful text content
# using requests (HTTP) and BeautifulSoup (HTML parsing).
# No API key or browser automation required.
#
# Input:  A full URL, e.g. https://openai.com
# Output: Page title + clean body text as a single string
#
# Libraries:
#   requests        — pip install requests
#   beautifulsoup4  — pip install beautifulsoup4

import requests
from bs4 import BeautifulSoup

from extract.base_extractor import BaseExtractor


# HTML tags whose content we want to extract as meaningful text
CONTENT_TAGS = ["p", "h1", "h2", "h3", "h4", "li"]

# HTML tags that are purely structural / decorative — strip them entirely
NOISE_TAGS = ["nav", "footer", "script", "style", "header", "aside",
              "form", "button", "iframe", "noscript"]

# HTTP request timeout in seconds
REQUEST_TIMEOUT = 10


class WebExtractor(BaseExtractor):
    """
    Phase 5 Extractor: Scrapes a web page and returns its readable text.

    Inherits from BaseExtractor to guarantee a consistent .extract() interface.

    Extraction strategy:
        1. Fetch the raw HTML with requests
        2. Parse with BeautifulSoup
        3. Remove noise tags (nav, footer, scripts, styles, ads)
        4. Pull text only from meaningful tags (p, h1–h4, li)
        5. Prepend the page title and return as a clean string
    """

    def extract(self, input_path: str) -> str:
        """
        Scrape a web page and return its title + body text.

        Args:
            input_path (str): A full URL starting with http:// or https://.

        Returns:
            str: Page title followed by all extracted body text, joined by
                 newlines. Returns a warning string if no text is found.

        Raises:
            ValueError: If input_path is not a valid http/https URL.
            RuntimeError: If the page cannot be reached (timeout, DNS error,
                          HTTP 4xx/5xx, etc.).
        """
        url = input_path  # rename for clarity inside this method

        # ------------------------------------------------------------------
        # Validate: must be an http/https URL
        # ------------------------------------------------------------------
        if not (url.startswith("http://") or url.startswith("https://")):
            raise ValueError(
                f"❌ Invalid URL: '{url}'\n"
                "   URL must start with 'http://' or 'https://'."
            )

        # ------------------------------------------------------------------
        # Fetch the page
        # ------------------------------------------------------------------
        print("🌐 Scraping web page...")

        try:
            headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
            response = requests.get(url, timeout=REQUEST_TIMEOUT, headers=headers)
            # Raise an HTTPError for 4xx / 5xx status codes
            response.raise_for_status()
        except requests.exceptions.Timeout:
            raise RuntimeError(
                f"❌ Request timed out after {REQUEST_TIMEOUT}s for URL: '{url}'\n"
                "   The server may be slow or unreachable. Try again later."
            )
        except requests.exceptions.ConnectionError:
            raise RuntimeError(
                f"❌ Could not connect to '{url}'.\n"
                "   Check your internet connection or verify the URL is correct."
            )
        except requests.exceptions.HTTPError as e:
            raise RuntimeError(
                f"❌ HTTP error while fetching '{url}': {e}\n"
                "   The page may not exist (404) or access may be denied (403)."
            )
        except requests.exceptions.RequestException as e:
            raise RuntimeError(
                f"❌ Failed to fetch '{url}': {e}"
            ) from e

        # ------------------------------------------------------------------
        # Parse HTML with BeautifulSoup
        # ------------------------------------------------------------------
        soup = BeautifulSoup(response.text, "html.parser")

        # ------------------------------------------------------------------
        # Extract page title
        # ------------------------------------------------------------------
        title = ""
        if soup.title and soup.title.string:
            title = soup.title.string.strip()

        # ------------------------------------------------------------------
        # Remove noise tags (navigation, footers, scripts, styles, ads)
        # .decompose() removes the tag AND its children from the parse tree.
        # ------------------------------------------------------------------
        for tag in soup.find_all(NOISE_TAGS):
            tag.decompose()

        # ------------------------------------------------------------------
        # Extract meaningful text from content tags only
        # get_text(strip=True) collapses internal whitespace within each tag.
        # ------------------------------------------------------------------
        text_pieces = []
        for tag in soup.find_all(CONTENT_TAGS):
            text = tag.get_text(strip=True)
            if text:  # skip empty tags
                text_pieces.append(text)

        # ------------------------------------------------------------------
        # Handle pages with no extractable text
        # ------------------------------------------------------------------
        if not text_pieces:
            warning = (
                "⚠️  No readable text could be extracted from this page.\n"
                "   The page may be JavaScript-rendered, behind a login, or empty."
            )
            print(warning)
            # Still return the title if we have one
            return f"# {title}\n\n{warning}" if title else warning

        # ------------------------------------------------------------------
        # Assemble final output: title on top, then body text
        # ------------------------------------------------------------------
        body_text = "\n".join(text_pieces)

        if title:
            full_text = f"# {title}\n\n{body_text}"
        else:
            full_text = body_text

        print("   ✅ Page scraped successfully")
        return full_text