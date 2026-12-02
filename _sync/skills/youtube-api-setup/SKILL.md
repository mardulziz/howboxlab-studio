---
name: youtube-api-setup
description: >-
  Set up and verify isolated per-channel YouTube Data API v3 (and YouTube Analytics API)
  upload pipelines using a dedicated Google Cloud Project (10,000 units/day per channel),
  local Python .venv, OAuth Desktop App credentials, and a reusable yt_upload.py script.
  Use whenever setting up automated YouTube video/Shorts + thumbnail uploads for a new
  channel or troubleshooting YouTube API credentials/uploads.
---

# YouTube Data API v3 Per-Channel Setup & Uploader

Use this workflow to give each YouTube channel its own isolated **Google Cloud Project**
(`10,000 units/day` ≈ 6 video + thumbnail uploads/day per channel, free, quota completely
separate from Gemini API / TTS) and a clean local Python uploader.

## Standard Channel Folder Layout
Store channel projects under `~/Documents/CHANNEL/<CHANNEL_NAME>/`:
```text
<CHANNEL_DIR>/
├── .gitignore                 # MUST include secrets/ and .venv/
├── .venv/                     # Local Python venv (google-api-python-client, google-auth-oauthlib)
├── scripts/yt_upload.py       # Copied from this skill's scripts/yt_upload.py
└── secrets/
    ├── yt_client_secret.json  # OAuth Desktop App JSON from Google Cloud Console
    └── yt_token.json          # Auto-generated after first `--auth` login
```

## Step 1 — Bootstrap Local Environment & Script
Run inside `<CHANNEL_DIR>`:
```bash
mkdir -p secrets scripts
cp /Users/kudarindo/.gemini/config/skills/youtube-api-setup/scripts/yt_upload.py scripts/yt_upload.py
chmod +x scripts/yt_upload.py
python3 -m venv .venv
.venv/bin/pip install --quiet google-api-python-client google-auth-oauthlib
.venv/bin/python -m py_compile scripts/yt_upload.py
```
Ensure `.gitignore` contains `secrets/` and `.venv/`.

## Step 2 — Google Cloud Console Setup (1 Project per Channel)
Guide the user (or automate via `/browser` after the user logs into the target channel's Google account):
1. Open `https://console.cloud.google.com/` using the **target channel's Google account**.
   - Select an existing project for that channel (e.g. an AI Studio project already used for that channel) or create a new project (`<ChannelName>-Uploader`).
2. **APIs & Services → Library**:
   - Enable **`YouTube Data API v3`** (required for video/Shorts + custom thumbnail uploads).
   - Enable **`YouTube Analytics API`** (free; automatically shares the same OAuth project config for future retention & US-audience analytics).
   - Skip `YouTube Reporting API`.
3. **Google Auth Platform → Audience** (click **Get started** if shown):
   - **App name:** `<ChannelName> Uploader`
   - **Audience:** **`External`** (leave in **`Testing`** status — do NOT publish/verify).
   - **Test users:** Add the target channel's Google email → **Save**.
4. **Google Auth Platform → Clients → Create client**:
   - **Application type:** **`Desktop app`**
   - **Name:** `<ChannelName> Uploader`
   - Leave *"Use this client for an AI-powered agent"* **unchecked**.
   - Click **Create → Download JSON** and save to `<CHANNEL_DIR>/secrets/yt_client_secret.json`.
   - *(Tip: If the user drops the default `client_secret_*.json` into `secrets/` or `~/Downloads`, move/rename it to `secrets/yt_client_secret.json`.)*

## Step 3 — First-Time OAuth Verification
Run once inside `<CHANNEL_DIR>`:
```bash
.venv/bin/python scripts/yt_upload.py --auth
```
- The user clicks through the browser consent screen: select the target channel → *"Google hasn't verified this app"* → **Continue** → **Allow**.
- **Validation:** Confirm stdout prints:
  `AUTHENTICATED CHANNEL: <Channel Title> (@handle) | ID: <UC...>`
  and `secrets/yt_token.json` is created.

## Step 4 — Routine Upload Command
```bash
.venv/bin/python scripts/yt_upload.py \
  --video episodes/ep02/out/ep02.mp4 \
  --thumb episodes/ep02/thumb.png \
  --title "Video Title Here" \
  --desc-file episodes/ep02/description.txt \
  --tags "tag1,tag2,shorts" \
  --category 27 \
  --lang en-US \
  --privacy private
```

## Important Rules & Edge Cases
- **Testing Mode Privacy Lock:** Unverified OAuth apps in `Testing` mode always upload videos as `private` (YouTube enforces this automatically) — the user simply reviews and clicks **Public / Schedule** in YouTube Studio.
- **API Scope Limits:** Profile picture, banner, and `@handle` are NOT supported by YouTube Data API v3 (do once manually in YouTube Studio).
- **Moving a Channel Folder:** Moving `<CHANNEL_DIR>` breaks hardcoded shebang paths inside `.venv/`. Rebuild `.venv` in-place and verify with `--auth` (`secrets/yt_token.json` remains valid without re-logging in):
  ```bash
  rm -rf .venv && python3 -m venv .venv && .venv/bin/pip install --quiet google-api-python-client google-auth-oauthlib && .venv/bin/python scripts/yt_upload.py --auth
  ```
