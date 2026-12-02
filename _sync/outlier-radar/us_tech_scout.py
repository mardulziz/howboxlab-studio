#!/usr/bin/env python3
"""HOWBOXLAB Agent 1 (market-scout) — US YouTube Shorts Technology & Engineering Radar (< 30 Days).

Uses YouTube Data API v3 (`regionCode=US`, `relevanceLanguage=en`, `videoDuration=short`, `< 30 days`)
across the 4 locked HOWBOXLAB Engineering & Technology pillars, then extracts contact sheets &
transcripts for top candidates so the Outlier Context & False-Positive Gate can visually verify them.

Cross-platform (Windows & macOS).
"""
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
DATA_DIR = os.path.join(BASE_DIR, "data")
SHEETS_DIR = os.path.join(DATA_DIR, "contact_sheets")
TMP_DIR = os.path.join(DATA_DIR, "tmp")
TOKEN_PATH = os.path.join(REPO_ROOT, "secrets", "yt_token.json")
OUT_JSON = os.path.join(DATA_DIR, "us_tech_radar_latest.json")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

PILLAR_QUERIES = {
    "Everyday_Tech_Infrastructure": [
        "how it works engineering 3d animation shorts",
        "how things work plumbing electrical hvac shorts",
    ],
    "Civil_Heavy_Engineering": [
        "civil engineering construction bridge tunnel shorts",
        "megaprojects heavy machinery engineering shorts",
    ],
    "Mechanical_Device_Cutaways": [
        "mechanical engineering cutaway mechanism 3d shorts",
        "engineering explained how machines work shorts",
    ],
    "Emerging_Hardware_Future_Tech": [
        "robotics aerospace engineering how it works shorts",
        "ev tech battery motor engineering explained shorts",
    ],
}


