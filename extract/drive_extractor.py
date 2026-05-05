# extract/drive_extractor.py
# Downloads files from Google Drive (single file or entire folder)

import os
import re
import gdown
from extract.base_extractor import BaseExtractor


class DriveExtractor(BaseExtractor):
    """
    Downloads files from Google Drive (single file or entire folder).
    Returns the path to downloaded content.
    """

    def extract(self, input_path: str) -> str:
        try:
            print("☁️  Connecting to Google Drive...")

            project_root = os.path.dirname(
                os.path.dirname(os.path.abspath(__file__))
            )
            download_folder = os.path.join(
                project_root, 'data', 'drive_downloads'
            )

            if os.path.exists(download_folder):
                import shutil
                shutil.rmtree(download_folder)

            os.makedirs(download_folder, exist_ok=True)

            if '/file/d/' in input_path:
                print("   📄 Detected: Single file")
                self._download_single_file(input_path, download_folder)
            elif '/folders/' in input_path:
                print("   📁 Detected: Folder")
                self._download_folder(input_path, download_folder)
            else:
                raise Exception(
                    "Invalid Google Drive URL. Must be a file or folder link."
                )

            print("   ✅ Download complete!")
            return download_folder

        except Exception as e:
            raise Exception(f"Google Drive download failed: {str(e)}")

    def _download_single_file(self, url: str, output_folder: str):
        file_id = self._extract_id(url)
        if not file_id:
            raise Exception("Could not extract file ID from URL")
        print(f"   📥 Downloading file ID: {file_id}")
        gdown.download(
            id=file_id,
            output=output_folder + "/",
            quiet=False
        )

    def _download_folder(self, url: str, output_folder: str):
        folder_id = self._extract_id(url)
        if not folder_id:
            raise Exception("Could not extract folder ID from URL")
        print(f"   📥 Downloading folder ID: {folder_id}")
        gdown.download_folder(
            id=folder_id,
            output=output_folder,
            quiet=False,
            use_cookies=False
        )

    def _extract_id(self, url: str) -> str:
        patterns = [
            r'/folders/([a-zA-Z0-9_-]+)',
            r'/file/d/([a-zA-Z0-9_-]+)',
            r'open\?id=([a-zA-Z0-9_-]+)',
            r'id=([a-zA-Z0-9_-]+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None