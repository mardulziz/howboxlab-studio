# Multi-Channel Content Production Rules (`~/Documents/CHANNEL/`)

## Mandatory Causal Escalation Storytelling Formula (All Channels & Niches)
Whenever writing a script, explainer, or scene breakdown for **any channel** under `~/Documents/CHANNEL/`:

0. **Zero "No Clue" Opening (Frame-0 Visual Contract, 0–4s):**
   - **NEVER** open with a motionless character in a distant wide shot or abstract setup (*"Suppose you want..."*).
   - Start at **0.00s** with a **Primitive Working Prototype ALREADY In-Action** that passes the **1-Second Mute Test** (viewers immediately know the character's goal without audio), paired with the hook pattern:
     *`"If you [primitive/absurd working version], you already have [END GOAL]. But [immediate relatable friction]."`*
1. **Never Introduce a New Fix Without Its Triggering Problem:**
   - Strictly follow the chain: **`Initial Problem → Attempt/Fix 1 → New Problem/Bottleneck → Fix 2 → New Problem/Bottleneck → ... → Payoff`**.
   - **NEVER** jump straight from one improvement to another (*"sekedar ganti cara"*). Every new tool, component, concept, or step MUST be earned by first showing the concrete problem left unsolved—or newly created—by the previous step.
2. **Problems Don't Always Have to Be Jokes:**
   - Triggering problems can be a relatable gag (e.g., neighbor's septic tank), a hard physical limit (e.g., suction pumps physically failing past ~25 ft), a structural failure, or a real-world bottleneck—as long as the viewer immediately feels *why* the next solution is necessary.
3. **4-Beat Final Solution, Full-Circle Mirror & CTA:**
   - **Title Riddle:** Frame the title & thumbnail as a counterintuitive *"Why?"* riddle answered at the climax.
   - **Visual Mechanism Swap:** Visually show *why* the previous fix failed AND *how* the final solution works inside a clear macro cutaway (physically replacing the old part with the new mechanism).
   - **Full-Circle Visual Mirror:** Close by showing the exact same character & goal from `0:00`, now succeeding effortlessly.
   - **Community Loop CTA:** End with the channel's signature open question (e.g., *"So... what should we build next?"*) to drive organic comments.

## Strict System Resource Guardrail (Blender / Heavy Renders)
- **NEVER** spawn more than **2 parallel Blender processes** (`max_render_workers <= 2`) at any time (including inside subagents). For partial/revision renders (< 500 frames), strictly use **1 single Blender process** to keep macOS RAM pressure in the green.

## Mandatory Pre-Production Visual Storyboard per Scene
Whenever pitching, planning, or presenting a new episode script / scene breakdown for **any channel** under `~/Documents/CHANNEL/`:

1. **Image + Text Together (No Text-Only Script Pitches):**
   - Never present a scene breakdown as text only. Every scene in the script **MUST** be accompanied by a **visual storyboard image** so the user can immediately visualize the framing, layout, and storytelling beat.
2. **Match Each Channel's Locked Visual DNA:**
   - Every storyboard frame must follow the target channel's locked Visual DNA (aspect ratio such as 9:16 Shorts or 16:9, background surface & color palette, typography feel, diagram/flowchart conventions, and platform UI safe zones like the clean bottom 25% for Shorts/Reels).
   - **Shorts Caption Safe-Zone Lock:** On `1080×1920` 9:16 videos, place subtitle/caption pills strictly above the bottom 25% UI zone (`Y <= 1440px` / `<= 75%`) so channel avatar, `@handle`, and title never overlap subtitles.
3. **Actual Camera Framing & Recognizable Assets (Rough, Not Static):**
   - Storyboard images are fast **pre-production layout & storytelling checks** (not final 3D art), **BUT** each frame MUST represent the **actual planned camera angle & framing** (e.g., world-scale diorama *Aerial Establishing Push-In* → *Tight Close-Up Cutaway* → *Impact Shot* → *Macro Detail* → *Hero Pull-Back*) rather than repeating one static angle.
   - Key hero machines/props must be recognizable as their real-world counterparts (never generic placeholder boxes).
4. **Carousel Review Gate Before Production:**
   - Present the full scene-by-scene storyboard in a markdown carousel artifact (`storyboard_<ep>.md`, 1 slide = 1 scene with its VO line + storyboard image) with `RequestFeedback: true`.
   - Wait for user approval or scene tweaks **before** generating final VO audio, coding full Motlab/Blender animations, or rendering video.
5. **Quota-Safe Generation:**
   - Do **NOT** fire 6–8 `image-generator` subagents in parallel (triggers 429/503 capacity/quota errors). Generate sequentially when using `image-generator`, or render instant local rough layout stills via `motlab stills` using the channel's own canvas engine (zero quota, 100% exact Visual DNA).

## Mandatory 4-Sided Safe Zone for All Text, Titles & Subtitles
For **every channel** under `~/Documents/CHANNEL/`, ALL text elements (headlines, labels, cards, and subtitles/transcripts) MUST stay strictly inside safe margins on **all 4 sides (Left, Right, Top, Bottom)** so nothing ever clips or gets covered by YouTube/Reels/TikTok UI overlays:

1. **Portrait 9:16 (`1080×1920` Shorts / Reels / TikTok):**
   - **Left & Right Margins:** Minimum **`120px–130px`** on BOTH sides (`maxTextWidth ≤ 820px` centered). Never let subtitles or headlines touch the edges or collide with right-side Like/Comment/Share buttons.
   - **Top Margin:** Minimum **`150px–180px`** clear at the top (avoid camera notch / top bar).
   - **Bottom Margin:** Keep the **bottom 25% (`y ≥ 1440px`)** completely clear of subtitles, captions, and critical text (reserved for channel handle, caption overlay, and progress bar).
2. **Landscape 16:9 (`1920×1080` Long-Form):**
   - **Left & Right Margins:** Minimum **`120px`** on both sides (`maxTextWidth ≤ 1680px`).
   - **Top & Bottom Margins:** Minimum **`90px`** top and **`120px`** bottom (clear of YouTube player scrubber bar).
3. **Mandatory Auto-Wrap / Width Clamping in Code:**
   - Subtitle/text renderers MUST measure text width (`measureText`) and **auto-wrap cleanly to 2 balanced lines** (or clamp scale) whenever a line exceeds `maxTextWidth`—never assume a single line will fit.
4. **Mandatory 100% Verbatim Word-by-Word Captions (1–3 Words per Chunk):**
   - On-screen kinetic captions MUST match the spoken VO **100% verbatim** — **NEVER** omit or paraphrase spoken words when breaking text into shorter chunks.
   - Display captions in compact **1–3 word chunks** with **word-by-word staggered pop-in animation** so every pill stays narrow, punchy, and well inside the left/right safe margins.

## Mandatory First-Preview Review Package (Bilingual Transcript Table)
Whenever delivering the **first Motlab preview link** (`http://127.0.0.1:4173/...`) for any episode across **all channels** under `~/Documents/CHANNEL/`:
1. Always include a **Timestamped English–Indonesian Transcript Table** (`Timestamp | Scene | English VO (Verbatim) | Terjemahan Indonesia`) directly alongside the preview link so the user can immediately verify narration meaning, caption completeness, and visual timing in one pass.

## Mandatory Dedicated Custom Thumbnail (NEVER Grab Raw Video Frames)
For **every episode** across **all channels** under `~/Documents/CHANNEL/`:

1. **Dedicated Thumbnail Design Only (NO Raw Scene Grabs):**
   - **NEVER** reuse or export a raw frame straight from an animation scene (`scenes/01-*.html`) as the YouTube thumbnail.
   - Always build a **dedicated thumbnail file** (e.g. `episodes/<ep>/thumbnail_<ep>_1080x1920.html` → `.png` for Shorts, or `1280×720` / `1920×1080` for Long-Form) engineered specifically for high click-through rate (CTR) on small mobile screens.
2. **High-CTR Thumbnail Composition Rules:**
   - **Bold 3–5 Word Hook Headline:** Large, unmistakable typography legible even at 150px feed width, with high-contrast focal highlight (e.g., Amber/Red accent matching the channel's Visual DNA).
   - **Single Iconic Visual Metaphor / Contrast:** Clean, uncluttered hero focal graphic (e.g., before/after contrast, emotional close-up, or bold visual hook) — NEVER dense flowcharts or tiny subtitle text.
   - **Safe Zone & Clean Framing:** Respect 4-sided safe margins and zero raw subtitle clutter.
3. **Preview Before Upload:**
   - Present the dedicated thumbnail image to the user (or replace it on YouTube via `thumbnails().set()` if already uploaded) so the user can approve the thumbnail before publishing.

## Mandatory Outlier Context & False-Positive Gate
Whenever reviewing, scoring, or recommending outlier videos (from Outlier Radar, Google Sheets, or YouTube links) for a new episode across **all channels** under `~/Documents/CHANNEL/`:

1. **Inspect Actual Video Context First (NEVER Judge by Title or Multiplier Alone):**
   - Always inspect the candidate's `contact_sheet` and `transcript` before recommending it.
   - If the contact sheet is missing, unclear, or lacks enough storytelling context for a top candidate, download the video via `yt-dlp` to a temporary scratch folder and inspect the `.mp4` directly via `read_file` before pitching it.
2. **Mandatory 3-Point Sanity Check & Auto-Reject False Positives:**
   Before recommending any outlier, explicitly verify:
   - **True Viral Driver:** Did the video go viral because of *real curiosity about the actual mechanism, fact, or insight* matching the channel's niche—or because of *absurd meme/parody gags, shitpost comedy, emotional music edits, or clickbait*?
   - **DNA Alignment (Reject Meme/Parody False Positives):** Automatically **REJECT** any outlier whose multiplier was driven by a gag/parody rather than real substance (e.g., a video titled *"How Electrical Outlets Work"* that is actually a hamster-wheel comedy meme validates the joke, NOT a real engineering explainer). Never force-twist a comedy meme outlier into a serious explainer and claim its multiplier still applies.
   - **Concrete Visualizability:** Confirm that the real underlying mechanism or story can be staged clearly with **tangible, observable visual cause-and-effect** (physical load, fluids, mechanical motion, clear visual contrast) rather than purely invisible/abstract phenomena.
3. **Channel Pillar & Grid Variety Check:**
   - Cross-check the candidate against the last 2–3 episodes on the channel so the feed avoids repetitive back-to-back sub-themes (e.g., 3 water/plumbing topics in a row) unless intentionally planned as a series.

## User-First Data Delivery & Zero-Friction UX Rules
Apply these rules in **every interaction** across all channels under `~/Documents/CHANNEL/`:

1. **Always Provide Clickable Direct Links on EVERY Suggestion & Reference (NEVER Bare Text/Backticks):**
   - Every web URL, track, video, dashboard, or suggestion MUST be a clickable Markdown link (`[Clear Label](https://...)`), and every local file/folder MUST be linked via `[filename](file:///...)`—**NEVER** wrap URLs in backticks and never leave suggested options/files unlinked even in short follow-up replies, so the user never has to scroll up, copy-paste, or search manually.
2. **Open Logged-In Pages Directly in Desktop Chrome + Pre-Copy Inputs:**
   - Whenever the user needs to view or act on a logged-in Google/YouTube page (Google Sheets, Apps Script, YouTube Studio, Cloud Console, or reference YouTube Shorts), launch it directly in their **desktop Google Chrome** (`Start-Process "chrome.exe" <url>` on Windows / `open -a "Google Chrome" <url>` on macOS) so they never hit an unauthenticated internal browser pane.
   - Whenever a manual step requires pasting code, commands, or text, pre-copy it to the clipboard (`Set-Clipboard` / `pbcopy`) so it is ready for `Ctrl+A` → `Ctrl+V`.
3. **Executive Summary First (15-Second Read, No Raw Data Dumps):**
   - When presenting research, outlier radar, or analytics, lead with a **short, scannable executive summary** directly in chat (Top 3–4 winners + clear takeaway) rather than dumping long raw lists. Put full raw datasets into Google Sheets / CSV and link directly to the tab.
4. **Check Connected APIs & Tools First Before Asking the User:**
   - Never ask the user for stats, sheet contents, or file data that can already be checked via connected APIs, plugins (`gsheets`, YouTube Data API), or local files. Inspect first, then report findings.
5. **Auto-Deliver Curated Picks to Clickable Google Sheets Tabs:**
   - When scouting or shortlisting outlier candidates, push the curated winners directly to the user's Google Sheet (`Duplication_Blueprints` / `US_Tech_Radar`) with clickable URLs so the user can review and click in one place.
6. **Show Real Visuals Natively (Blender + Motlab Only for 3D Channels):**
   - For visual/lookdev/design choices, proactively show **side-by-side visual comparisons** rendered natively in local **Blender + Motlab** rather than text-only descriptions or external `image-generator` APIs.

## Mandatory 4-Agent Content Intelligence & Direct Sheets Pipeline (All Channels)
For **every channel** under `~/Documents/CHANNEL/`, topic research, pivot evaluation, storytelling decoding, and background music selection MUST follow this **4-Agent Pipeline** backed by a unified **3-Tab Google Sheets Database**:

1. **Agent 1 — `market-scout` (Macro Market & Pivot Radar, Strict `< 30 Days`):**
   - Scans rising niches across the target market (e.g. `US` / `ID`)—**including niches OUTSIDE the channel's current focus**—so the user can evaluate weekly whether the current channel has strong market pull or warrants a pivot / 2nd channel.
   - Always cite data dates/windows explicitly and validate macro claims against **`< 30 days`** live platform velocity (`publishedAfter` ≤ 30 days).
   - Logs weekly verdicts to the **`Market_Radar`** tab.

2. **Agent 2 — `shorts-researcher` (Outlier Finder & Hard-Data Validator, `< 30 Days`):**
   - Acts as the **hard-data validator** for Scout hypotheses using YouTube Data API v3 (`regionCode` + `publishedAfter` ≤ 30 days) and `yt-dlp`.
   - Computes real `views`, `channel_median` (last 15 uploads), `outlier_multiplier` (`≥ 3.0×`), and `sub_multiplier` (`≥ 5.0×`). Hypotheses that fail real view/multiplier thresholds are automatically discarded.
   - Logs validated winners to the **`Outlier_Log`** tab.

3. **Agent 3 — `story-decoder` (Transcript & Visual Craft Decoder):**
   - Extracts English/local VTT transcripts + `ffmpeg` 3×2 visual contact sheets for the top validated outliers.
   - Filters out false positives (reposted clips, meme/parody gags) and decodes winning storytelling mechanics: hook language (simple human language vs jargon), pacing (seconds per cut), format (VO narration vs no-VO visual comparison), and comment/share triggers.
   - Translates winning mechanics into channel-native production blueprints and logs them to the **`Blueprints`** tab.

4. **Agent 4 — `music-scout` (Viral Music & Monetization Safety Scout):**
   - Identifies trending emotional/viral background music moods & BPMs matching the winning outlier vibe.
   - **Strict Monetization Safety Audit:**
     - Commercial viral tracks embedded in API-uploaded MP4s = **Content ID risk / 0% revenue** (FORBIDDEN).
     - Commercial tracks added via in-app Shorts picker = **50%–66% Shorts pool revenue cut** (warn user explicitly).
     - **Default Standard (100% Revenue / 0% Cut):** Recommend **YouTube Audio Library (No Attribution Required)** or verified royalty-free tracks with exact mixing dB/EQ targets under VO.

5. **Direct Google Sheets API v4 Standard (NO Manual Apps Script Copy-Paste):**
   - Connect every channel's research client (`research/sheet_client.py`) directly via **Google Sheets API v4** (`https://www.googleapis.com/auth/spreadsheets`) using the channel's OAuth client credentials.
   - Automatically create and maintain the 3 standardized tabs with bold frozen headers: **`Market_Radar`**, **`Outlier_Log`**, and **`Blueprints`**.
