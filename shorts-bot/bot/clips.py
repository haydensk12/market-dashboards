"""Clip mode: turn a long video you have the rights to into vertical Shorts/Reels.

Only use videos you made, videos with a Creative Commons licence that allows reuse (credit the
creator with --credit), or videos whose owner gave you written permission. Download your own
uploads from YouTube Studio (Content > ... > Download) and pass the file.

    transcribe (faster-whisper, on this computer) -> Claude picks the best moments ->
    cut each one -> vertical frame (blurred fill behind the original) -> burned-in captions
"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from pydantic import BaseModel, Field

from .captions import write_captions
from .config import CLAUDE_MODEL, FPS, HEIGHT, OUTPUT_DIR, WIDTH, ffmpeg_exe

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")  # tiny / base / small / medium
TRANSCRIPTS = OUTPUT_DIR / ".transcripts"


class Highlight(BaseModel):
    start: float = Field(description="Start time in seconds, at the beginning of a sentence.")
    end: float = Field(description="End time in seconds, at the end of a sentence. 20-60 s after start.")
    title: str = Field(description="Curiosity-driven title under 70 characters, no hashtags.")
    description: str = Field(description="1-2 sentence post description, no hashtags.")
    hashtags: list[str] = Field(description="3-5 relevant hashtags without the # sign.")


class Highlights(BaseModel):
    clips: list[Highlight] = Field(description="The best moments, best first.")


SYSTEM = """You pick moments from a long video's transcript to post as vertical short-form clips \
(YouTube Shorts, TikTok, Reels).
Rules:
- Each clip is 20-60 seconds and makes sense on its own to someone who never saw the full video.
- The first sentence must hook: a bold claim, a question, a surprising moment or a punchline set-up.
- Start at the beginning of a sentence and end at the end of one, using the timestamps given.
- Prefer moments with a clear payoff: a story with an ending, a strong opinion, a useful tip, a laugh.
- Clips must not overlap. Titles and descriptions must describe what is actually said; don't invent."""


# --- transcript -------------------------------------------------------------------------------

def _file_key(path: Path) -> str:
    st = path.stat()
    return hashlib.sha1(f"{path.resolve()}|{st.st_size}|{st.st_mtime}|{WHISPER_MODEL}".encode()).hexdigest()[:16]


def _audio(video: Path):
    """16 kHz mono samples via the bot's ffmpeg (faster-whisper's own decoder depends on PyAV versions)."""
    import numpy as np
    raw = subprocess.run([ffmpeg_exe(), "-loglevel", "error", "-i", str(video), "-vn", "-ac", "1",
                          "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def transcribe(video: Path) -> dict:
    """Word-level transcript, cached so a video is only transcribed once."""
    TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
    cache = TRANSCRIPTS / f"{_file_key(video)}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    from faster_whisper import WhisperModel
    print(f"  transcribing with Whisper '{WHISPER_MODEL}' (first run downloads the model)...")
    model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    segments, info = model.transcribe(_audio(video), word_timestamps=True, vad_filter=True)
    segs = []
    for s in segments:
        segs.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                     "words": [{"text": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)}
                               for w in (s.words or []) if w.word.strip()]})
    data = {"duration": info.duration, "language": info.language, "segments": segs}
    cache.write_text(json.dumps(data), encoding="utf-8")
    return data


def _transcript_text(t: dict) -> str:
    return "\n".join(f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}" for s in t["segments"])


# --- choosing moments -------------------------------------------------------------------------

def _request(t: dict, count: int) -> str:
    return (f"Video length: {t['duration']:.0f} seconds. Pick up to {count} clip(s).\n\n"
            f"Transcript (seconds):\n{_transcript_text(t)}")


def pick_highlights(t: dict, count: int) -> Highlights:
    import anthropic
    response = anthropic.Anthropic().beta.messages.parse(
        model=CLAUDE_MODEL, max_tokens=16000, system=SYSTEM,
        messages=[{"role": "user", "content": _request(t, count)}],
        output_format=Highlights, output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
    )
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"Claude did not return usable highlights (stop_reason={response.stop_reason})")
    return response.parsed_output


def task_brief(t: dict, count: int, out_path: str) -> str:
    """Instructions for Claude Code (subscription, no API key) to pick the moments itself."""
    schema = json.dumps(Highlights.model_json_schema(), indent=2)
    return f"""{SYSTEM}

{_request(t, count)}

Write your picks as a single JSON object to the file `{out_path}`, matching this JSON Schema exactly \
(no extra keys, no comments, no markdown fences). Write only that file; do not change any other file.

{schema}
"""


def load_highlights(path: Path) -> Highlights:
    return Highlights.model_validate(json.loads(path.read_text(encoding="utf-8")))


# --- cutting ----------------------------------------------------------------------------------

def _snap(t: dict, h: Highlight) -> tuple[float, float, list[dict]]:
    """Snap the cut to word edges and return the clip's words, re-timed from zero."""
    words = [w for s in t["segments"] for w in s["words"]]
    inside = [w for w in words if w["start"] >= h.start - 0.3 and w["end"] <= h.end + 0.5]
    if not inside:
        raise RuntimeError(f"No speech between {h.start}s and {h.end}s")
    start = max(0.0, inside[0]["start"] - 0.15)
    end = min(t["duration"], inside[-1]["end"] + 0.4)
    return start, end, [{**w, "start": w["start"] - start, "end": w["end"] - start} for w in inside]


def render_clip(video: Path, t: dict, h: Highlight, out_path: Path, work: Path) -> Path:
    start, end, words = _snap(t, h)
    ass = write_captions(words, end - start, work / "captions.ass")
    # Sit captions in the blurred band below a landscape picture rather than on top of it.
    ass.write_text(ass.read_text(encoding="utf-8").replace(",80,80,620,1", ",80,80,430,1"), encoding="utf-8")
    vf = (f"[0:v]split[a][b];"
          f"[a]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},"
          f"boxblur=24:4,eq=brightness=-0.08[bg];"
          f"[b]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},setsar=1,ass=captions.ass[v]")
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error",
                    "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(video.resolve()),
                    "-filter_complex", vf, "-map", "[v]", "-map", "0:a:0?",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                    str(out_path.resolve())], cwd=work, check=True)
    return out_path
