"""Make one Short end to end:  prompt -> Claude script -> footage -> voice -> captions -> render -> upload.

    python run.py                     next prompt from prompts.txt, render and upload
    python run.py --no-upload         render only (saved in output/)
    python run.py --prompt "..."      one-off idea instead of prompts.txt
    python run.py --script file.json  skip the API call and use a script that's already written
    python run.py --task-file task.md write instructions so Claude Code (no API key) can write the script
    python run.py --platforms youtube,instagram,tiktok   choose where to post
    python run.py --auth-youtube | --auth-instagram | --auth-tiktok   one-time sign-ins
"""
import argparse
import importlib
import os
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
    ap.add_argument("--platforms", default=os.getenv("PLATFORMS", "youtube"),
                    help="comma-separated: youtube,instagram,tiktok (default: PLATFORMS in .env)")
    ap.add_argument("--auth-youtube", action="store_true")
    ap.add_argument("--auth-instagram", action="store_true")
    ap.add_argument("--auth-tiktok", action="store_true")
    ap.add_argument("--keep-work", action="store_true", help="keep intermediate files")
    ap.add_argument("--task-file", type=Path,
                    help="write instructions for Claude Code to produce the script, then stop")
    ap.add_argument("--task-output", default="script.json",
                    help="where --task-file tells Claude to save the script")
    args = ap.parse_args()

    for flag, module in (("auth_youtube", "youtube"), ("auth_instagram", "instagram"),
                         ("auth_tiktok", "tiktok")):
        if getattr(args, flag):
            importlib.import_module(f"bot.{module}").authorize()
            return

    platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]
    unknown = set(platforms) - {"youtube", "instagram", "tiktok"}
    if unknown:
        raise SystemExit(f"Unknown platform(s): {', '.join(unknown)}")

    prompt = args.prompt or prompts.next_prompt()
    if args.task_file:
        args.task_file.write_text(script.task_brief(prompt, args.task_output), encoding="utf-8")
        print(f"Wrote Claude's task for {prompt!r} to {args.task_file}")
        return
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
                   f"\n\nFootage: {unique_credits}. Voice: AI narration.")

    if not args.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    if args.no_upload:
        return

    # Instagram and TikTok show no separate title, so it leads the caption.
    caption = f"{vs.title}\n\n{vs.description}\n\n" + " ".join(f"#{t}" for t in tags)
    results, failed = {}, []
    for platform in platforms:
        print(f"Uploading to {platform}...")
        try:
            if platform == "youtube":
                from bot import youtube
                vid = youtube.upload(out, vs.title, description, tags)
                print(f"  https://youtube.com/shorts/{vid}")
            elif platform == "instagram":
                from bot import instagram
                vid = instagram.upload(out, caption)
                print(f"  posted, media id {vid}")
            elif platform == "tiktok":
                from bot import tiktok
                vid = tiktok.upload(out, caption)
                if tiktok.MODE == "direct":
                    print(f"  posted, publish id {vid}")
                else:
                    print("  sent to your TikTok inbox; open TikTok to post it. Caption to paste:")
                    print("  " + caption.replace("\n", " "))
            results[platform] = vid
        except Exception as exc:  # one platform failing shouldn't stop the others
            print(f"  FAILED: {exc}")
            failed.append(platform)

    # Record once anything went out, so the prompt isn't reused (render-only and --prompt runs aren't recorded).
    if results and not args.prompt:
        prompts.record(prompt, vs.title, out.name, results)
    if failed:
        sys.exit(f"Upload failed for: {', '.join(failed)}")


if __name__ == "__main__":
    main()
