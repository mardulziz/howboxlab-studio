#!/usr/bin/env python3
import datetime
import json
import os
import shutil
import statistics
import subprocess
import sys

from sheet_client import append_outliers

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DATA_DIR = os.path.join(BASE_DIR, "data")
SEEN_PATH = os.path.join(DATA_DIR, "seen_urls.json")
OUTLIERS_PATH = os.path.join(DATA_DIR, "latest_outliers.json")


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


YT_DLP_CMD = resolve_yt_dlp_cmd()


def run_ytdlp_json(args, timeout=45):
    cmd = YT_DLP_CMD + ["--no-warnings", "--no-update", "--ignore-errors", "--dump-single-json"] + args
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if not res.stdout.strip():
            return None
        return json.loads(res.stdout)
    except Exception:
        return None


def is_mostly_english(text, lang_code=None):
    if lang_code and not str(lang_code).lower().startswith("en"):
        return False
    if not text:
        return False
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 6:
        return False
    ascii_letters = [c for c in letters if "a" <= c.lower() <= "z"]
    if (len(ascii_letters) / len(letters)) < 0.85:
        return False
    lower = f" {text.lower()} "
    non_en_markers = [
        " kaise ", " kya ", " hai ", " aur ", " mein ", " nahi ",
        " yang ", " tidak ", " fakta ", " ternyata ", " kenapa ", " nggak ", " bikin ", " cuma ",
        " della ", " degli ", " gatta ", " pero ", " porque ", " como ", " pour ", " avec "
    ]
    if any(m in lower for m in non_en_markers):
        return False
    return True


def load_seen():
    if os.path.exists(SEEN_PATH):
        with open(SEEN_PATH, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SEEN_PATH, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, indent=2)


def get_channel_median_views(channel_url, sample_size, cache):
    if not channel_url:
        return None
    if channel_url in cache:
        return cache[channel_url]
    shorts_url = channel_url.rstrip("/") + "/shorts"
    data = run_ytdlp_json(["--flat-playlist", "--playlist-end", str(sample_size), shorts_url], timeout=35)
    views = []
    if data and "entries" in data:
        for e in data["entries"]:
            if e and isinstance(e.get("view_count"), (int, float)) and e["view_count"] > 0:
                views.append(e["view_count"])
    median = int(statistics.median(views)) if len(views) >= 3 else None
    cache[channel_url] = median
    return median


def parse_age_days(upload_date_str):
    if not upload_date_str or len(upload_date_str) != 8:
        return None
    try:
        dt = datetime.datetime.strptime(upload_date_str, "%Y%m%d").date()
        return (datetime.date.today() - dt).days
    except Exception:
        return None


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    rules = cfg["outlier_rules"]
    min_views = rules["min_views"]
    min_mult = rules["min_multiplier"]
    min_sub_mult = rules["min_sub_multiplier"]
    max_age = rules["max_age_days"]
    max_dur = rules["max_duration_sec"]
    per_tag = rules.get("entries_per_hashtag", 12)
    sample_size = rules["channel_sample_size"]
    max_per_niche = rules.get("max_outliers_per_niche", 3)

    seen = load_seen()
    channel_cache = {}
    all_outliers = []
    checked_ids = set()
    run_date = datetime.date.today().isoformat()

    for niche, hashtags in cfg["niches"].items():
        print(f"\n[Niche: {niche}]", flush=True)
        niche_candidates = []

        for tag in hashtags:
            feed_url = f"https://www.youtube.com/hashtag/{tag}/shorts"
            print(f"  Scrolling #{tag}/shorts ...", flush=True)
            feed_data = run_ytdlp_json(["--flat-playlist", "--playlist-end", str(per_tag), feed_url], timeout=45)
            if not feed_data or "entries" not in feed_data:
                continue

            for entry in feed_data["entries"]:
                if not entry:
                    continue
                vid_id = entry.get("id")
                if not vid_id or vid_id in checked_ids:
                    continue
                checked_ids.add(vid_id)

                url = f"https://www.youtube.com/shorts/{vid_id}"
                if url in seen:
                    continue

                views_hint = entry.get("view_count") or 0
                if views_hint < min_views:
                    continue

                info = run_ytdlp_json(["--no-download", url], timeout=30)
                if not info:
                    continue

                title = (info.get("title") or "").strip()
                lang = info.get("language")
                if not is_mostly_english(title, lang):
                    continue

                dur = int(info.get("duration") or 0)
                if dur <= 0 or dur > max_dur:
                    continue

                upload_date = info.get("upload_date", "")
                age_days = parse_age_days(upload_date)
                if age_days is not None and age_days > max_age:
                    continue

                views = int(info.get("view_count") or views_hint)
                if views < min_views:
                    continue

                subs = int(info.get("channel_follower_count") or 0)
                channel = info.get("channel") or info.get("uploader") or "Unknown"
                channel_url = info.get("channel_url") or info.get("uploader_url") or ""

                median = get_channel_median_views(channel_url, sample_size, channel_cache)
                if median and median > 0:
                    mult = round(views / median, 2)
                elif subs > 0:
                    mult = round(views / subs, 2)
                    median = subs
                else:
                    continue

                sub_mult = round(views / subs, 2) if subs > 0 else 0
                if not ((mult >= min_mult) or (sub_mult >= min_sub_mult)):
                    continue

                item = {
                    "id": vid_id,
                    "run_date": run_date,
                    "platform": "YouTube Shorts",
                    "niche": niche,
                    "channel": channel,
                    "channel_url": channel_url,
                    "title": title,
                    "url": url,
                    "views": views,
                    "channel_median": int(median),
                    "subscribers": subs,
                    "multiplier": mult,
                    "sub_multiplier": sub_mult,
                    "upload_date": upload_date,
                    "age_days": age_days,
                    "duration_sec": dur,
                    "status": "Candidate",
                }
                niche_candidates.append(item)
                print(f"    + CANDIDATE ({mult}x | sub {sub_mult}x | {dur}s): {channel} | {views:,} views | {title[:50]}", flush=True)

        # Sort AFTER collecting all candidates in this niche, then keep the true Top N
        niche_candidates.sort(key=lambda x: (x["multiplier"], x["views"]), reverse=True)
        top_niche = niche_candidates[:max_per_niche]
        for o in top_niche:
            seen.add(o["url"])
        all_outliers.extend(top_niche)

    all_outliers.sort(key=lambda x: (x["multiplier"], x["views"]), reverse=True)
    with open(OUTLIERS_PATH, "w", encoding="utf-8") as f:
        json.dump(all_outliers, f, indent=2)
    save_seen(seen)

    print(f"\nTotal new top outliers kept: {len(all_outliers)}", flush=True)
    if all_outliers:
        rows = [
            [
                o["run_date"],
                o["platform"],
                o["niche"],
                o["channel"],
                o["title"],
                o["url"],
                o["views"],
                o["channel_median"],
                f"{o['multiplier']}x",
                o["upload_date"],
                o["duration_sec"],
                o["status"],
            ]
            for o in all_outliers
        ]
        res = append_outliers(rows)
        print("Google Sheets Outlier_Log push:", res, flush=True)


if __name__ == "__main__":
    main()
