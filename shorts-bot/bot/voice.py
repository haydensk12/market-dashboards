"""Free neural voiceover with edge-tts, one clip per scene, with word timings for captions."""
import subprocess
import time
import wave
from pathlib import Path

import edge_tts

from .config import (MODELS_DIR, PIPER_LENGTH_SCALE, PIPER_VOICE, TTS_ENGINE, TTS_RATE,
                     TTS_VOICE, ffmpeg_exe)

TICKS = 10_000_000  # edge-tts reports offsets in 100-nanosecond units
GAP = 0.25          # short pause between scenes, in seconds


def _synthesize(text: str, mp3_path: Path, voice: str | None = None, attempts: int = 5,
                rate: str | None = None) -> list[dict]:
    # The free service drops connections now and then; wait and retry before giving up.
    for attempt in range(1, attempts + 1):
        try:
            return _synthesize_once(text, mp3_path, voice or TTS_VOICE, rate or TTS_RATE)
        except edge_tts.exceptions.EdgeTTSException:
            if attempt == attempts:
                raise
            time.sleep(3 * attempt)


def _synthesize_once(text: str, mp3_path: Path, voice: str, rate: str = TTS_RATE) -> list[dict]:
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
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


def _scene_edge(text: str, i: int, work: Path, voice: str | None = None,
                rate: str | None = None) -> tuple[Path, list[dict], float]:
    mp3, wav = work / f"voice_{i}.mp3", work / f"voice_{i}.wav"
    words = _restore_punctuation(_synthesize(text, mp3, voice, rate=rate), text)
    return wav, words, _to_wav(mp3, wav)


# --- Offline backup voice (Piper) -------------------------------------------------------
# Microsoft's free voice service often refuses connections from cloud servers such as
# GitHub Actions. Piper runs on the machine itself, so it always works.

_PIPER_CACHE: dict = {}


def _piper_voice(name: str | None = None):
    from piper_tts import PiperVoice
    from piper_tts.download_voices import download_voice
    name = name or PIPER_VOICE
    if name not in _PIPER_CACHE:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        model = MODELS_DIR / f"{name}.onnx"
        if not model.exists():
            print(f"  downloading Piper voice {name} (one time)...")
            download_voice(name, MODELS_DIR)
        _PIPER_CACHE[name] = PiperVoice.load(model)
    return _PIPER_CACHE[name]


def _estimate_timings(text: str, duration: float) -> list[dict]:
    """Piper gives no word timings, so spread words over the clip by length, with extra
    weight after punctuation for the natural pause there. Close enough for 3-word captions."""
    tokens = text.split()
    lead, tail = 0.08, 0.15
    weights = [len(t) + 1 + (4 if t[-1:] in ".!?" else 2 if t[-1:] in ",;:" else 0) for t in tokens]
    span = max(duration - lead - tail, 0.1)
    words, t = [], lead
    for tok, w in zip(tokens, weights):
        d = span * w / sum(weights)
        words.append({"text": tok, "start": t, "end": t + d * 0.85})
        t += d
    if words:
        words[-1]["scene_end"] = True
    return words


def _scene_piper(voice, text: str, i: int, work: Path,
                 length_scale: float | None = None) -> tuple[Path, list[dict], float]:
    from piper_tts import SynthesisConfig
    raw, wav = work / f"voice_{i}_piper.wav", work / f"voice_{i}.wav"
    with wave.open(str(raw), "wb") as f:
        voice.synthesize_wav(text, f, syn_config=SynthesisConfig(length_scale=length_scale or PIPER_LENGTH_SCALE))
    length = _to_wav(raw, wav)  # resample to the 44.1 kHz mono the mixer expects
    return wav, _estimate_timings(text, length), length


def make_voiceover(scene_texts: list[str], work: Path) -> tuple[Path, list[float], list[dict]]:
    """Returns (narration.wav, duration of each scene, all words with absolute timings).
    TTS_ENGINE=auto (default) uses Microsoft's voice and switches the whole video to Piper if
    that service fails; =edge or =piper forces one."""
    scenes = None
    if TTS_ENGINE in ("auto", "edge"):
        try:
            scenes = [_scene_edge(text, i, work) for i, text in enumerate(scene_texts)]
        except edge_tts.exceptions.EdgeTTSException as exc:
            if TTS_ENGINE == "edge":
                raise
            print(f"  Microsoft voice unavailable ({type(exc).__name__}); using offline Piper voice")
    if scenes is None:
        voice = _piper_voice()
        scenes = [_scene_piper(voice, text, i, work) for i, text in enumerate(scene_texts)]

    durations, all_words, wavs = [], [], []
    t = 0.0
    for wav, words, length in scenes:
        length += GAP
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
