"""Make one Short end to end:  prompt -> Claude script -> footage -> voice -> captions -> render -> upload.

    python run.py                     next prompt from prompts.txt, render and upload
    python run.py --no-upload         render only (saved in output/)
    python run.py --prompt "..."      one-off idea instead of prompts.txt
    python run.py --script file.json  skip the API call and use a script that's already written
    python run.py --auth-youtube      one-time YouTube sign-in
"""
import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bot import captions, footage, prompts, render, script, voice  # noqa: E402
from bot.config import OUTPUT_DIR  # noqa: E402


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt")
    ap.add_argument("--script", type=Path)
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--auth-youtube", action="store_true")
    ap.add_argument("--keep-work", action="store_true", help="keep intermediate files")
    args = ap.parse_args()

    if args.auth_youtube:
        from bot import youtube
        youtube.authorize()
        return

    prompt = args.prompt or prompts.next_prompt()
    print(f"Prompt: {prompt}")

    vs = script.load_script(args.script) if args.script else script.write_script(prompt)
    print(f"Title:  {vs.title}  ({len(vs.scenes)} scenes)")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{slugify(vs.title)}"
    OUTPUT_DIR.mkdir(exist_ok=True)
    work = OUTPUT_DIR / f"{name}-work"
    work.mkdir()
    (work / "script.json").write_text(vs.model_dump_json(indent=2), encoding="utf-8")

    print("Voiceover...")
    narration, durations, words = voice.make_voiceover([s.narration for s in vs.scenes], work)
    print(f"  {sum(durations):.1f}s total")

    print("Footage...")
    used, clips, credits = set(), [], []
    for i, (scene, dur) in enumerate(zip(vs.scenes, durations)):
        got = footage.fetch_clip(scene.footage_queries, dur, used, work / f"clip_{i}.mp4")
        clips.append(got["path"])
        credits.append(got["credit"])
        print(f"  scene {i + 1}: {scene.footage_queries[0]!r} by {got['credit']}")

    print("Captions + render...")
    cap = captions.write_captions(words, sum(durations), work / "captions.ass")
    out = render.render(clips, durations, narration, cap, OUTPUT_DIR / f"{name}.mp4", work)
    print(f"  saved {out}")

    tags = [t.lstrip("#").replace(" ", "") for t in vs.hashtags]
    unique_credits = ", ".join(dict.fromkeys(credits))
    description = (f"{vs.description}\n\n" + " ".join(f"#{t}" for t in tags) + " #Shorts"
                   f"\n\nFootage: Pexels ({unique_credits}). Voice: AI narration.")

    youtube_id = None
    if not args.no_upload:
        from bot import youtube
        print("Uploading to YouTube...")
        youtube_id = youtube.upload(out, vs.title, description, tags)
        print(f"  https://youtube.com/shorts/{youtube_id}")

    if not args.keep_work:
        shutil.rmtree(work, ignore_errors=True)

    # A render-only run isn't recorded, so the prompt stays queued for the real post.
    if not args.no_upload and not args.prompt:
        prompts.record(prompt, vs.title, out.name, youtube_id)


if __name__ == "__main__":
    main()
