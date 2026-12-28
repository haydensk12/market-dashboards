"""Upload to YouTube with the official Data API (free; OAuth, no password stored)."""
import json
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from .config import SECRETS_DIR, YOUTUBE_PRIVACY

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_SECRET = SECRETS_DIR / "client_secret.json"
TOKEN_FILE = SECRETS_DIR / "youtube_token.json"


def authorize() -> None:
    """One-time browser sign-in. Saves a refresh token to secrets/youtube_token.json."""
    if not CLIENT_SECRET.exists():
        raise SystemExit(f"Put your OAuth client file at {CLIENT_SECRET} first (see README).")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    print(f"Saved YouTube token to {TOKEN_FILE}")


def _credentials() -> Credentials:
    raw = os.getenv("YOUTUBE_TOKEN_JSON")  # used on GitHub Actions
    if raw:
        info = json.loads(raw)
    elif TOKEN_FILE.exists():
        info = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    else:
        raise SystemExit("No YouTube token. Run:  python run.py --auth-youtube")
    creds = Credentials.from_authorized_user_info(info, SCOPES)
    if not creds.valid:
        creds.refresh(Request())
    return creds


def upload(video: Path, title: str, description: str, tags: list[str]) -> str:
    yt = build("youtube", "v3", credentials=_credentials())
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags,
            "categoryId": "24",  # Entertainment
        },
        "status": {
            "privacyStatus": YOUTUBE_PRIVACY,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,  # AI voice disclosure
        },
    }
    media = MediaFileUpload(str(video), mimetype="video/mp4", resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]
