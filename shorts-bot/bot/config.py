"""Paths and settings, read from environment variables (and shorts-bot/.env)."""
import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

PROMPTS_FILE = ROOT / "prompts.txt"
HISTORY_FILE = ROOT / "state" / "history.json"
OUTPUT_DIR = ROOT / "output"
MUSIC_DIR = ROOT / "music"          # optional: drop royalty-free .mp3 files here
SECRETS_DIR = ROOT / "secrets"      # git-ignored: YouTube OAuth files

CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-6")
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
TTS_VOICE = os.getenv("TTS_VOICE", "en-US-AndrewMultilingualNeural")
TTS_RATE = os.getenv("TTS_RATE", "+8%")
YOUTUBE_PRIVACY = os.getenv("YOUTUBE_PRIVACY", "public")
TTS_ENGINE = os.getenv("TTS_ENGINE", "auto").lower()          # auto | edge | piper
PIPER_VOICE = os.getenv("PIPER_VOICE", "en_US-ryan-high")      # offline backup voice
PIPER_LENGTH_SCALE = float(os.getenv("PIPER_LENGTH_SCALE", "0.92"))  # <1 speaks faster
MODELS_DIR = ROOT / "models"                                   # git-ignored voice downloads

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def ffmpeg_exe() -> str:
    """System ffmpeg if installed, otherwise the copy bundled with imageio-ffmpeg."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
