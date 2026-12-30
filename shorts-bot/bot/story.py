"""Story series: pre-written multi-character episodes, animated as a cartoon with one voice
per character and on-screen graphics (title card, speaker name tags, captions, progress bar,
next-part card).

A series lives in series/<slug>/: series.json (title, hashtags, characters with voices and
colours) and part01.json, part02.json, ... (title, description, scenes of dialogue lines).
"""
import json
import wave
from pathlib import Path

import edge_tts
from pydantic import BaseModel

from . import animate, voice
from .captions import _chunks, _ts
from .config import HEIGHT, ROOT, TTS_ENGINE, WIDTH

SERIES_DIR = ROOT / "series"
TITLE_HOLD = 1.8   # seconds of title card before the first line
LINE_GAP = 0.12    # pause between lines (short, so the dialogue moves fast)
END_HOLD = 2.5     # seconds of end card after the last line
CAP_TOP = 470      # captions hang from here (pixels from the top), above the characters
RATE = 44100


class Line(BaseModel):
    speaker: str
    text: str


class StoryScene(BaseModel):
    location: str = "living"   # kitchen, living, garage, bedroom, field, bank, house, street, phone
    time: str = "day"          # day, morning, evening, sunset, night
    cast: list[str] = []       # characters on screen, left to right
    sign: str | None = None    # shop sign / yard sign text ("boxes" in the living room: moving boxes)
    lines: list[Line]


class Part(BaseModel):
    part: int
    rate: str | None = None              # overrides the series voice speed for this part
    hashtags: list[str] = []             # added to the series hashtags
    piper_length_scale: float | None = None
    title: str
    description: str
    scenes: list[StoryScene]


class Character(BaseModel):
    voice: str
    piper: str
    color: str = "#FFFFFF"
    look: dict = {}            # how the cartoon is drawn (see bot/cartoon.py)


class Series(BaseModel):
    title: str
    hashtags: list[str] = []
    episodic: bool = False               # stand-alone episodes ("EPISODE 2") instead of a story in parts
    rate: str | None = None              # voice speed, e.g. "+25%"
    piper_length_scale: float | None = None
    characters: dict[str, Character]


def load(slug: str) -> tuple[Series, list[Path]]:
    folder = SERIES_DIR / slug
    if not folder.is_dir():
        raise SystemExit(f"No series folder {folder}")
    series = Series.model_validate_json((folder / "series.json").read_text(encoding="utf-8"))
    return series, sorted(folder.glob("part*.json"))


def load_part(path: Path) -> Part:
    return Part.model_validate_json(path.read_text(encoding="utf-8"))


# --- audio --------------------------------------------------------------------------------

def _voice_lines(series: Series, lines: list[Line], work: Path, rate: str | None = None,
                 length_scale: float | None = None) -> list[tuple[Path, list[dict], float]]:
    """One clip per line in the speaker's voice. If Microsoft's service fails for any line,
    every line is redone with the offline Piper voices so the cast stays consistent."""
    for name in {l.speaker for l in lines}:
        if name not in series.characters:
            raise SystemExit(f"Speaker {name!r} is not in series.json characters")
    if TTS_ENGINE in ("auto", "edge"):
        try:
            return [voice._scene_edge(l.text, i, work, series.characters[l.speaker].voice, rate=rate or series.rate)
                    for i, l in enumerate(lines)]
        except edge_tts.exceptions.EdgeTTSException as exc:
            if TTS_ENGINE == "edge":
                raise
            print(f"  Microsoft voices unavailable ({type(exc).__name__}); using offline Piper voices")
    return [voice._scene_piper(voice._piper_voice(series.characters[l.speaker].piper), l.text, i, work,
                               length_scale or series.piper_length_scale)
            for i, l in enumerate(lines)]


def _silence(seconds: float) -> bytes:
    return b"\x00\x00" * int(RATE * seconds)


# --- graphics (ASS subtitles: text, boxes and simple shapes drawn by ffmpeg) ---------------

def _ass_color(hex_rgb: str, alpha: str = "00") -> str:
    h = hex_rgb.lstrip("#")
    return f"&H{alpha}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def _ink_for(hex_rgb: str) -> str:
    """Black text on light tags, white on dark ones."""
    h = hex_rgb.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return "&H00111111" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "&H00FFFFFF"


