# HOWBOXLAB (`@howboxlab`) — Directorial Taste, Visual DNA v2.0, Storyboard Gate & US Tech Scout Rules
*(Channel-specific rules extending `../GEMINI.md` — upgraded from Ep 1–2 real analytics & US outlier audit)*

## 1. Locked Visual DNA v2.0 — Zero-Mascot PBR Cutaway (Starting Ep03+)
*(Visual DNA v1 Playmobil mascot archived cleanly in `_sync/archive/VISUAL_DNA_V1_BACKUP.md` — do NOT inject v1 mascot into Ep03+ unless explicitly requested.)*
- **Zero Cartoon Mascot in Video (US Adult Engineering Standard):** Let the **Diorama Cutaway Box & Real-World Hero Machinery** be the sole visual star (0% Playmobil/cartoon characters in video, validated by 7/7 winning 60s+ US 3D engineering outliers such as *So You Built* & *The Building Box*). Preserve HOWBOXLAB's signature **Diorama → Macro Close-Up → Medium → Pull-Back** camera grammar.
- **Real-World PBR Hero Machinery & Adaptive Context Studio:**
  - Never use placeholder boxes or cartoon props for real machines. Render in **Blender 5.3+ EEVEE with Raytracing ON (`use_raytracing = True`), 32 TAA samples, `AgX - Punchy`**, machined metallic/PBR micro-textures (brushed steel, brass, copper, ruby, glass, concrete), and crisp directional shadows.
  - **Adaptive Context Backdrop:** Use **Warm Editorial Studio** (`#E7DFD1` + crisp directional shadows) as the primary studio for outdoor/civil topics AND high-contrast metallic precision devices (brass/steel/ruby/blued steel), or **Dark Charcoal Lab** (`#14171C` + cyan/warm rim light) when dark contrast better isolates glowing/electronic internals.
- **100% Native Blender + Motlab Only (NEVER Use `image-generator` API):** Never call Google's `image-generator` API for HOWBOXLAB lookdev, visual comparisons, or storyboards. Always render directly in local **Blender + Motlab** so visuals are 100% faithful to our real 3D engine with zero API quota/503 errors.
- **Intuitive Color Coding:** Clean/drinking water starts **bright cyan-blue**; murky/contaminated water turns **olive-green** ONLY after contamination hits.

## 2. Mandatory Production Gate — Storyboard Review First (Before Animation)
For **every new episode**, NEVER jump straight into generating VO/SFX or rendering full animated Blender/Motlab scenes without visual storyboard & script approval first:
1. **Step 1 — Static 3D Blender Storyboard Per Scene (NO Animation Yet):**
   - Render **1 static Blender 5.3 EEVEE PBR image per scene** (`episodes/<ep>/storyboard/frames/scene_01.png`, `scene_02.png`, ...) plus a clean contact sheet / carousel review artifact (`storyboard_<ep>.md`) so the user can clearly picture what each scene discusses and how it is visualized (camera angle, PBR hero mechanism, callout placement, and Dark Charcoal vs. Warm Editorial lighting).
2. **Step 2 — Bilingual Script Per Scene (English + Bahasa Indonesia):**
   - Always provide the complete scene-by-scene script in **BOTH English (final VO/subtitle wording) and Bahasa Indonesia (translation/meaning)** alongside the storyboard images, showing what each scene talks about and its visual description.
3. **Step 3 — Explicit Approval Gate:**
   - Stop and wait for the user's explicit approval (or revision notes) on both the bilingual script and per-scene storyboard images BEFORE generating VO/SFX or rendering full 1,440-frame animation.
4. **Override Note:**
   - This rule strictly overrides the generic `motlab` skill's "no storyboard step" default.

## 3. Strict Visual-to-VO Synchronization & Physical Realism
- **Zero Premature Reveals:** Never show the next problem/part (e.g. septic tank, dirty leaks, slotted screen) before the exact VO timestamp mentions it.
- **Brief Exposure Highlight Pulse:** When calling out a specific object/hole in VO, pulse a subtle brief spotlight/exposure highlight (`~0.8s`) so the viewer's eye locks on instantly.
- **Physical Conservation & Clean Geometry:**
  - When liquid flows from Tank A to Pit B, Tank A's level must visibly drop while Pit B rises; when dirt collapses, earth volume must visibly recede.
  - **Zero Z-Fighting / Zero Blinking Surfaces:** Enforce a strict non-overlapping Y/Z depth ladder (`>= 0.04m` clearance between strata, cutaway cavities, pipes, and foreground props), and always call `transform_apply(location=False, rotation=False, scale=True)` on animated boxes.
  - **100% 3D-Tracked Callouts Only:** Every callout dot must come from Blender `world_to_camera_view` per frame (never static screen-space overlays).
