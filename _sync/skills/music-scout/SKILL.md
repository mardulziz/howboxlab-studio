---
name: music-scout
description: >-
  Scout, verify, fetch, EQ-process, and mix 100%-monetizable emotional background music
  (YouTube Audio Library — No Attribution Required) for Shorts/videos. Use whenever the
  user asks to run the music scout, pick/recommend BGM for an episode, or download and
  mix a chosen BGM track into a Motlab project.json.
---

# Music Scout — 100% Monetizable BGM Workflow

End-to-end runbook for scouting, verifying, fetching, processing, and mixing background music that stays 100% monetizable (0% Shorts Music Pool cut, zero Content ID risk) and sits cleanly under voiceover narration.

## 1. Analyze Episode Emotional Arc & Real VO Timestamps
1. Read the episode script (`script_epXX.txt`), actual word-level VO timestamps (`audio/vo_epXX_jori.json`), and channel mix rules (`GEMINI.md`).
2. Never rely on draft/storyboard duration estimates — always use the **real VO duration** to map:
   - **Hook entry** (`0:00`)
   - **Body / tension bed**
   - **Exact emotional payoff swell window** (typically starting in the natural breath right before the final emotional turn, holding ~6–7s)
   - **Outro fade-out** (last `2.0s` of the episode)

## 2. Scout & Verify Top 3 Tracks (100% Monetizable Only)
- Restrict recommendations strictly to **YouTube Audio Library — No Attribution Required** (or verified CC0/Public Domain).
- Verify track titles, artists, moods, and durations via web search (never invent track names).
- Match sonic space to calm narration: sparse felt solo piano, intimate strings, or minimal ambient pad (`65–78 BPM`) that leaves the `300 Hz – 2.5 kHz` vocal pocket clean.
- Present Top 3 picks in a concise table with: Rank, Title & Artist, Mood/BPM, `recommended_offset_sec` (`-ss`), and why it fits — plus a clickable link to YouTube Studio Audio Library.

## 3. Autonomous Fetch, Vocal-Pocket EQ & Payoff Swell
Once the user picks a track (e.g., `"pakai Night Snow"`), execute end-to-end without making the user manually download:
1. Locate the official artist / YouTube Audio Library upload via `yt-dlp`:
   ```powershell
   yt-dlp --no-warnings --flat-playlist --print "%(id)s | %(duration)s | %(channel)s | %(title)s" "ytsearch5:<Title> <Artist>"
   ```
2. Verify uploader & exact duration match, then extract raw WAV into `episodes/<ep>/audio/bgm_<slug>_raw.wav`.
3. Build `episodes/<ep>/audio/bgm_epXX_bed.wav` with FFmpeg (`-ss <offset>`, `-t <real_dur>`):
   - `highpass=f=90` (remove mud)
   - `equalizer=f=900:t=q:w=0.6:g=-3` (carve 300 Hz–2.5 kHz vocal pocket)
   - `lowpass=f=12000` (soft warm top end)
   - `loudnorm=I=-16:TP=-3.5:LRA=11`
   - Baked `+2.5 dB` (`1.3335x`) payoff swell at `[SWELL_START, SWELL_END]` + `0.6s` fade-in + `2.0s` fade-out + `alimiter=limit=0.89`.
4. Verify with `ffmpeg -i audio/bgm_epXX_bed.wav -af volumedetect -f null NUL`.

## 4. Wire Into Motlab `project.json`
Add the processed bed to `project.json` `"audio"` alongside VO (`1.0`) and calibrated SFX (`0.48` at `-45 dB` mean):
```json
{ "file": "audio/bgm_epXX_bed.wav", "start": 0, "volume": 0.14 }
```
Provide clickable links to the updated `project.json`, the processed WAV, and the live Motlab viewer URL for ear-check.
