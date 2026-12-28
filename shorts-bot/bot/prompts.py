"""Choose the next prompt from prompts.txt and record what has been made."""
import json
from datetime import datetime, timezone

from .config import HISTORY_FILE, PROMPTS_FILE


def load_prompts() -> list[str]:
    lines = PROMPTS_FILE.read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]


def load_history() -> list[dict]:
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return []


def next_prompt() -> str:
    prompts = load_prompts()
    if not prompts:
        raise SystemExit("prompts.txt has no prompts in it.")
    history = load_history()
    last_used = {}
    for i, entry in enumerate(history):
        last_used[entry["prompt"]] = i
    unused = [p for p in prompts if p not in last_used]
    if unused:
        return unused[0]
    return min(prompts, key=lambda p: last_used[p])


def record(prompt: str, title: str, video_path: str, posted: dict[str, str]) -> None:
    history = load_history()
    history.append({
        "prompt": prompt,
        "title": title,
        "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "video": video_path,
        "posted": posted,  # platform -> video / media / publish id
    })
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")
