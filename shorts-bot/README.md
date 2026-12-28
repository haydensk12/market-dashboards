# Shorts bot

Turns a one-line idea into a narrated, captioned vertical video and posts it to YouTube Shorts, Instagram Reels and TikTok.

```
prompts.txt ─► Claude writes the script ─► Pixabay stock clips ─► edge-tts voiceover
           ─► word-timed captions ─► FFmpeg render (1080×1920) ─► YouTube / Instagram / TikTok
```

Pick the platforms with `PLATFORMS=youtube,instagram,tiktok` in `.env` (locally) or as a repo variable (GitHub Actions). If one platform fails, the bot still posts to the others.

| Platform | What happens | Limits |
|---|---|---|
| YouTube Shorts | Posted automatically | Private until Google audits your API project (free) |
| Instagram Reels | Posted automatically | Needs a Business or Creator account linked to a Facebook Page; 100 posts a day |
| TikTok | **draft** (default): lands in your TikTok inbox, then you tap Post. **direct**: posted automatically, but private only | TikTok won't approve personal posting tools for public auto-posting (details below) |

**The only file you need to edit is `prompts.txt`.** Each run uses the next idea you haven't posted yet.

## What it costs

| Piece | Cost |
|---|---|
| Pixabay footage | Free (free account; you can edit and reuse clips commercially, no credit required) |
| Voice | Free: Microsoft's neural voices (edge-tts), with an offline backup voice (Piper) when that service is unavailable, which often happens on GitHub's servers |
| Captions + rendering (FFmpeg) | Free |
| YouTube Data API | Free (default quota allows about 6 uploads a day) |
| Instagram Graph API, TikTok Content Posting API | Free |
| GitHub Actions scheduling | Free on a public repo |
| Claude script writing | **Free mode:** $0 extra. It runs on the Claude Pro or Max subscription you already have (see "Free mode" below). Optional API mode: about 1–3 cents per video. |

## One-time setup

### 1. Keys

Copy `.env.example` to `.env`, then fill in:

- **Claude:** nothing to put here in free mode; see "Free mode" below. (Optional paid API mode instead: `ant auth login`, or set ANTHROPIC_API_KEY. ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)
- **Pixabay:** make a free account at https://pixabay.com, then open https://pixabay.com/api/docs/ while logged in. Your key is shown on that page. Paste it as `PIXABAY_API_KEY`. (`PEXELS_API_KEY` is optional; if you ever get one, the bot searches both sites.)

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

### 4. Instagram Reels access

