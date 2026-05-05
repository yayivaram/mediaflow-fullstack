import os
import shutil
import subprocess
import whisper
from moviepy import VideoFileClip
from extract.base_extractor import BaseExtractor

class VideoExtractor(BaseExtractor):
    def extract(self, input_path: str) -> str:
        temp_audio_path = None
        converted_path = None

        try:
            print("🎬 Extracting audio from video...")

            input_path = os.path.abspath(input_path)

            project_root = os.path.dirname(os.path.abspath(__file__))
            data_folder = os.path.join(project_root, '..', 'data')
            data_folder = os.path.normpath(data_folder)

            os.makedirs(data_folder, exist_ok=True)

            temp_audio_path = os.path.normpath(
                os.path.join(data_folder, 'temp_audio.wav')
            )
            converted_path = os.path.normpath(
                os.path.join(data_folder, 'temp_audio_converted.wav')
            )

            print(f"   📁 Temp audio will be saved to: {temp_audio_path}")

            video = VideoFileClip(input_path)

            if video.audio is None:
                raise Exception("This video has no audio track.")

            video.audio.write_audiofile(
                temp_audio_path,
                codec='pcm_s16le',
                fps=16000,
                logger=None
            )
            video.close()

            if not os.path.exists(temp_audio_path):
                raise Exception(
                    f"Temp audio file was not created at: {temp_audio_path}"
                )

            print(f"   ✅ Audio extracted to: {temp_audio_path}")

            ffmpeg_path = shutil.which("ffmpeg")

            if not ffmpeg_path:
                ffmpeg_path = r"C:\Users\siddh\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
            
                print(f"   🔧 ffmpeg found at: {ffmpeg_path}")

            subprocess.run([
                ffmpeg_path,
                '-i', temp_audio_path,
                '-ar', '16000',
                '-ac', '1',
                '-c:a', 'pcm_s16le',
                converted_path,
                '-y'
            ], check=True, capture_output=True)

            print("   ✅ Audio converted successfully")

            print("🎙️ Transcribing audio... (this may take a moment)")
            print("   Loading Whisper model: 'base'")

            # Add ffmpeg to PATH so Whisper can find it internally
            ffmpeg_dir = os.path.dirname(ffmpeg_path)
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]

            model = whisper.load_model("base")
            result = model.transcribe(converted_path)
            text = result["text"].strip()

            print("   ✅ Transcription complete")

            return text

        except Exception as e:
            raise Exception(f"Video extraction failed: {str(e)}")

        finally:
            if temp_audio_path and os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)
                print("   🗑️ Temp audio cleaned up")
            if converted_path and os.path.exists(converted_path):
                os.remove(converted_path)
                print("   🗑️ Converted audio cleaned up")