def _esc(text: str) -> str:
    return text.replace("{", "(").replace("}", ")").replace("\\", "/")


def _rect(x1: int, y1: int, x2: int, y2: int) -> str:
    return f"m {x1} {y1} l {x2} {y1} {x2} {y2} {x1} {y2}"


HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {WIDTH}
PlayResY: {HEIGHT}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Shape,Arial,20,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Cap,Arial,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,8,70,70,{CAP_TOP},1
Style: Tag,Arial,54,&H00111111,&H00111111,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,2,0,3,14,0,2,0,0,0,1
Style: Head,Arial,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,3,0,3,12,0,7,0,0,0,1
Style: Big,Arial,118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,4,0,1,6,4,5,60,60,0,1
Style: Mid,Arial,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,6,0,1,4,2,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ev(layer: int, start: float, end: float, style: str, text: str) -> str:
    return f"Dialogue: {layer},{_ts(start)},{_ts(end)},{style},,0,0,0,,{text}\n"


def write_graphics(series: Series, part: Part, total_parts: int, next_title: str | None,
                   timed_lines: list[dict], total: float, path: Path) -> Path:
    ev = [HEADER]
    accent = "#FFD54F"

    # Darken the picture behind the title and end cards.
    ev.append(_ev(1, 0, TITLE_HOLD, "Shape",
                  r"{\pos(0,0)\1c&H000000&\1a&H50&\fad(0,400)\p1}" + _rect(0, 0, WIDTH, HEIGHT)))
    ev.append(_ev(1, total - END_HOLD, total, "Shape",
                  r"{\pos(0,0)\1c&H000000&\1a&H40&\fad(300,0)\p1}" + _rect(0, 0, WIDTH, HEIGHT)))

    # Progress bar along the top edge, filling over the length of the video.
    ms = int(total * 1000)
    ev.append(_ev(2, 0, total, "Shape",
                  r"{\pos(0,0)\1c&HFFFFFF&\1a&HA0&\p1}" + _rect(0, 0, WIDTH, 14)))
    ev.append(_ev(3, 0, total, "Shape",
                  rf"{{\pos(0,0)\1c{_ass_color(accent)}\fscx0\t(0,{ms},\fscx100)\p1}}" + _rect(0, 0, WIDTH, 14)))

    # Series badge, top left, after the title card.
    unit = f"EPISODE {part.part}" if series.episodic else f"PART {part.part}/{total_parts}"
    badge = f"{series.title.upper()}  ·  {unit}"
    ev.append(_ev(4, TITLE_HOLD, total - END_HOLD, "Head",
                  rf"{{\pos(56,70)\fad(300,0)\3c{_ass_color('#000000')}\4a&HFF&}}{_esc(badge)}"))

    # Title card.
    t_end = TITLE_HOLD
    card = f"EPISODE {part.part}" if series.episodic else f"PART {part.part} OF {total_parts}"
    ev.append(_ev(5, 0, t_end, "Big",
                  rf"{{\pos(540,640)\fad(200,300)\fscx70\fscy70\t(0,350,\fscx100\fscy100)}}{_esc(series.title.upper())}"))
    ev.append(_ev(5, 0.25, t_end, "Mid",
                  rf"{{\pos(540,795)\fad(200,300)\1c{_ass_color(accent)}}}{card}"))
    ev.append(_ev(5, 0.45, t_end, "Mid",
                  rf"{{\pos(540,885)\fad(250,300)}}“{_esc(part.title)}”"))

    # Speaker tags and captions.
    for item in timed_lines:
        name, words = item["speaker"], item["words"]
        char = series.characters[name]
        if not words:
            continue
        start, end = item["start"], item["end"]
        if name != "Narrator":
            tag = (rf"{{\an2\pos(540,{CAP_TOP - 22})\fad(120,120)"
                   rf"\3c{_ass_color(char.color)}\1c{_ink_for(char.color)}}}{_esc(name.upper())}")
            ev.append(_ev(6, start, end, "Tag", tag))
        groups = _chunks(words)
        for gi, g in enumerate(groups):
            g_start = g[0]["start"]
            g_end = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else end
            text = " ".join(w["text"].rstrip(",.;:") for w in g).upper()
            style = r"\i1" if name == "Narrator" else ""
            pop = r"{\fscx80\fscy80\t(0,80,\fscx100\fscy100)" + style + "}"
            ev.append(_ev(7, g_start, g_end, "Cap", pop + _esc(text)))

    # End card.
    e0 = total - END_HOLD
    if next_title:
        nxt = "NEXT EPISODE" if series.episodic else f"NEXT: PART {part.part + 1}"
        fs = 96 if len(next_title) <= 16 else 64
        ev.append(_ev(8, e0, total, "Mid", rf"{{\pos(540,640)\fad(250,0)\1c{_ass_color(accent)}}}{nxt}"))
        ev.append(_ev(8, e0 + 0.1, total, "Big", rf"{{\pos(540,770)\fad(250,0)\fs{fs}}}“{_esc(next_title.upper())}”"))
        ev.append(_ev(8, e0 + 0.3, total, "Mid", r"{\pos(540,910)\fad(250,0)\fs50}FOLLOW SO YOU DON'T MISS IT"))
    elif series.episodic:
        ev.append(_ev(8, e0, total, "Big", rf"{{\pos(540,700)\fad(250,0)}}{_esc(series.title.upper())}"))
        ev.append(_ev(8, e0 + 0.2, total, "Mid", rf"{{\pos(540,840)\fad(250,0)\1c{_ass_color(accent)}}}FOLLOW FOR MORE"))
    else:
        ev.append(_ev(8, e0, total, "Big", r"{\pos(540,700)\fad(250,0)}THE END"))
        ev.append(_ev(8, e0 + 0.2, total, "Mid", rf"{{\pos(540,840)\fad(250,0)\1c{_ass_color(accent)}}}{_esc(series.title.upper())}"))

    path.write_text("".join(ev), encoding="utf-8")
    return path


