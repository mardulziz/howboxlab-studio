#!/usr/bin/env python3
import glob
import json
import os
import re
import shutil
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTLIERS_PATH = os.path.join(DATA_DIR, "latest_outliers.json")
STRATEGIST_PATH = os.path.join(DATA_DIR, "top_for_strategist.json")
SHEETS_DIR = os.path.join(DATA_DIR, "contact_sheets")
TMP_DIR = os.path.join(DATA_DIR, "tmp")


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


def clean_vtt(vtt_path):
    if not vtt_path or not os.path.exists(vtt_path):
        return ""
    lines = []
    seen = set()
    with open(vtt_path, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
                continue
            if "-->" in line or line.isdigit():
                continue
            line = re.sub(r"<[^>]+>", "", line).strip()
            if line and line not in seen:
                seen.add(line)
                lines.append(line)
    return " ".join(lines)[:2500]


def extract_contact_sheet(video_path, out_jpg, duration_sec):
    dur = max(float(duration_sec or 24), 6.0)
    # Use 12 frames (4x3) for >60s explainers so cutaways & visual gags aren't missed; 6 frames (3x2) for <=60s
    if dur > 60.0:
        frames, tile, width = 12.0, "4x3", 320
    else:
        frames, tile, width = 6.0, "3x2", 360
    fps_val = frames / dur
    vf = f"fps={fps_val:.4f},scale={width}:-1,tile={tile}"
    cmd = [
        FFMPEG, "-y",
        "-i", video_path,
        "-vf", vf,
        "-frames:v", "1",
        "-update", "1",
        "-q:v", "4",
        "-loglevel", "warning",
        "-nostats",
        out_jpg,
    ]
    subprocess.run(cmd, check=False, timeout=45)
    return os.path.exists(out_jpg)


def download_video_for_frames(vid_id, url):
    out_tpl = os.path.join(TMP_DIR, f"{vid_id}.%(ext)s")
    for fmt in ["bv*[height<=720]/b[height<=720]", "best"]:
        cmd = YT_DLP_CMD + ["--no-warnings", "--no-update", "-f", fmt, "-o", out_tpl, url]
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=50)
        except subprocess.TimeoutExpired:
            pass
        vid_files = [
            fp for fp in glob.glob(os.path.join(TMP_DIR, f"{vid_id}.*"))
            if fp.endswith((".mp4", ".webm", ".mkv", ".mov"))
        ]
        if vid_files:
            return vid_files[0]
    return None


def download_transcript(vid_id, url):
    out_tpl = os.path.join(TMP_DIR, f"{vid_id}.%(ext)s")
    cmd = YT_DLP_CMD + [
        "--no-warnings", "--no-update",
        "--skip-download",
        "--write-auto-sub", "--write-sub",
        "--sub-lang", "en", "--sub-format", "vtt",
        "-o", out_tpl,
        url,
    ]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    except subprocess.TimeoutExpired:
        return ""
    vtt_files = glob.glob(os.path.join(TMP_DIR, f"{vid_id}*.vtt"))
    return clean_vtt(vtt_files[0]) if vtt_files else ""


def main():
    os.makedirs(SHEETS_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    top_n = cfg["outlier_rules"].get("top_n_for_visual_analysis", 4)

    if not os.path.exists(OUTLIERS_PATH):
        print("No latest_outliers.json found. Run shorts_researcher.py first.")
        return

    with open(OUTLIERS_PATH, "r", encoding="utf-8") as f:
        outliers = json.load(f)

    top_items = outliers[:top_n]
    results = []

    for item in top_items:
        vid_id = item["id"]
        url = item["url"]
        print(f"Extracting visual & transcript for {vid_id} ({item['channel']})...", flush=True)

        contact_jpg = os.path.join(SHEETS_DIR, f"{vid_id}.jpg")
        has_sheet = os.path.exists(contact_jpg)
        if not has_sheet:
            vid_path = download_video_for_frames(vid_id, url)
            if vid_path:
                has_sheet = extract_contact_sheet(vid_path, contact_jpg, item.get("duration_sec", 25))

        transcript = download_transcript(vid_id, url)

        for fp in glob.glob(os.path.join(TMP_DIR, f"{vid_id}*")):
            try:
                os.remove(fp)
            except Exception:
                pass

        enriched = dict(item)
        enriched["contact_sheet"] = f"data/contact_sheets/{vid_id}.jpg" if has_sheet else None
        enriched["transcript"] = transcript
        results.append(enriched)
        print(f"  -> contact_sheet={has_sheet}, transcript_len={len(transcript)}", flush=True)

    with open(STRATEGIST_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved {len(results)} items to {STRATEGIST_PATH}", flush=True)


if __name__ == "__main__":
    main()
