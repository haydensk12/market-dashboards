# Shorts bot

Turns a one-line idea into a narrated, captioned vertical video and uploads it to YouTube Shorts.

```
prompts.txt ─► Claude writes the script ─► Pexels stock clips ─► edge-tts voiceover
           ─► word-timed captions ─► FFmpeg render (1080×1920) ─► YouTube upload
```

**The only file you need to edit is `prompts.txt`.** Each run uses the next idea you haven't posted yet.

## What it costs

| Piece | Cost |
|---|---|
| Pexels footage | Free (free API key; clips are licensed for commercial use) |
| Voice (edge-tts) | Free, no key |
| Captions + rendering (FFmpeg) | Free |
| YouTube Data API | Free (default quota allows about 6 uploads a day) |
| GitHub Actions scheduling | Free on a public repo |
| Claude script writing | About 1–3 cents per video on the Claude API (Opus 5.6). Set `CLAUDE_MODEL=claude-haiku-5-5` in `.env` to make it a fraction of a cent. |

## One-time setup

### 1. Keys

Copy `.env.example` to `.env`, then fill in:

- **Claude:** `ant auth login`, or set ANTHROPIC_API_KEY. (ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)
- **Pexels:** create a free key at https://www.pexels.com/api/ and paste it as `PEXELS_API_KEY`.

### 2. Python packages (Windows PowerShell, inside `shorts-bot`)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

FFmpeg is included through `imageio-ffmpeg`, so you don't need to install it separately.

### 3. YouTube access

1. Go to https://console.cloud.google.com, create a project, and enable **YouTube Data API v3**.
2. Open **APIs & Services → OAuth consent screen**. Choose *External*, add yourself as a test user, then press **Publish app** to move it to *In production*. Apps left in *Testing* have refresh tokens that expire after 7 days, which would break automation.
3. Open **Credentials → Create credentials → OAuth client ID → Desktop app**, download the JSON and save it as `secrets/client_secret.json`.
4. Run `.venv\Scripts\python run.py --auth-youtube` and sign in with the channel's Google account. Google will warn that the app is unverified. That's expected for your own app: click *Advanced → Go to app*.

> **Important:** until Google audits your API project, videos uploaded through the API are locked to **private**. Request the free audit with the *YouTube API Services – Audit and Quota Extension* form (search that name). Until it's approved, uploads land in YouTube Studio as private, where you can make them public by hand.

## Running it

```powershell
.venv\Scripts\python run.py --no-upload          # make a video only; it is saved in output/
.venv\Scripts\python run.py                      # make the next video and upload it
.venv\Scripts\python run.py --prompt "Why the sky is blue"   # one-off idea
.venv\Scripts\python run.py --script example_script.json --no-upload   # skip Claude, use a written script
```

## Fully automatic posting (GitHub Actions)

The workflow is in `.github/workflows/shorts.yml`. It renders on GitHub's servers, uploads the video, keeps a copy as a downloadable artifact for 14 days, and commits `state/history.json` so the next run picks the next prompt.

1. In the repo on GitHub, go to **Settings → Secrets and variables → Actions** and add:
   - `ANTHROPIC_API_KEY`
   - `PEXELS_API_KEY`
   - `YOUTUBE_TOKEN_JSON`: paste the whole contents of `secrets/youtube_token.json`
2. Go to **Actions → Post a Short → Run workflow** to test it.
3. To post daily, uncomment the `schedule:` lines in the workflow file.

After that, editing `prompts.txt` on GitHub (or locally, then pushing) is all you need to do.

### Running without an API key: Claude Code

`--script` accepts a script someone else already wrote. A Claude Code scheduled task can be that writer, using your Claude subscription instead of the API. Tell it to read `prompts.txt`, write a script in the same shape as `example_script.json`, then run `python run.py --script <file>`. This only works while your computer is on.

## Tweaking

| Want to change | Where |
|---|---|
| Voice or speed | `TTS_VOICE` and `TTS_RATE` in `.env`. List voices with `.venv\Scripts\edge-tts --list-voices` |
| Video length, tone, style rules | `SYSTEM` in `bot/script.py` |
| Caption font, size, position | `Style:` line in `bot/captions.py` (size 92, `MarginV` 620 = height from the bottom) |
| Background music | Put royalty-free `.mp3` files in `music/` (e.g. from the YouTube Audio Library). One is picked at random and mixed in quietly. |
| Public or private uploads | `YOUTUBE_PRIVACY` in `.env` (`public`, `unlisted`, `private`) |

## TikTok and Instagram (not built yet)

- **Instagram Reels:** possible through the Instagram Graph API with a Business or Creator account linked to a Facebook Page. The video has to be at a public URL, so it needs a hosting step.
- **TikTok:** the Content Posting API needs an approved app. Until TikTok approves it, API posts can only be private.

Until those are built, you can upload the videos from `output/` (or the GitHub artifact) by hand, or schedule them with Buffer's free plan.

## Rules worth knowing

- Only use footage you have rights to. Pexels and Pixabay are fine; clips taken from other creators get strikes and demonetization.
- Uploads are marked `containsSyntheticMedia` (AI voice). On TikTok, turn on the "AI-generated content" label.
- Don't post the same video to the same platform twice; platforms suppress duplicates.
