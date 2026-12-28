"""Make one Short end to end:  prompt -> Claude script -> footage -> voice -> captions -> render -> upload.

    python run.py                     next prompt from prompts.txt, render and upload
    python run.py --no-upload         render only (saved in output/)
    python run.py --prompt "..."      one-off idea instead of prompts.txt
    python run.py --script file.json  skip the API call and use a script that's already written
    python run.py --task-file task.md write instructions so Claude Code (no API key) can write the script
    python run.py --series the-other-son   next unposted part of a story series (series/NAME/)
    python run.py --series the-other-son --part 3 --no-upload   render one part to check it
    python run.py --clip my-video.mp4 --count 3   cut a long video you own into vertical clips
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
    ap.add_argument("--series", help="post the next part of series/NAME instead of a prompt")
    ap.add_argument("--part", type=int, help="with --series: make this part number")
    ap.add_argument("--clip", type=Path, help="long video file (yours, CC-licensed, or with permission) to cut into clips")
    ap.add_argument("--count", type=int, default=1, help="with --clip: how many clips to make")
    ap.add_argument("--credit", help="with --clip: credit line for a Creative Commons video, e.g. 'Video: Jane Doe (CC BY)'")
    ap.add_argument("--highlights", type=Path, help="with --clip: moments already picked (JSON), skips the API call")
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

    if args.series:
        return make_series_part(args, platforms)
    if args.clip:
        return make_clips(args, platforms)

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

    results = upload_all(platforms, out, vs.title, vs.description, description, tags)
    # Record once anything went out, so the prompt isn't reused (render-only and --prompt runs aren't recorded).
    if results and not args.prompt:
        prompts.record(prompt, vs.title, out.name, results)
    finish(platforms, results)


def make_series_part(args, platforms: list[str]) -> None:
    from bot import story
    _, parts = story.load(args.series)
    keys = {e["prompt"] for e in prompts.load_history()}
    if args.part:
        chosen = [p for p in parts if story.load_part(p).part == args.part]
        if not chosen:
            raise SystemExit(f"No part {args.part} in series {args.series}")
        part_path = chosen[0]
    else:
        todo = [p for p in parts if f"series:{args.series}:{p.stem}" not in keys]
        if not todo:
            raise SystemExit(f"Every part of {args.series} has been posted.")
        part_path = todo[0]
    key = f"series:{args.series}:{part_path.stem}"
    print(f"Series: {args.series} / {part_path.stem}")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{args.series}-{part_path.stem}"
    OUTPUT_DIR.mkdir(exist_ok=True)
    work = OUTPUT_DIR / f"{name}-work"
    work.mkdir()
    meta = story.make_part(args.series, part_path, work, OUTPUT_DIR / f"{name}.mp4")
    out = meta["path"]
    print(f"  saved {out}")
    if not args.keep_work:
        shutil.rmtree(work, ignore_errors=True)
    if args.no_upload:
        return

    tags = meta["tags"]
    description = (f"{meta['description']}\n\n" + " ".join(f"#{t}" for t in tags) + " #Shorts"
                   f"\n\nFootage: {', '.join(meta['credits'])}. Voices: AI. Fictional story.")
    results = upload_all(platforms, out, meta["title"], meta["description"], description, tags)
    if results:
        prompts.record(key, meta["title"], out.name, results)
    finish(platforms, results)


def make_clips(args, platforms: list[str]) -> None:
    from bot import clips
    if not args.clip.is_file():
        raise SystemExit(f"No such video file: {args.clip}")
    print(f"Clip mode: {args.clip.name}")
    t = clips.transcribe(args.clip)
    print(f"  {t['duration']:.0f}s of video, {len(t['segments'])} transcript segments")
    if args.task_file:
        out_json = args.task_output if args.task_output != "script.json" else "highlights.json"
        args.task_file.write_text(clips.task_brief(t, args.count, out_json), encoding="utf-8")
        print(f"Wrote Claude's task to {args.task_file} (answer goes in {out_json})")
        return
    picks = clips.load_highlights(args.highlights) if args.highlights else clips.pick_highlights(t, args.count)

    OUTPUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    all_results, failed = {}, False
    for i, h in enumerate(picks.clips[:args.count], 1):
        name = f"{stamp}-clip{i}-{slugify(h.title)}"
        work = OUTPUT_DIR / f"{name}-work"
        work.mkdir()
        print(f"Clip {i}: {h.start:.0f}-{h.end:.0f}s  {h.title}")
        out = clips.render_clip(args.clip, t, h, OUTPUT_DIR / f"{name}.mp4", work)
        print(f"  saved {out}")
        if not args.keep_work:
            shutil.rmtree(work, ignore_errors=True)
        if args.no_upload:
            continue
        tags = [x.lstrip("#").replace(" ", "") for x in h.hashtags]
        credit = f"\n\n{args.credit}" if args.credit else ""
        description = f"{h.description}\n\n" + " ".join(f"#{x}" for x in tags) + " #Shorts" + credit
        results = upload_all(platforms, out, h.title, h.description + credit, description, tags)
        if results:
            prompts.record(f"clip:{args.clip.name}:{h.start:.0f}", h.title, out.name, results)
        failed |= len(results) < len(platforms)
    if failed:
        sys.exit("Some uploads failed (see above).")


def upload_all(platforms, out, title, short_desc, description, tags) -> dict:
    # Instagram and TikTok show no separate title, so it leads the caption.
    caption = f"{title}\n\n{short_desc}\n\n" + " ".join(f"#{t}" for t in tags)
    results = {}
    for platform in platforms:
        print(f"Uploading to {platform}...")
        try:
            if platform == "youtube":
                from bot import youtube
                vid = youtube.upload(out, title, description, tags)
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
    return results


def finish(platforms: list[str], results: dict) -> None:
    failed = [p for p in platforms if p not in results]
    if failed:
        sys.exit(f"Upload failed for: {', '.join(failed)}")


if __name__ == "__main__":
    main()
