"""Turn word timings into big, centered, short-form style captions (an .ass subtitle file)."""
from pathlib import Path

from .config import HEIGHT, WIDTH

MAX_WORDS = 3

HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {WIDTH}
PlayResY: {HEIGHT}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,2,80,80,620,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ts(seconds: float) -> str:
    cs = int(round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _chunks(words: list[dict]) -> list[list[dict]]:
    groups, cur = [], []
    for w in words:
        cur.append(w)
        ends_clause = w["text"].rstrip("\"')")[-1:] in ".,!?;:" or w.get("scene_end")
        if len(cur) >= MAX_WORDS or ends_clause:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def write_captions(words: list[dict], total: float, path: Path) -> Path:
    groups = _chunks(words)
    lines = [HEADER]
    for i, g in enumerate(groups):
        start = g[0]["start"]
        # Hold each caption until the next one starts (or a moment after its last word).
        nxt = groups[i + 1][0]["start"] if i + 1 < len(groups) else total
        end = min(nxt, g[-1]["end"] + 0.6)
        # Punctuation decides where captions break, but only ? and ! are shown.
        text = " ".join(w["text"].rstrip(",.;:") for w in g).upper().replace("{", "(").replace("}", ")")
        # Quick pop-in: start at 80% scale and grow to 100% over 80 ms.
        pop = r"{\fscx80\fscy80\t(0,80,\fscx100\fscy100)}"
        lines.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{pop}{text}\n")
    path.write_text("".join(lines), encoding="utf-8")
    return path