- **100% Physical & Engineering Connectivity (Zero Floating / Clipping Parts):**
  - Every moving part in a 3D mechanism MUST be visibly and physically connected in an unbroken, traceable power chain: exact mathematical pitch-circle spacing between meshing gears (zero tooth interpenetration), visible shafts/arbors/coaxial hubs driving hands or outputs, and real mechanical anchors (collets, studs, bridges/cocks) holding springs and pivots to the frame.
  - **Mandatory Macro Junction QA Before Full Render:** Before rendering a full 1,400+ frame sequence, render and visually inspect macro close-up stills of every critical mechanical junction (gear meshes, escapement/linkage contact, spring anchors, output hubs) to confirm zero clipping and zero floating parts.

## 4. Pacing, Audio, Caption & Motlab Preview Standards
- **2–4s Shot Rhythm + Micro-Comedy Beats:** Change camera framing every 2–4 seconds; include brief celebratory/fake-ending beats before the next twist.
- **VO, Foley & Subtle BGM Hygiene:**
  - Rami (`gemini-3.8-flash-tts`, `v1beta` API, `temp=1.0`); always inspect & trim trailing audio artifacts cleanly.
  - Tactile Foley SFX calibrated to `mean_volume ≈ -45 dB`, `max_volume ≤ -22.5 dB`, `project.json` mix `volume: 0.48`.
  - **Subtle YouTube Audio Library BGM:** Source 100% monetizable BGM via `music-scout` (YouTube Audio Library; include CC-BY attribution in `description.txt` if required), apply vocal-pocket EQ (`highpass=90`, `-3 dB @ 900 Hz`, `lowpass=12000`, `-16 LUFS`), and mix very softly at **`volume: 0.06`** in `project.json` so it supports mood without ever competing with VO or Foley.
- **100% Verbatim Boxless 1-Line Captions:** 1–3 words per beat, single-color crisp white with subtle dark stroke/shadow (no heavy pill boxes cluttering 3D machinery), inside 4-sided safe margins (`left/right >= 130px`, `bottom 25% clear`).
- **Motlab Smooth Preview Proxy + Lossless Render:** Generate `540×960` JPEG proxies (`frames_<ep>_preview/`, with `?v=N` cache-busting) for smooth live preview (`motlab start --foreground`), while switching automatically to full `1080×1920` lossless PNGs when `S >= 0.99 && window.top === window` during final `motlab render`.
- **Shorts Thumbnail Pro-Trick:** Append 1 single frame (`1/24s`) of the Dedicated Custom Thumbnail at the very end of the upload `.mp4` (using `libx264` if local NVENC API version mismatches) so it can be selected directly as the Shorts Cover in the YouTube Studio mobile app.

## 5. HOWBOXLAB-Specific 4-Agent Scout Override (US Shorts Technology & Engineering Only)
Unlike general/exploratory channels (such as `HOWWEREWIRED`), **HOWBOXLAB** has a locked **3D Engineering & Technology Cutaway** identity:
1. **Agent 1 (`market-scout` — US Shorts Technology Radar, `< 30 Days`):**
   - **DO NOT** scan unrelated general niches (psychology, drama, lifestyle, generic weird history).
   - Exclusively scout **which specific technologies, machines, infrastructures, devices, and physical mechanisms are currently getting the highest views & velocity on US YouTube Shorts (`regionCode=US`, `< 30 days`)** across 4 HOWBOXLAB pillars:
     1. **Everyday Tech & Infrastructure** (`howitworks`, `howthingswork`, `homeengineering`, `electricalengineering`, `plumbing`, `hvac`)
     2. **Civil & Heavy Engineering** (`civilengineering`, `construction`, `megaprojects`, `machinery`, `heavyequipment`)
     3. **Mechanical & Device Cutaways** (`mechanicalengineering`, `engineeringexplained`, `3danimation`, `manufacturing`, `physics`)
     4. **Emerging Hardware & Future Tech** (`robotics`, `aerospace`, `evtech`, `technology`, `techfacts`)
2. **Agent 4 (`music-scout` — Subtle YouTube Audio Library BGM + Tactile Foley):**
   - Scout 100% monetizable **YouTube Audio Library** tracks (prefer No Attribution Required, or log exact CC-BY credit for `description.txt`), EQ with a vocal pocket, and mix softly at **`0.06`** under calibrated tactile mechanical Foley (`0.48` mix).