def resolve_yt_dlp_cmd():
    candidates = [
        os.path.join(os.path.dirname(sys.executable), "yt-dlp.exe"),
        os.path.join(os.path.dirname(sys.executable), "yt-dlp"),
        os.path.join(REPO_ROOT, ".venv", "Scripts", "yt-dlp.exe"),
        os.path.join(REPO_ROOT, ".venv", "bin", "yt-dlp"),
        shutil.which("yt-dlp"),
        os.path.expanduser("~/.local/bin/yt-dlp"),
        "/opt/homebrew/bin/yt-dlp",
        "/usr/local/bin/yt-dlp",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return [path]
    return [sys.executable, "-m", "yt_dlp"]


def resolve_ffmpeg():
    candidates = [
        shutil.which("ffmpeg"),
        os.path.expanduser("~/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe"),
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return "ffmpeg"


YT_DLP_CMD = resolve_yt_dlp_cmd()
FFMPEG = resolve_ffmpeg()


def get_youtube_service():
    if not os.path.exists(TOKEN_PATH):
        raise FileNotFoundError(f"YouTube OAuth token not found: {TOKEN_PATH}")
    creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_PATH, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def parse_iso_duration(iso_str):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_str or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def is_mostly_english(text):
    if not text:
        return False
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 5:
        return False
    ascii_letters = [c for c in letters if "a" <= c.lower() <= "z"]
    if (len(ascii_letters) / len(letters)) < 0.85:
        return False
    lower = f" {text.lower()} "
    non_en = [
        " kaise ", " kya ", " hai ", " aur ", " mein ", " nahi ",
        " yang ", " tidak ", " fakta ", " ternyata ", " kenapa ",
        " como ", " porque ", " para ", " pour ", " avec ",
    ]
    return not any(w in lower for w in non_en)


def chunked(lst, n):
    for i in range(0, len(lst), n):
        yield lst[i:i + n]


def extract_contact_sheet(vid_id, url, duration_sec):
    os.makedirs(SHEETS_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)
    out_jpg = os.path.join(SHEETS_DIR, f"{vid_id}.jpg")
    if os.path.exists(out_jpg):
        return f"data/contact_sheets/{vid_id}.jpg"

    out_tpl = os.path.join(TMP_DIR, f"{vid_id}.%(ext)s")
    vid_path = None
    for fmt in ["bv*[height<=720]/b[height<=720]", "best"]:
        cmd = YT_DLP_CMD + ["--no-warnings", "--no-update", "-f", fmt, "-o", out_tpl, url]
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        except subprocess.TimeoutExpired:
            pass
        matches = [
            fp for fp in glob.glob(os.path.join(TMP_DIR, f"{vid_id}.*"))
            if fp.endswith((".mp4", ".webm", ".mkv", ".mov"))
        ]
        if matches:
            vid_path = matches[0]
            break

    ok = False
    if vid_path:
        dur = max(float(duration_sec or 24), 6.0)
        fps_val = 6.0 / dur
        vf = f"fps={fps_val:.4f},scale=360:-1,tile=3x2"
        cmd = [
            FFMPEG, "-y", "-i", vid_path, "-vf", vf,
            "-frames:v", "1", "-update", "1", "-q:v", "4",
            "-loglevel", "warning", "-nostats", out_jpg,
        ]
        subprocess.run(cmd, check=False, timeout=45)
        ok = os.path.exists(out_jpg)

    for fp in glob.glob(os.path.join(TMP_DIR, f"{vid_id}*")):
        try:
            os.remove(fp)
        except Exception:
            pass
    return f"data/contact_sheets/{vid_id}.jpg" if ok else None


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    yt = get_youtube_service()

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    published_after = (now_utc - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"US Tech Shorts Radar | regionCode=US | publishedAfter={published_after}", flush=True)

    found = {}  # vid_id -> pillar
    for pillar, queries in PILLAR_QUERIES.items():
        print(f"\n[Pillar: {pillar}]", flush=True)
        for q in queries:
            print(f"  Query: {q}", flush=True)
            resp = yt.search().list(
                part="id,snippet",
                q=q,
                type="video",
                videoDuration="short",
                regionCode="US",
                relevanceLanguage="en",
                order="viewCount",
                publishedAfter=published_after,
                maxResults=15,
            ).execute()
            for item in resp.get("items", []):
                vid_id = item["id"].get("videoId")
                if vid_id and vid_id not in found:
                    found[vid_id] = pillar

    print(f"\nUnique video IDs collected: {len(found)}", flush=True)
    if not found:
        print("No videos found.")
        return

    videos = []
    channel_ids = set()
    for batch in chunked(list(found.keys()), 50):
        resp = yt.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(batch),
        ).execute()
        for v in resp.get("items", []):
            vid_id = v["id"]
            sn = v.get("snippet", {})
            st = v.get("statistics", {})
            cd = v.get("contentDetails", {})

            title = (sn.get("title") or "").strip()
            if not is_mostly_english(title):
                continue

            dur = parse_iso_duration(cd.get("duration", ""))
            if dur <= 0 or dur > 120:
                continue

            views = int(st.get("viewCount") or 0)
            if views < 20000:
                continue

            pub_str = sn.get("publishedAt", "")
            try:
                pub_dt = datetime.datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                age_days = max(1, (now_utc - pub_dt).days)
            except Exception:
                age_days = 15

            ch_id = sn.get("channelId", "")
            if ch_id:
                channel_ids.add(ch_id)

            videos.append({
                "id": vid_id,
                "pillar": found[vid_id],
                "title": title,
                "channel": sn.get("channelTitle", "Unknown"),
                "channel_id": ch_id,
                "url": f"https://www.youtube.com/shorts/{vid_id}",
                "views": views,
                "likes": int(st.get("likeCount") or 0),
                "comments": int(st.get("commentCount") or 0),
                "duration_sec": dur,
                "published_at": pub_str[:10],
                "age_days": age_days,
                "views_per_day": round(views / age_days),
                "default_lang": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "",
            })

    # Fetch subscriber counts & country for channels
    ch_info = {}
    for batch in chunked(list(channel_ids), 50):
        resp = yt.channels().list(part="statistics,snippet", id=",".join(batch)).execute()
        for c in resp.get("items", []):
            ch_info[c["id"]] = {
                "subs": int(c.get("statistics", {}).get("subscriberCount") or 0),
                "country": c.get("snippet", {}).get("country", ""),
            }

    for v in videos:
        ci = ch_info.get(v["channel_id"], {})
        subs = ci.get("subs", 0)
        v["subscribers"] = subs
        v["channel_country"] = ci.get("country", "")
        v["sub_multiplier"] = round(v["views"] / subs, 2) if subs > 0 else 0.0
        # Composite outlier score favoring high views/day AND strong sub multiplier
        v["radar_score"] = round((v["views_per_day"] / 1000.0) * (1.0 + min(v["sub_multiplier"], 50.0) * 0.15), 1)

    # Sort by views_per_day descending
    videos.sort(key=lambda x: (x["views_per_day"], x["views"]), reverse=True)

    # Pillar summary
    pillar_summary = {}
    for pillar in PILLAR_QUERIES:
        pv = [v for v in videos if v["pillar"] == pillar]
        pillar_summary[pillar] = {
            "count": len(pv),
            "total_views": sum(v["views"] for v in pv),
            "avg_views": round(sum(v["views"] for v in pv) / len(pv)) if pv else 0,
            "max_views": max((v["views"] for v in pv), default=0),
            "avg_velocity_per_day": round(sum(v["views_per_day"] for v in pv) / len(pv)) if pv else 0,
            "top_3_titles": [v["title"] for v in pv[:3]],
        }

    # Pick Top 10 diverse candidates (at most 3 per pillar + top overall) for contact sheet extraction
    selected = []
    seen_ids = set()
    for pillar in PILLAR_QUERIES:
        pv = [v for v in videos if v["pillar"] == pillar and v["sub_multiplier"] >= 0.5]
        pv.sort(key=lambda x: (x["radar_score"], x["views"]), reverse=True)
        for v in pv[:2]:
            if v["id"] not in seen_ids:
                seen_ids.add(v["id"])
                selected.append(v)
    for v in videos:
        if len(selected) >= 10:
            break
        if v["id"] not in seen_ids:
            seen_ids.add(v["id"])
            selected.append(v)

    print(f"\nExtracting contact sheets for Top {len(selected)} candidates...", flush=True)
    for v in selected:
        print(f"  -> {v['id']} | {v['views']:,} views ({v['views_per_day']:,}/d | {v['sub_multiplier']}x subs) | {v['title'][:55]}", flush=True)
        v["contact_sheet"] = extract_contact_sheet(v["id"], v["url"], v["duration_sec"])

    output = {
        "run_date": now_utc.strftime("%Y-%m-%d"),
        "region": "US",
        "window_days": 30,
        "total_qualified_videos": len(videos),
        "pillar_summary": pillar_summary,
        "top_candidates": selected,
        "all_videos": videos[:60],
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    print(f"\nSaved US Tech Radar -> {OUT_JSON} ({len(videos)} qualified videos)", flush=True)

    if "--push" in sys.argv:
        from sheet_client import append_us_tech_radar
        rows = [
            [
                output["run_date"],
                "Unreviewed",
                v["pillar"],
                v["title"],
                v["channel"],
                v["url"],
                v["views"],
                v["views_per_day"],
                v["subscribers"],
                f"{v['sub_multiplier']}x",
                v["duration_sec"],
                v["published_at"],
                v["default_lang"] or v["channel_country"],
                v["radar_score"],
                "",
            ]
            for v in videos[:60]
        ]
        res = append_us_tech_radar(rows)
        print("Google Sheets US_Tech_Radar push:", res, flush=True)


if __name__ == "__main__":
    main()
