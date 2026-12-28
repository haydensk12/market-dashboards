"""Free neural voiceover with edge-tts, one clip per scene, with word timings for captions."""
import subprocess
import time
import wave
from pathlib import Path

import edge_tts

from .config import TTS_RATE, TTS_VOICE, ffmpeg_exe

TICKS = 10_000_000  # edge-tts reports offsets in 100-nanosecond units
GAP = 0.25          # short pause between scenes, in seconds


def _synthesize(text: str, mp3_path: Path, attempts: int = 5) -> list[dict]:
    # The free service drops connections now and then; wait and retry before giving up.
    for attempt in range(1, attempts + 1):
        try:
            return _synthesize_once(text, mp3_path)
        except edge_tts.exceptions.EdgeTTSException:
            if attempt == attempts:
                raise
            time.sleep(3 * attempt)


def _synthesize_once(text: str, mp3_path: Path) -> list[dict]:
    comm = edge_tts.Communicate(text, TTS_VOICE, rate=TTS_RATE, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as f:
        for chunk in comm.stream_sync():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "start": chunk["offset"] / TICKS,
                    "end": (chunk["offset"] + chunk["duration"]) / TICKS,
                })
    return words


def _norm(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


def _restore_punctuation(words: list[dict], text: str) -> list[dict]:
    """edge-tts drops punctuation from word timings; copy each word's spelling back from the
    script so captions can break at commas and full stops."""
    tokens = text.split()
    j = 0
    for w in words:
        key = _norm(w["text"])
        for k in range(j, min(j + 4, len(tokens))):
            if _norm(tokens[k]).startswith(key) and key:
                w["text"] = tokens[k] if _norm(tokens[k]) == key else w["text"]
                j = k + 1
                break
    if words:
        words[-1]["scene_end"] = True
    return words


def _to_wav(mp3_path: Path, wav_path: Path) -> float:
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(mp3_path),
                    "-ar", "44100", "-ac", "1", str(wav_path)], check=True)
    with wave.open(str(wav_path)) as w:
        return w.getnframes() / w.getframerate()


def make_voiceover(scene_texts: list[str], work: Path) -> tuple[Path, list[float], list[dict]]:
    """Returns (narration.wav, duration of each scene, all words with absolute timings)."""
    durations, all_words, wavs = [], [], []
    t = 0.0
    for i, text in enumerate(scene_texts):
        mp3, wav = work / f"voice_{i}.mp3", work / f"voice_{i}.wav"
        words = _restore_punctuation(_synthesize(text, mp3), text)
        length = _to_wav(mp3, wav) + GAP
        for w in words:
            all_words.append({**w, "start": w["start"] + t, "end": w["end"] + t})
        durations.append(length)
        wavs.append(wav)
        t += length

    out = work / "narration.wav"
    with wave.open(str(out), "wb") as dst:
        dst.setnchannels(1)
        dst.setsampwidth(2)
        dst.setframerate(44100)
        silence = b"\x00\x00" * int(44100 * GAP)
        for wav in wavs:
            with wave.open(str(wav)) as src:
                dst.writeframes(src.readframes(src.getnframes()))
            dst.writeframes(silence)
    return out, durations, all_words
