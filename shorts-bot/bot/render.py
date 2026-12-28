"""Cut each clip to its scene length, join them, add voice (+ optional music) and burn in captions."""
import random
import subprocess
from pathlib import Path

from .config import FPS, HEIGHT, MUSIC_DIR, WIDTH, ffmpeg_exe

VF = (f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
      f"crop={WIDTH}:{HEIGHT},fps={FPS},setsar=1")


def _run(args: list[str], cwd: Path) -> None:
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", *args], cwd=cwd, check=True)


def render(clips: list[Path], durations: list[float], narration: Path,
           captions: Path, out_path: Path, work: Path) -> Path:
    parts = []
    for i, (clip, dur) in enumerate(zip(clips, durations)):
        part = work / f"part_{i}.mp4"
        # -stream_loop -1 repeats a clip that is shorter than its scene.
        _run(["-stream_loop", "-1", "-i", str(clip), "-t", f"{dur:.3f}", "-vf", VF, "-an",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
              part.name], cwd=work)
        parts.append(part)

    (work / "parts.txt").write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")

    _run(final_args(["-f", "concat", "-safe", "0", "-i", "parts.txt"], narration, captions, out_path), cwd=work)
    return out_path


def final_args(video_input: list[str], narration: Path, captions: Path, out_path: Path) -> list[str]:
    """ffmpeg arguments: video input + narration (+ a random track from music/) + burned-in captions."""
    music = sorted(MUSIC_DIR.glob("*.mp3")) if MUSIC_DIR.exists() else []
    inputs = [*video_input, "-i", narration.name]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(random.choice(music))]
        audio = ["-filter_complex",
                 "[2:a]volume=0.10[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                 "-map", "0:v", "-map", "[a]"]
    else:
        audio = ["-map", "0:v", "-map", "1:a"]
    # Captions path is relative to cwd, which avoids ffmpeg filter escaping issues on Windows.
    return [*inputs, *audio, "-vf", f"ass={captions.name}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            str(out_path.resolve())]