# --- putting a part together --------------------------------------------------------------

def make_part(slug: str, part_path: Path, work: Path, out_path: Path) -> dict:
    series, all_parts = load(slug)
    part = load_part(part_path)
    idx = all_parts.index(part_path)
    next_title = load_part(all_parts[idx + 1]).title if idx + 1 < len(all_parts) else None

    flat = [(si, l) for si, sc in enumerate(part.scenes) for l in sc.lines]
    print(f"Voices ({len(flat)} lines)...")
    clips = _voice_lines(series, [l for _, l in flat], work, part.rate, part.piper_length_scale)

    # Lay the lines out on one timeline: title card, line, gap, line, ..., end card.
    timed, wav_frames, scene_len = [], [], [0.0] * len(part.scenes)
    t = TITLE_HOLD
    wav_frames.append(_silence(TITLE_HOLD))
    scene_len[0] += TITLE_HOLD
    for (si, line), (wav_path, words, length) in zip(flat, clips):
        with wave.open(str(wav_path)) as w:
            wav_frames.append(w.readframes(w.getnframes()))
        wav_frames.append(_silence(LINE_GAP))
        timed.append({"speaker": line.speaker, "start": t, "end": t + length,
                      "words": [{**w, "start": w["start"] + t, "end": w["end"] + t} for w in words]})
        t += length + LINE_GAP
        scene_len[si] += length + LINE_GAP
    wav_frames.append(_silence(END_HOLD))
    scene_len[-1] += END_HOLD
    total = t + END_HOLD
    print(f"  {total:.1f}s total")

    narration = work / "narration.wav"
    with wave.open(str(narration), "wb") as dst:
        dst.setnchannels(1)
        dst.setsampwidth(2)
        dst.setframerate(RATE)
        for frames in wav_frames:
            dst.writeframes(frames)

    print("Animating + render...")
    bounds, t0 = [], 0.0
    for si, length in enumerate(scene_len):
        sc = part.scenes[si]
        bounds.append({"start": t0, "end": t0 + length, "location": sc.location, "time": sc.time,
                       "sign": sc.sign, "cast": sc.cast})
        t0 += length
    looks = {n: c.look for n, c in series.characters.items() if c.look}
    ass = write_graphics(series, part, len(all_parts), next_title, timed, total, work / "captions.ass")
    animate.render_video(bounds, timed, looks, narration, ass, total, out_path, work)

    title = (f"{part.title} | {series.title}" if series.episodic
             else f"{series.title} · Part {part.part}: {part.title}")
    tags = list(dict.fromkeys(t.lstrip("#") for t in part.hashtags + series.hashtags))
    return {"title": title, "description": part.description, "tags": tags,
            "part": part.part, "path": out_path}
