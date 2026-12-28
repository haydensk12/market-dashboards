"""Animate cartoon scenes frame by frame and encode them with the voice track and graphics.

Per frame: the background pans slowly; each character on screen breathes, blinks and looks at
whoever is talking; the speaker steps forward a little and their mouth follows the loudness of
their voice (lip-sync from the audio itself).
"""
import math
import random
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image

from . import cartoon as C
from .config import FPS, ffmpeg_exe
from .render import final_args

LAYOUT = {1: (1.12, [540]), 2: (0.95, [290, 790]), 3: (0.8, [200, 540, 880]),
          4: (0.68, [150, 410, 670, 930])}
PHONE = (0.88, [270, 810])
BOTTOM = 1960           # character canvases sit with their bottom edge just below the frame
ENTER = 0.32            # seconds to slide in at the start of a scene
BLINK = 0.16


class Sprites:
    def __init__(self, looks: dict):
        self.looks, self._raw, self._scaled = looks, {}, {}

    def _get(self, key):
        if key not in self._raw:
            name, kind, *state = key
            look = self.looks[name]
            self._raw[key] = C.draw_body(look) if kind == "body" else C.draw_head(look, *state)
        return self._raw[key]

    def get(self, key, scale):
        k = (key, round(scale, 3))
        if k not in self._scaled:
            raw = self._get(key)
            self._scaled[k] = raw.resize((max(1, int(raw.width * scale)), max(1, int(raw.height * scale))),
                                         Image.LANCZOS)
        return self._scaled[k]


def _loudness(wav_path: Path, n_frames: int) -> np.ndarray:
    with wave.open(str(wav_path)) as w:
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    hop = sr / FPS
    env = np.zeros(n_frames)
    for f in range(n_frames):
        seg = data[int(f * hop):int((f + 1) * hop)]
        if len(seg):
            env[f] = math.sqrt(float(np.mean(seg * seg)))
    return env


def _blinks(name: str, total: float) -> list[float]:
    rnd = random.Random(name)
    t, out = rnd.uniform(0.5, 2.5), []
    while t < total:
        out.append(t)
        t += rnd.uniform(2.2, 4.8)
    return out


def render_video(scenes: list[dict], lines: list[dict], looks: dict, narration: Path,
                 captions: Path, total: float, out_path: Path, work: Path) -> Path:
    """scenes: [{start, end, location, time, sign, cast}], lines: [{speaker, start, end}]."""
    n = int(math.ceil(total * FPS))
    env = _loudness(narration, n)
    speaker = [None] * n
    mouth = np.zeros(n, dtype=int)
    for ln in lines:
        f0, f1 = int(ln["start"] * FPS), min(n, int(math.ceil(ln["end"] * FPS)))
        if f1 <= f0:
            continue
        ref = np.percentile(env[f0:f1], 90) + 1e-6
        for f in range(f0, f1):
            speaker[f] = ln["speaker"]
            lv = env[f] / ref
            mouth[f] = 0 if lv < 0.15 else 1 if lv < 0.4 else 2 if lv < 0.65 else 3 if lv < 0.9 else 4

    sprites = Sprites(looks)
    blinks = {name: _blinks(name, total) for name in looks}
    phase = {name: random.Random(name + "b").uniform(0, 6.28) for name in looks}
    backgrounds = {}

    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", *final_args(
        ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{C.FW}x{C.FH}", "-r", str(FPS), "-i", "-"],
        narration, captions, out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=work)

    si, amount = -1, {}
    try:
        for f in range(n):
            t = f / FPS
            while si + 1 < len(scenes) and t >= scenes[si + 1]["start"]:
                si += 1
                amount = {}
            sc = scenes[max(si, 0)]
            key = (sc["location"], sc["time"], sc.get("sign"))
            if key not in backgrounds:
                backgrounds[key] = C.draw_location(*key)
            bg = backgrounds[key]
            u = min(1.0, max(0.0, (t - sc["start"]) / max(sc["end"] - sc["start"], 0.1)))
            u = u if si % 2 == 0 else 1 - u
            x = int((bg.width - C.FW) * u)
            y = (bg.height - C.FH) // 2
            frame = bg.crop((x, y, x + C.FW, y + C.FH))

            cast = [c for c in sc["cast"] if c in looks]
            scale, xs = PHONE if sc["location"] == "phone" else LAYOUT.get(len(cast), LAYOUT[4])
            pos = dict(zip(cast, xs))
            spk = speaker[f]
            order = sorted(cast, key=lambda c: c == spk)
            for name in order:
                talking = name == spk
                a = amount.get(name, 0.0)
                a += ((1.0 if talking else 0.0) - a) * 0.35
                amount[name] = a
                s = scale * (1 + 0.05 * round(a * 2) / 2)

                eyes = "open"
                for b in blinks[name]:
                    if b <= t < b + BLINK:
                        ph = (t - b) / BLINK
                        eyes = "closed" if 0.33 <= ph < 0.66 else "half"
                        break
                    if b > t:
                        break
                gaze = "C"
                if spk in pos and spk != name:
                    gaze = "L" if pos[spk] < pos[name] else "R"
                m = int(mouth[f]) if talking else 0

                idx = cast.index(name)
                p = min(1.0, max(0.0, (t - sc["start"] - idx * 0.07) / ENTER))
                dy = 160 * (1 - (1 - (1 - p) ** 3))
                breathe = 4 * math.sin(2 * math.pi * t / 3.4 + phase[name])
                body = sprites.get((name, "body"), s)
                head = sprites.get((name, "head", eyes, gaze, m), s)
                x0 = int(pos[name] - body.width / 2)
                y0 = int(BOTTOM - body.height + dy + breathe)
                frame.paste(body, (x0, y0), body)
                frame.paste(head, (x0, int(y0 + C.HY0 * s - m * 2 - breathe * 0.5)), head)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0:
        raise RuntimeError(f"ffmpeg failed while encoding the animation (exit {code})")
    return out_path
