# HOWBOXLAB (`@howboxlab`) — Directorial Taste, Visual DNA, Anti-Pattern Bible & US Tech Scout Rules
*(Channel-specific rules extending `../GEMINI.md` — synthesized from Episode 1 & Episode 2 real review revisions)*

## 1. Locked Character & Asset Fidelity
- **Exact Ep 1 Explorer Mascot Only:** Always reuse the exact smooth-shaded vinyl head (`Head_Vinyl`, white eye catchlights, brown torus smile, 4 hair bangs, mustard beanie + cuff, olive overalls, crossbody leather satchel, seamlessly joined arms). Never simplify or facet the head.
- **Keep Mascot Head Near Vertical Center Line:** In opening/medium shots, keep the mascot's head comfortably centered near the vertical middle third (never riding near or clipped by the top edge).
- **Real-World Hero Machinery Only:** Never use placeholder boxes for real machines (e.g. drill rigs, pumps, valves, hinges). Model recognizable real-world anatomy + open cutaway windows showing moving internal parts (spinning impellers, in-pipe fluid flow, valves).
- **Intuitive Color Coding:** Clean/drinking water starts **bright cyan-blue**; murky/contaminated water turns **olive-green** ONLY after contamination hits.

## 2. Strict Visual-to-VO Synchronization & Physical Realism
- **Zero Premature Reveals:** Never show the next problem/part (e.g. septic tank, dirty leaks, slotted screen) before the exact VO timestamp mentions it.
- **Brief Exposure Highlight Pulse:** When calling out a specific object/hole in VO, pulse a subtle brief spotlight/exposure highlight (`~0.8s`) so the viewer's eye locks on instantly.
- **Physical Conservation & Clean Geometry:**
  - When liquid flows from Tank A to Pit B, Tank A's level must visibly drop while Pit B rises; when dirt collapses, earth volume must visibly recede.
  - **Zero Z-Fighting / Zero Blinking Surfaces:** Enforce a strict non-overlapping Y/Z depth ladder (`>= 0.04m` clearance between strata, cutaway cavities, pipes, and foreground props), and always call `transform_apply(location=False, rotation=False, scale=True)` on animated boxes.
  - **100% 3D-Tracked Callouts Only:** Every callout dot must come from Blender `world_to_camera_view` per frame (never static screen-space overlays).

## 3. Pacing, Audio & Caption Standards
- **2–4s Shot Rhythm + Micro-Comedy Beats:** Change camera framing every 2–4 seconds; include brief celebratory/fake-ending beats before the next twist.
- **VO & Audio Hygiene:** Rami (`gemini-3.8-flash-tts`, `v1beta` API, `temp=1.0`); always inspect & trim trailing audio artifacts cleanly; calibrate tactile Foley SFX to `mean_volume ≈ -45 dB`, `max_volume ≤ -22.5 dB`, `project.json` mix `volume: 0.48`.
- **100% Verbatim 1–3 Word Staggered Captions:** Never omit spoken words; keep pills compact inside 4-sided safe margins (`left/right >= 130px`, `bottom 25% clear`).
- **Shorts Thumbnail Pro-Trick:** Optionally append 1 single frame (`1/24s`) of the Dedicated Custom Thumbnail at the very end of the `.mp4` so it can be selected directly as the Shorts Cover in the YouTube Studio mobile app.

## 4. HOWBOXLAB-Specific 4-Agent Scout Override (US Shorts Technology & Engineering Only)
Unlike general/exploratory channels (such as `HOWWEREWIRED`), **HOWBOXLAB** has a locked **3D Engineering & Technology Cutaway** identity:
1. **Agent 1 (`market-scout` — US Shorts Technology Radar, `< 30 Days`):**
   - **DO NOT** scan unrelated general niches (psychology, drama, lifestyle, generic weird history).
   - Exclusively scout **which specific technologies, machines, infrastructures, devices, and physical mechanisms are currently getting the highest views & velocity on US YouTube Shorts (`regionCode=US`, `< 30 days`)** across 4 HOWBOXLAB pillars:
     1. **Everyday Tech & Infrastructure** (`howitworks`, `howthingswork`, `homeengineering`, `electricalengineering`, `plumbing`, `hvac`)
     2. **Civil & Heavy Engineering** (`civilengineering`, `construction`, `megaprojects`, `machinery`, `heavyequipment`)
     3. **Mechanical & Device Cutaways** (`mechanicalengineering`, `engineeringexplained`, `3danimation`, `manufacturing`, `physics`)
     4. **Emerging Hardware & Future Tech** (`robotics`, `aerospace`, `evtech`, `technology`, `techfacts`)
2. **Agent 4 (`music-scout` — Zero-BGM Foley Override):**
   - HOWBOXLAB uses **Zero Continuous BGM** (pure tactile mechanical Foley SFX calibrated to `-45 dB` mean / `0.48` mix). Skip viral music scouting and note key tactile Foley cues instead.
