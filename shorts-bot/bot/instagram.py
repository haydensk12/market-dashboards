"""Post Reels with Meta's Instagram Graph API (Facebook Login route).

This route is used because it is the one Meta documents for uploading a local file
(rupload.facebook.com), and because a Page access token made from a long-lived user
token does not expire, so scheduled runs keep working without re-logging in.
"""
import json
import subprocess
import os
import time
from pathlib import Path

import requests

from .config import SECRETS_DIR, ffmpeg_exe

GRAPH_VERSION = os.getenv("GRAPH_VERSION", "v27.0")
GRAPH = f"https://graph.facebook.com/{GRAPH_VERSION}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{GRAPH_VERSION}"
TOKEN_FILE = SECRETS_DIR / "instagram.json"


def _check(resp: requests.Response) -> dict:
    data = resp.json() if resp.content else {}
    if resp.status_code >= 400 or "error" in data:
        raise RuntimeError(f"Instagram API error {resp.status_code}: {data.get('error', data)}")
    return data


def _credentials() -> tuple[str, str]:
    user_id, token = os.getenv("INSTAGRAM_USER_ID"), os.getenv("INSTAGRAM_ACCESS_TOKEN")
    if not (user_id and token) and TOKEN_FILE.exists():
        saved = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
        user_id, token = saved["ig_user_id"], saved["access_token"]
    if not (user_id and token):
        raise SystemExit("No Instagram login. Run:  python run.py --auth-instagram")
    return user_id, token


def authorize() -> None:
    """Turn a short-lived token from Graph API Explorer into a non-expiring Page token."""
    app_id = os.getenv("META_APP_ID") or input("Meta App ID: ").strip()
    app_secret = os.getenv("META_APP_SECRET") or input("Meta App secret: ").strip()
    short = input("Paste the User access token from Graph API Explorer: ").strip()

    long_user = _check(requests.get(f"{GRAPH}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app_id,
        "client_secret": app_secret, "fb_exchange_token": short}, timeout=30))["access_token"]

    pages = _check(requests.get(f"{GRAPH}/me/accounts", params={
        "fields": "name,access_token,instagram_business_account{id,username}",
        "access_token": long_user}, timeout=30)).get("data", [])
    linked = [p for p in pages if p.get("instagram_business_account")]
    if not linked:
        raise SystemExit("None of your Facebook Pages has a linked Instagram professional account.")
    for i, p in enumerate(linked):
        print(f"  [{i}] Page '{p['name']}' -> @{p['instagram_business_account'].get('username')}")
    page = linked[int(input("Which one? ") or 0)] if len(linked) > 1 else linked[0]

    info = _check(requests.get(f"{GRAPH}/debug_token", params={
        "input_token": page["access_token"], "access_token": f"{app_id}|{app_secret}"},
        timeout=30)).get("data", {})
    expires = info.get("expires_at", 0)

    TOKEN_FILE.parent.mkdir(exist_ok=True)
    TOKEN_FILE.write_text(json.dumps({
        "ig_user_id": page["instagram_business_account"]["id"],
        "access_token": page["access_token"],
    }, indent=2), encoding="utf-8")
    print(f"Saved to {TOKEN_FILE}. Token expires: {'never' if not expires else time.ctime(expires)}")


def upload(video: Path, caption: str, attempts: int = 4) -> str:
    # Instagram's upload server sometimes rejects a good file ("ProcessingFailedError") and then
    # keeps rejecting those exact bytes. A repackaged copy (same video and sound, no re-encode)
    # goes through, so each retry sends a fresh copy.
    current = video
    for attempt in range(1, attempts + 1):
        try:
            return _upload_once(current, caption)
        except RuntimeError as exc:
            # Only the upload server's hiccups are worth retrying; a blocked app or a bad login isn't.
            if attempt == attempts or "OAuthException" in str(exc):
                raise
            print(f"  Instagram refused it ({exc}); retrying with a repackaged copy in {30 * 2 ** (attempt - 1)}s...")
            time.sleep(30 * 2 ** (attempt - 1))
            current = video.with_name(f"{video.stem}-ig{attempt}.mp4")
            subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(video), "-c", "copy",
                            "-metadata", f"comment=upload {attempt} {time.time():.0f}",
                            "-movflags", "+faststart", str(current)], check=True)


def _upload_once(video: Path, caption: str) -> str:
    user_id, token = _credentials()

    # 1. Create a Reels container that accepts a direct file upload.
    container = _check(requests.post(f"{GRAPH}/{user_id}/media", params={
        "media_type": "REELS", "upload_type": "resumable",
        "caption": caption[:2200], "access_token": token}, timeout=60))
    cid = container["id"]

    # 2. Send the file.
    size = video.stat().st_size
    with open(video, "rb") as f:
        # Without the octet-stream type the upload server answers "ProcessingFailedError".
        _check(requests.post(container.get("uri", f"{RUPLOAD}/{cid}"), data=f, timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
            "Content-Type": "application/octet-stream"}))

    # 3. Wait for Instagram to process it.
    deadline = time.time() + 15 * 60
    while True:
        status = _check(requests.get(f"{GRAPH}/{cid}", params={
            "fields": "status_code,status", "access_token": token}, timeout=30))
        code = status.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise RuntimeError(f"Instagram processing failed: {status}")
        time.sleep(15)

    # 4. Publish.
    published = _check(requests.post(f"{GRAPH}/{user_id}/media_publish", params={
        "creation_id": cid, "access_token": token}, timeout=60))
    return published["id"]
