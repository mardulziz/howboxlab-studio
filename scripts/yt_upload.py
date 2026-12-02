#!/usr/bin/env python3
"""
Dedicated Per-Channel YouTube Data API v3 Uploader.
Uses the channel's own isolated Google Cloud Project (10,000 units/day = ~6 uploads/day).

Credentials expected in:
  ../secrets/yt_client_secret.json   (downloaded from Google Cloud Console -> OAuth Desktop App)
  ../secrets/yt_token.json           (auto-generated on first `--auth` or upload run)

Usage:
  1) First-time OAuth login (run once):
     .venv/bin/python scripts/yt_upload.py --auth

  2) Upload a Short / Video (defaults to privacy=private for safe review):
     .venv/bin/python scripts/yt_upload.py \
       --video episodes/ep01/out/ep01.mp4 \
       --thumb episodes/ep01/thumb.png \
       --title "Your Video Title Here" \
       --desc-file episodes/ep01/description.txt \
       --tags "tag1,tag2,shorts" \
       --privacy private
"""
import argparse
import os
import sys
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
SECRETS_DIR = os.path.join(ROOT_DIR, "secrets")
DEFAULT_CLIENT_SECRET = os.path.join(SECRETS_DIR, "yt_client_secret.json")
DEFAULT_TOKEN = os.path.join(SECRETS_DIR, "yt_token.json")


def get_youtube_service(client_secret_path, token_path):
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(client_secret_path):
                print(
                    f"ERROR: Client secret not found at:\n  {client_secret_path}\n"
                    "Download your OAuth Desktop App JSON from Google Cloud Console and save it there.",
                    file=sys.stderr,
                )
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(client_secret_path, SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent")
        os.makedirs(os.path.dirname(token_path), exist_ok=True)
        with open(token_path, "w", encoding="utf-8") as tf:
            tf.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def print_channel_info(youtube):
    resp = youtube.channels().list(part="snippet", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        print("Authenticated, but no YouTube channel found on this account.")
        return
    ch = items[0]
    title = ch["snippet"].get("title", "Unknown")
    custom_url = ch["snippet"].get("customUrl", "")
    print(f"AUTHENTICATED CHANNEL: {title} ({custom_url}) | ID: {ch['id']}")


def upload_video(youtube, args):
    if not os.path.exists(args.video):
        print(f"ERROR: Video file not found: {args.video}", file=sys.stderr)
        sys.exit(1)

    description = args.desc or ""
    if args.desc_file:
        with open(args.desc_file, "r", encoding="utf-8") as df:
            description = df.read().strip()

    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]

    status_body = {
        "privacyStatus": args.privacy,
        "selfDeclaredMadeForKids": args.made_for_kids,
    }
    if args.publish_at:
        status_body["privacyStatus"] = "private"
        status_body["publishAt"] = args.publish_at

    body = {
        "snippet": {
            "title": args.title,
            "description": description,
            "tags": tags,
            "categoryId": args.category,
            "defaultLanguage": args.lang,
            "defaultAudioLanguage": args.lang,
        },
        "status": status_body,
    }

    media = MediaFileUpload(args.video, chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    print(f"Uploading {os.path.basename(args.video)} ({os.path.getsize(args.video) / (1024*1024):.1f} MB)...")
    response = None
    while response is None:
        status, response = req.next_chunk()
        if status:
            print(f"  Progress: {int(status.progress() * 100)}%", flush=True)

    video_id = response["id"]
    print(f"UPLOADED VIDEO ID: {video_id}")
    print(f"Studio Edit URL: https://studio.youtube.com/video/{video_id}/edit")
    print(f"Shorts URL:      https://youtube.com/shorts/{video_id}")

    if args.thumb:
        if not os.path.exists(args.thumb):
            print(f"WARNING: Thumbnail not found: {args.thumb}", file=sys.stderr)
        else:
            # Wait for YouTube video processing to finish before setting thumbnail,
            # otherwise YouTube's Shorts transcoder overwrites the custom vertical thumbnail
            # with an auto-generated frame.
            print("Waiting for YouTube processing to finish before setting thumbnail...", flush=True)
            for attempt in range(36):  # up to 3 minutes (36 * 5s)
                chk = youtube.videos().list(part="processingDetails", id=video_id).execute()
                items = chk.get("items", [])
                pd = items[0].get("processingDetails", {}) if items else {}
                p_status = pd.get("processingStatus", "")
                t_avail = pd.get("thumbnailsAvailability", "")
                if p_status == "succeeded" and t_avail == "available":
                    print(f"  Processing succeeded ({attempt * 5}s). Uploading custom thumbnail...", flush=True)
                    break
                if p_status in ("failed", "terminated"):
                    print(f"  WARNING: Processing status is '{p_status}', attempting thumbnail anyway.", flush=True)
                    break
                time.sleep(5)

            mime = "image/png" if args.thumb.lower().endswith(".png") else "image/jpeg"
            thumb_media = MediaFileUpload(args.thumb, mimetype=mime)
            res = youtube.thumbnails().set(videoId=video_id, media_body=thumb_media).execute()
            has_sar = bool(res.get("items") and "shortsAspectRatio" in res["items"][0])
            print(f"THUMBNAIL UPLOADED: {os.path.basename(args.thumb)} (shortsAspectRatio={has_sar})")


def main():
    parser = argparse.ArgumentParser(description="Per-Channel YouTube Data API v3 Uploader")
    parser.add_argument("--client-secret", default=DEFAULT_CLIENT_SECRET)
    parser.add_argument("--token", default=DEFAULT_TOKEN)
    parser.add_argument("--auth", action="store_true", help="Run OAuth login and verify channel only")
    parser.add_argument("--video", help="Path to .mp4 video file")
    parser.add_argument("--thumb", help="Path to custom thumbnail .png/.jpg")
    parser.add_argument("--title", help="Video title (max 100 chars)")
    parser.add_argument("--desc", default="", help="Video description text")
    parser.add_argument("--desc-file", help="Path to text file containing video description")
    parser.add_argument("--tags", default="", help="Comma-separated tags")
    parser.add_argument("--category", default="27", help="YouTube categoryId (27=Education, 22=People & Blogs)")
    parser.add_argument("--lang", default="en-US", help="Default video & audio language (e.g. en-US)")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    parser.add_argument("--publish-at", help="Optional RFC3339 schedule timestamp, e.g. 2026-12-05T15:00:00Z")
    parser.add_argument("--made-for-kids", action="store_true", default=False)
    args = parser.parse_args()

    youtube = get_youtube_service(args.client_secret, args.token)
    print_channel_info(youtube)

    if args.auth:
        return

    if not args.video or not args.title:
        parser.error("Provide --auth OR both --video and --title.")

    upload_video(youtube, args)


if __name__ == "__main__":
    main()
