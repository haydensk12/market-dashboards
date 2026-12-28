"""Post to TikTok with the official Content Posting API.

Two modes (TIKTOK_MODE):
  draft   (default) The video lands in your TikTok inbox as a draft; you open TikTok and tap Post.
          This is the only way an unaudited app can end up with a public post.
  direct  Posts straight to your profile. Unaudited apps are forced to SELF_ONLY (private),
          and TikTok's guidelines say personal posting tools don't qualify for the audit.
"""
import hashlib
import http.server
import json
import os
import secrets
import time
import urllib.parse
import webbrowser
from pathlib import Path

import requests

from .config import SECRETS_DIR

API = "https://open.tiktokapis.com/v2"
TOKEN_FILE = SECRETS_DIR / "tiktok_token.json"
MODE = os.getenv("TIKTOK_MODE", "draft").lower()
PRIVACY = os.getenv("TIKTOK_PRIVACY", "SELF_ONLY")
PORT = int(os.getenv("TIKTOK_REDIRECT_PORT", "3455"))
REDIRECT_URI = f"http://localhost:{PORT}/callback/"
SCOPES = os.getenv("TIKTOK_SCOPES", "user.info.basic,video.upload,video.publish")
SINGLE_CHUNK_MAX = 64 * 1024 * 1024
CHUNK = 10 * 1024 * 1024


def _client() -> tuple[str, str]:
    key, secret = os.getenv("TIKTOK_CLIENT_KEY"), os.getenv("TIKTOK_CLIENT_SECRET")
    if not (key and secret):
        raise SystemExit("Set TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET (see README).")
    return key, secret


def _save(token: dict) -> None:
    TOKEN_FILE.parent.mkdir(exist_ok=True)
    TOKEN_FILE.write_text(json.dumps(token, indent=2), encoding="utf-8")


def _token_request(data: dict) -> dict:
    resp = requests.post(f"{API}/oauth/token/", data=data, timeout=30,
                         headers={"Content-Type": "application/x-www-form-urlencoded"})
    body = resp.json()
    if resp.status_code >= 400 or "access_token" not in body:
        raise RuntimeError(f"TikTok token error: {body}")
    return body


def authorize() -> None:
    """One-time browser sign-in (desktop Login Kit with PKCE) on http://localhost:PORT."""
    key, secret = _client()
    verifier = secrets.token_urlsafe(64)[:96]
    # TikTok's desktop docs specify the hex-encoded SHA-256 of the verifier.
    challenge = hashlib.sha256(verifier.encode()).hexdigest()
    state = secrets.token_urlsafe(16)
    url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
        "client_key": key, "scope": SCOPES, "response_type": "code",
        "redirect_uri": REDIRECT_URI, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})

    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if "code" in q or "error" in q:
                result.update(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"TikTok sign-in received. You can close this tab.")

        def log_message(self, *args):
            pass

    print(f"Opening TikTok sign-in. If no browser opens, visit:\n{url}")
    webbrowser.open(url)
    server = http.server.HTTPServer(("localhost", PORT), Handler)
    while not result:
        server.handle_request()
    server.server_close()

    if result.get("state") != state:
        raise SystemExit("State mismatch; sign-in aborted.")
    if "error" in result:
        raise SystemExit(f"TikTok sign-in failed: {result}")
    token = _token_request({
        "client_key": key, "client_secret": secret, "code": result["code"],
        "grant_type": "authorization_code", "redirect_uri": REDIRECT_URI,
        "code_verifier": verifier})
    _save(token)
    print(f"Saved TikTok token to {TOKEN_FILE} (scopes: {token.get('scope')})")


def _access_token() -> str:
    """Refresh on every run. TikTok rotates the refresh token each time, so the new one is
    always written back to secrets/tiktok_token.json (the workflow copies it into the repo secret)."""
    raw = os.getenv("TIKTOK_TOKEN_JSON")
    if os.getenv("GITHUB_ACTIONS") and os.getenv("SECRETS_PAT_SET") != "true":
        # Refreshing without a way to store the rotated token would lock the bot out.
        raise SystemExit("Add the SECRETS_PAT repo secret before posting to TikTok from Actions.")
    if raw:
        saved = json.loads(raw)
    elif TOKEN_FILE.exists():
        saved = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    else:
        raise SystemExit("No TikTok login. Run:  python run.py --auth-tiktok")
    key, secret = _client()
    token = _token_request({
        "client_key": key, "client_secret": secret,
        "grant_type": "refresh_token", "refresh_token": saved["refresh_token"]})
    _save(token)
    return token["access_token"]


def _post(path: str, token: str, body: dict | None = None) -> dict:
    resp = requests.post(f"{API}{path}", json=body or {}, timeout=60, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"})
    data = resp.json()
    err = data.get("error", {})
    if resp.status_code >= 400 or err.get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok API error {resp.status_code} on {path}: {err or data}")
    return data.get("data", {})


def upload(video: Path, caption: str) -> str:
    token = _access_token()
    size = video.stat().st_size
    if size <= SINGLE_CHUNK_MAX:
        chunk_size, count = size, 1
    else:
        chunk_size, count = CHUNK, size // CHUNK  # last chunk absorbs the remainder
    source = {"source": "FILE_UPLOAD", "video_size": size,
              "chunk_size": chunk_size, "total_chunk_count": count}

    if MODE == "direct":
        creator = _post("/post/publish/creator_info/query/", token)
        options = creator.get("privacy_level_options", [])
        privacy = PRIVACY if PRIVACY in options else "SELF_ONLY"
        init = _post("/post/publish/video/init/", token, {
            "post_info": {
                "title": caption[:2200],
                "privacy_level": privacy,
                "disable_duet": False, "disable_stitch": False, "disable_comment": False,
                "brand_content_toggle": False, "brand_organic_toggle": False,
                "is_aigc": True,
            },
            "source_info": source})
        done = {"PUBLISH_COMPLETE"}
    else:
        init = _post("/post/publish/inbox/video/init/", token, {"source_info": source})
        done = {"SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"}

    with open(video, "rb") as f:
        for i in range(count):
            start = i * chunk_size
            length = size - start if i == count - 1 else chunk_size
            data = f.read(length)
            resp = requests.put(init["upload_url"], data=data, timeout=600, headers={
                "Content-Type": "video/mp4", "Content-Length": str(length),
                "Content-Range": f"bytes {start}-{start + length - 1}/{size}"})
            if resp.status_code not in (200, 201, 206):
                raise RuntimeError(f"TikTok upload failed ({resp.status_code}): {resp.text[:300]}")

    publish_id = init["publish_id"]
    deadline = time.time() + 15 * 60
    while True:
        status = _post("/post/publish/status/fetch/", token, {"publish_id": publish_id})
        state = status.get("status")
        if state in done:
            return publish_id
        if state == "FAILED" or time.time() > deadline:
            raise RuntimeError(f"TikTok processing failed: {status}")
        time.sleep(10)
