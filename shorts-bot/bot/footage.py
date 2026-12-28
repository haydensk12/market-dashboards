"""Download free, commercially usable clips from Pixabay and/or Pexels.

Whichever services have a key set are used; Pixabay is tried first. Clips are cropped
to vertical later, so landscape footage is fine as long as it's high resolution.
"""
import hashlib
import json
import time
from pathlib import Path

import requests

from .config import HEIGHT, OUTPUT_DIR, PEXELS_API_KEY, PIXABAY_API_KEY

CACHE_DIR = OUTPUT_DIR / ".search-cache"  # Pixabay asks for search results to be cached 24 h
MAX_DOWNLOAD = 150 * 1024 * 1024


def _cached_get(url: str, params: dict, headers: dict | None = None) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(json.dumps([url, {k: v for k, v in params.items() if k != "key"}],
                                    sort_keys=True).encode()).hexdigest()[:24]
    path = CACHE_DIR / f"{key}.json"
    if path.exists() and time.time() - path.stat().st_mtime < 24 * 3600:
        return json.loads(path.read_text(encoding="utf-8"))
    resp = requests.get(url, params=params, headers=headers or {}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


def _pixabay(query: str) -> list[dict]:
    data = _cached_get("https://pixabay.com/api/videos/", {
        "key": PIXABAY_API_KEY, "q": query[:100], "safesearch": "true", "per_page": 30})
    out = []
    for hit in data.get("hits", []):
        files = [v for v in hit.get("videos", {}).values()
                 if v.get("url") and v.get("width") and v.get("height")]
        if not files:
            continue
        portrait = any(f["height"] > f["width"] for f in files)
        out.append({"id": f"pixabay-{hit['id']}", "duration": hit.get("duration", 0),
                    "portrait": portrait, "files": files,
                    "credit": f"{hit.get('user', 'unknown')} on Pixabay", "url": hit.get("pageURL")})
    return out


def _pexels(query: str) -> list[dict]:
    data = _cached_get("https://api.pexels.com/videos/search",
                       {"query": query, "orientation": "portrait", "per_page": 20},
                       headers={"Authorization": PEXELS_API_KEY})
    out = []
    for v in data.get("videos", []):
        files = [{"url": f["link"], "width": f["width"], "height": f["height"], "size": 0}
                 for f in v.get("video_files", [])
                 if f.get("file_type") == "video/mp4" and f.get("width") and f.get("height")]
        if files:
            out.append({"id": f"pexels-{v['id']}", "duration": v.get("duration", 0),
                        "portrait": True, "files": files,
                        "credit": f"{v['user']['name']} on Pexels", "url": v["url"]})
    return out


def _vertical_sharpness(f: dict) -> float:
    """How many source pixels end up per output pixel after cropping to 9:16 (>= 1 is sharp)."""
    crop_h = min(f["height"], f["width"] * 16 / 9)
    return crop_h / HEIGHT


def _pick_file(files: list[dict]) -> dict:
    ok = [f for f in files if not f.get("size") or f["size"] <= MAX_DOWNLOAD]
    sharp = [f for f in ok if _vertical_sharpness(f) >= 1]
    if sharp:  # the smallest file that is still sharp
        return min(sharp, key=lambda f: f["width"] * f["height"])
    return max(ok or files, key=_vertical_sharpness)


def _sources():
    sources = []
    if PIXABAY_API_KEY:
        sources.append(_pixabay)
    if PEXELS_API_KEY:
        sources.append(_pexels)
    if not sources:
        raise SystemExit("Set PIXABAY_API_KEY (free at https://pixabay.com/api/docs/) "
                         "or PEXELS_API_KEY in .env.")
    return sources


def fetch_clip(queries: list[str], min_seconds: float, used_ids: set[str],
               dest: Path) -> dict:
    """Try each query in turn; return {'path', 'credit', 'url'} for the first good clip."""
    for query in queries:
        candidates = []
        for source in _sources():
            try:
                candidates += [c for c in source(query) if c["id"] not in used_ids]
            except requests.RequestException as exc:
                print(f"  ({source.__name__.strip('_')} search failed: {exc})")
        # Prefer vertical originals, then clips long enough to cover the scene, then sharpness.
        # sort() is stable, so each service's relevance order breaks ties.
        candidates.sort(key=lambda c: (not c["portrait"], c["duration"] < min_seconds,
                                       -min(1.0, max(map(_vertical_sharpness, c["files"])))))
        for c in candidates:
            f = _pick_file(c["files"])
            with requests.get(f["url"], stream=True, timeout=180) as r:
                r.raise_for_status()
                with open(dest, "wb") as out:
                    for chunk in r.iter_content(1 << 20):
                        out.write(chunk)
            used_ids.add(c["id"])
            return {"path": dest, "credit": c["credit"], "url": c["url"]}
    raise RuntimeError(f"No usable footage for any of: {queries}")