1. Make your Instagram account a **Business or Creator** account (Instagram app → Settings → Account type) and link it to a Facebook Page you manage.
2. At https://developers.facebook.com/apps create an app (type **Business**). Add the **Instagram** product and **Facebook Login for Business**. Put the App ID and App secret in `.env` as `META_APP_ID` and `META_APP_SECRET`.
3. Open **Graph API Explorer** (https://developers.facebook.com/tools/explorer), select your app, and add the permissions `instagram_basic`, `instagram_content_publish`, `pages_show_list` and `pages_read_engagement`. Click **Generate Access Token** and approve.
4. Run `.venv\Scripts\python run.py --auth-instagram` and paste that token. It swaps it for a Page token that **never expires** and saves it in `secrets/instagram.json`, along with your Instagram account ID.

Your app can stay in development mode, because it only posts to an account you own.

### 5. TikTok access

1. At https://developers.tiktok.com create an app. Choose **Desktop** as the platform and add **Login Kit** and **Content Posting API**. Turn on the scopes `video.upload`, plus `video.publish` if you want direct mode.
2. In Login Kit, add the redirect URI `http://localhost:3455/callback/`.
3. Put the client key and secret in `.env` as `TIKTOK_CLIENT_KEY` and `TIKTOK_CLIENT_SECRET`.
4. Run `.venv\Scripts\python run.py --auth-tiktok` and sign in with your TikTok account. Use the app's sandbox and add yourself as a target user if TikTok asks.

**Why TikTok can't fully auto-post publicly:** until an app passes TikTok's Content Posting audit, direct posts are forced to private (SELF_ONLY). TikTok's guidelines also say a *"utility tool to help upload contents to the account(s) you or your team manages"* will not pass that audit. So the default is **draft** mode: each video arrives in your TikTok inbox, and posting it is one tap. TikTok doesn't let the API add a caption to a draft, so the run log prints the caption for you to paste.

## Running it

```powershell
.venv\Scripts\python run.py --no-upload          # make a video only; it is saved in output/
.venv\Scripts\python run.py                      # make the next video and upload it
.venv\Scripts\python run.py --prompt "Why the sky is blue"   # one-off idea
.venv\Scripts\python run.py --script example_script.json --no-upload   # skip Claude, use a written script
.\make-video.cmd -Idea "Why octopuses have three hearts"   # free mode, today's own idea
```

## Today's idea from GitHub (the idea box)

**Actions → Post a Short → Run workflow** has an **idea** box. Type today's idea and press **Run workflow**; Claude writes the script and the bot posts it. Leave the box empty to use the next line of `prompts.txt`. Ideas typed in the box aren't marked as used in `prompts.txt`.

## Story series

A series is a folder in `series/` with pre-written dialogue, so every part tells the same story. `series/the-other-son/` is a 10-part drama (about 40-50 s each), animated as a cartoon.

- **Characters:** each one is drawn by the bot from a `look` in `series.json` (skin, hair style, outfit, brows, mustache, glasses …) and has their own voice and name-tag colour. On screen they breathe, blink, look at whoever is talking, and the speaker steps forward with their mouth moving to their voice.
- **Scenes:** each part (`part01.json` …) is a list of scenes. A scene has a `location` (kitchen, living, garage, bedroom, field, bank, house, street, or phone for a split-screen call), a `time` (day, morning, evening, sunset, night), the `cast` on screen left to right, an optional `sign` (shop sign or yard sign text), and its `lines` of dialogue.
- **Speed:** `rate` in `series.json` (`+25%`) speeds up every voice; the gap between lines is set at the top of `bot/story.py`.
- **Graphics:** title card ("PART 3 OF 10"), series badge, progress bar, coloured speaker tags, captions (narrator in italics), and a "Next: Part 4" card (or "The End").
- **Post the next part from GitHub:** Run workflow, type `the-other-son` in the **series** box. The bot posts the first part that hasn't been posted yet and records it in `state/history.json`. To post a part every day automatically, add a repo variable `SERIES` = `the-other-son` and turn on the schedule.
- **Check a part on your PC first:**
  ```powershell
  .venv\Scripts\python run.py --series the-other-son --part 3 --no-upload
  ```
- No Claude call is needed: the story is already written, so series runs use no Claude usage at all.
- **Music:** the bot can't add commercial songs (e.g. "Legacy" by PIXY) because it doesn't have a licence for them. Add the song in the app when you post: TikTok, Instagram and YouTube Shorts all have it in their music libraries, licensed for that platform. On YouTube, pick it in YouTube Studio or the YouTube app. Royalty-free `.mp3` files in `music/` are mixed in automatically.

## Clip mode (cut your long videos into Shorts)

Give the bot a long video file. It transcribes it on your PC (Whisper), Claude picks the strongest 20-60 second moments, and each one is cut into a vertical clip with a blurred background and captions.

```powershell
.\make-clips.cmd "C:\Videos\my-video.mp4" -Count 3 -NoUpload     # free mode: look first
.\make-clips.cmd "C:\Videos\my-video.mp4" -Count 3               # make and post them
.\make-clips.cmd talk.mp4 -Credit "Video: Jane Doe, CC BY 4.0"     # Creative Commons video
```

- **Only use videos you have the right to post:** your own, Creative Commons videos that allow reuse (credit the creator with `-Credit`; on YouTube, filter search by "Creative Commons"), or videos whose owner agreed in writing. Reposting other creators' videos gets copyright strikes and takedowns.
- **Getting the file:** for your own YouTube videos, YouTube Studio → Content → ⋮ next to the video → Download. Otherwise use the original file from your camera or editor. The bot doesn't download from YouTube links, because YouTube's terms don't allow it.
- The first run downloads the Whisper model (about 500 MB for `small`). Use `WHISPER_MODEL=base` in `.env` for a faster, less accurate one. Each video is transcribed only once.
- With an API key instead of free mode: `.venv\Scripts\python run.py --clip my-video.mp4 --count 3`.

## Fully automatic posting (GitHub Actions)

The workflow is in `.github/workflows/shorts.yml`. It renders on GitHub's servers, uploads the video, keeps a copy as a downloadable artifact for 14 days, and commits `state/history.json` so the next run picks the next prompt.

1. In the repo on GitHub, go to **Settings → Secrets and variables → Actions**.

   **Secrets** (only for the platforms you use):

   | Secret | Value |
   |---|---|
   | `CLAUDE_CODE_OAUTH_TOKEN` | Free mode: token from `claude setup-token` (see "Free mode") |
   | `ANTHROPIC_API_KEY` | Only if you'd rather pay per video instead of using free mode |
   | `PIXABAY_API_KEY` | Your Pixabay key |
   | `PEXELS_API_KEY` | Optional, if you have one |
   | `YOUTUBE_TOKEN_JSON` | Whole contents of `secrets/youtube_token.json` |
   | `INSTAGRAM_USER_ID` | `ig_user_id` from `secrets/instagram.json` |
   | `INSTAGRAM_ACCESS_TOKEN` | `access_token` from `secrets/instagram.json` |
   | `TIKTOK_CLIENT_KEY` / `TIKTOK_CLIENT_SECRET` | From the TikTok developer portal |
   | `TIKTOK_TOKEN_JSON` | Whole contents of `secrets/tiktok_token.json` |
   | `SECRETS_PAT` | Needed for TikTok only (see below) |

   **Variables** tab: `PLATFORMS` = `youtube,instagram,tiktok` (default `youtube`). Optionally add `TIKTOK_MODE` = `direct`.

   **Why TikTok needs `SECRETS_PAT`:** TikTok issues a new refresh token every time the bot logs in, and the old one stops working. After each run the workflow saves the new one back into `TIKTOK_TOKEN_JSON`, which requires a token that can edit secrets. Create a fine-grained personal access token at https://github.com/settings/personal-access-tokens, limited to this repository, with **Secrets: Read and write** permission. Add it as `SECRETS_PAT`. The bot refuses to touch TikTok from Actions without it, so the login can't get stranded.

   Once you've copied the TikTok token into GitHub, stop using it locally: whichever side refreshes first makes the other side's copy stop working.
2. Go to **Actions → Post a Short → Run workflow** to test it.
3. To post daily, uncomment the `schedule:` lines in the workflow file.

After that, editing `prompts.txt` on GitHub (or locally, then pushing) is all you need to do.

## Free mode (Claude on your subscription, no API key)

The bot asks Claude Code to write each script, and that runs on your Claude subscription (Pro, Max, Ultra, Team or Enterprise; the free claude.ai plan doesn't include Claude Code). Each video uses a small amount of your normal Claude usage allowance.

1. **Install the Claude Code command-line tool** (PowerShell, no admin needed):
   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```
   Then open a **new** PowerShell window, so the `claude` command is found.
2. **On your PC:** run `claude` once and sign in with your Claude account (type `/login` if it doesn't ask you to). Then make a video with:
   ```powershell
   .\make-video.cmd -NoUpload
   ```
   Leave off `-NoUpload` to post it too.
3. **On GitHub:** run `claude setup-token`, approve in the browser, and copy the token it prints. The token lasts one year. Save it straight into the repo secret, without pasting it anywhere else:
   ```powershell
   gh secret set CLAUDE_CODE_OAUTH_TOKEN --repo haydensk12/market-dashboards
   ```
   Paste the token when asked and press Enter. Once this secret exists, the workflow uses free mode automatically. If you don't add an `ANTHROPIC_API_KEY` secret, nothing is ever billed per video.

Set a calendar reminder to run `claude setup-token` and update the secret once a year.

## Tweaking

| Want to change | Where |
|---|---|
| Voice or speed | `TTS_VOICE` and `TTS_RATE` in `.env`. List voices with `.venv\Scripts\edge-tts --list-voices`. Backup voice: `PIPER_VOICE` (default `en_US-ryan-high`); `TTS_ENGINE=piper` always uses it |
| Video length, tone, style rules | `SYSTEM` in `bot/script.py` |
| Caption font, size, position | `Style:` line in `bot/captions.py` (size 92, `MarginV` 620 = height from the bottom) |
| Series story, voices, looks, scenes | `series/<name>/series.json` and `partNN.json`. Drawing code: `bot/cartoon.py`. Timing of the title and end cards: top of `bot/story.py` |
| Clip length and what counts as a good moment | `SYSTEM` in `bot/clips.py` |
| Background music | Put royalty-free `.mp3` files in `music/` (e.g. from the YouTube Audio Library). One is picked at random and mixed in quietly. |
| Public or private uploads | `YOUTUBE_PRIVACY` in `.env` (`public`, `unlisted`, `private`) |

## Rules worth knowing

- Only use footage you have rights to. Pixabay and Pexels are fine; clips taken from other creators get strikes and demonetization.
- Pixabay's license doesn't cover commercial use of recognisable people, brands or logos, so the script prompt steers footage searches toward nature, places and objects.
- Uploads are marked `containsSyntheticMedia` (AI voice). On TikTok, turn on the "AI-generated content" label.
- Don't post the same video to the same platform twice; platforms suppress duplicates.
