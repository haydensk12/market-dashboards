"""Download free, commercially usable vertical clips from the Pexels API."""
from pathlib import Path

import requests

from .config import HEIGHT, PEXELS_API_KEY

SEARCH_URL = "https://api.pexels.com/videos/search"


def _search(query: str) -> list[dict]:
    resp = requests.get(
        SEARCH_URL,
        headers={"Authorization": PEXELS_API_KEY},
        params={"query": query, "orientation": "portrait", "per_page": 20},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("videos", [])


def _best_file(video: dict) -> dict | None:
    files = [f for f in video.get("video_files", [])
             if f.get("file_type") == "video/mp4" and f.get("height") and f.get("width")
             and f["height"] >= f["width"]]
    if not files:
        return None
    # Closest to 1920 tall without going far beyond it (keeps downloads small).
    return min(files, key=lambda f: abs(f["height"] - HEIGHT))


def fetch_clip(queries: list[str], min_seconds: float, used_ids: set[int],
               dest: Path) -> dict:
    """Try each query in turn; return {'path', 'credit', 'url'} for the first good clip."""
    if not PEXELS_API_KEY:
        raise SystemExit("PEXELS_API_KEY is not set. Get a free key at https://www.pexels.com/api/")
    for query in queries:
        videos = [v for v in _search(query) if v["id"] not in used_ids]
        # Prefer clips long enough to cover the scene; otherwise the renderer loops them.
        # sort() is stable, so Pexels' relevance order is kept within each group.
        videos.sort(key=lambda v: v.get("duration", 0) < min_seconds)
        for video in videos:
            f = _best_file(video)
            if not f:
                continue
            with requests.get(f["link"], stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(dest, "wb") as out:
                    for chunk in r.iter_content(1 << 20):
                        out.write(chunk)
            used_ids.add(video["id"])
            return {"path": dest, "credit": video["user"]["name"], "url": video["url"]}
    raise RuntimeError(f"No usable Pexels footage for any of: {queries}")
