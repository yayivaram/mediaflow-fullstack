# extract/base_extractor.py
#
# WHY THIS PATTERN EXISTS:
# -------------------------
# This abstract base class enforces a consistent interface across ALL extractors
# in the pipeline. Every extractor (PDF, Audio, Video, Image, Web) must implement
# the same `extract()` method signature. This means:
#
#   1. main.py can call `extractor.extract(input_path)` without knowing which
#      extractor it's using — true polymorphism.
#   2. Adding a new media type in the future is as simple as:
#        - Create a new file in extract/
#        - Inherit from BaseExtractor
#        - Implement the extract() method
#      Nothing else in the pipeline needs to change.
#   3. If a developer forgets to implement extract(), they get a clear
#      NotImplementedError at runtime instead of a confusing AttributeError.
#
# DESIGN PATTERN: Template Method / Strategy Pattern
# All extractors share the same "slot" in the pipeline but swap out their
# internal logic independently.


class BaseExtractor:
    """
    Abstract base class for all media extractors in the pipeline.

    Every extractor (PDF, Audio, Video, Image, Web) must inherit from this
    class and implement the `extract()` method. This guarantees a uniform
    interface so the pipeline orchestrator (main.py) can call any extractor
    the same way, regardless of the underlying media type.

    Usage:
        class MyExtractor(BaseExtractor):
            def extract(self, input_path: str) -> str:
                # your extraction logic here
                return "extracted text"
    """

    def extract(self, input_path: str) -> str:
        """
        Extract raw text content from the given input source.

        Args:
            input_path (str): Path to the input file, or a URL for web extraction.

        Returns:
            str: The extracted raw text content as a plain string.

        Raises:
            NotImplementedError: If a subclass does not override this method.
        """
        raise NotImplementedError(
            f"'{type(self).__name__}' must implement the extract() method. "
            "All extractors must inherit from BaseExtractor and define extract()."
        )
