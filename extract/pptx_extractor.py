import os
from pptx import Presentation
from extract.base_extractor import BaseExtractor


class PptxExtractor(BaseExtractor):
    """
    Phase 6 Extractor: Reads a PowerPoint file and returns
    all slide content as structured text.
    """

    def extract(self, input_path: str) -> str:
        try:
            print("📊 Extracting text from PowerPoint...")

            input_path = os.path.abspath(input_path)

            if not os.path.exists(input_path):
                raise Exception(f"File not found: {input_path}")

            prs = Presentation(input_path)

            if len(prs.slides) == 0:
                raise Exception("This PowerPoint has no slides.")

            all_text = []

            for i, slide in enumerate(prs.slides, start=1):
                slide_text = []
                slide_title = f"Slide {i}"

                for shape in slide.shapes:
                    if not shape.has_text_frame:
                        continue

                    for para in shape.text_frame.paragraphs:
                        text = para.text.strip()
                        if not text:
                            continue

                        # First text of slide = treat as title
                        if not slide_text:
                            slide_title = text
                            slide_text.append(f"## Slide {i}: {text}")
                        else:
                            slide_text.append(text)

                if slide_text:
                    all_text.append("\n".join(slide_text))
                    print(f"   ✅ Slide {i} extracted: {slide_title}")
                else:
                    print(f"   ⚠️  Slide {i} skipped (no text found)")

            if not all_text:
                return "⚠️ No readable text found in this PowerPoint."

            print(f"   ✅ Total {len(prs.slides)} slides processed")
            return "\n\n---\n\n".join(all_text)

        except Exception as e:
            raise Exception(f"PowerPoint extraction failed: {str(e)}")
