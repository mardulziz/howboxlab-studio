#!/usr/bin/env python3
"""Full 60.0s Tactile Foley SFX for HOWBOXLAB Episode 2 (zero continuous BGM, sits cleanly under Rami VO).
Synced directly to `episodes/ep02/audio/vo_ep02_final.wav` (59.93s):
  - Scene 1 ( 3.2 -  6.5s): Shovel crunches + wet mud seep
  - Scene 2 ( 8.5 - 14.5s): Bubbly septic leach drips + dry comic bloop
  - Scene 3 (18.0 - 19.8s): Loud metallic CLANG on granite bedrock + springy steel bend
  - Scene 4 (21.5 - 29.1s): Heavy rotary rig diesel rumble + granite grind + compressed-air blast
  - Scene 5 (32.0 - 36.5s): Loose gravel/sand wall collapse + wet shaft trickle
  - Scene 6 (37.2 - 43.2s): Metallic casing slide-clunk + thick grout pour + slotted screen lock
  - Scene 7 (44.5 - 49.0s): Surface pump dry sputter-cough + vacuum hiss stall
  - Scene 8 (49.8 - 54.6s): Submersible electric hum + pressurized water surge up riser pipe
  - Scene 9 (55.2 - 59.5s): Crisp brass tap turn + refreshing crystal-clear glass pour + happy clink
"""
import os
import wave
import numpy as np
from scipy.signal import butter, filtfilt

SR = 44100
DUR = 60.0
N = int(SR * DUR)
rng = np.random.default_rng(42)
mix = np.zeros(N, dtype=np.float32)


def add_band_noise(t0, t1, lo, hi, amp, attack=0.08, release=0.12):
    s, e = max(0, int(t0 * SR)), min(N, int(t1 * SR))
    if e <= s:
        return
    L = e - s
    n_raw = rng.normal(0, 1, L).astype(np.float32)
    b, a = butter(3, [lo / (SR / 2), hi / (SR / 2)], btype="band")
    sig = filtfilt(b, a, n_raw)
    lt = np.linspace(0, L / SR, L, endpoint=False)
    env = np.clip(lt / max(attack, 0.01), 0, 1) * np.clip((lt[-1] - lt) / max(release, 0.01), 0, 1)
    mix[s:e] += amp * sig * env


def add_chirp(t0, dur, f0, f1, amp, decay=None):
    s = max(0, int(t0 * SR))
    L = int(dur * SR)
    if s + L >= N:
        return
    lt = np.linspace(0, dur, L, endpoint=False)
    phase = 2 * np.pi * (f0 * lt + 0.5 * (f1 - f0) * (lt ** 2) / dur)
    env = np.exp(-lt / decay) if decay else (np.sin(np.pi * lt / dur) ** 1.4)
    mix[s:s + L] += amp * np.sin(phase) * env


# Scene 1: Shovel digs (3.4s, 4.4s, 5.4s) + wet mud seep
for dt in [3.4, 4.4, 5.4]:
    add_band_noise(dt, dt + 0.30, 180, 1700, 0.22, 0.02, 0.16)
    add_chirp(dt, 0.16, 125, 58, 0.13, decay=0.05)
add_band_noise(5.5, 6.6, 300, 1200, 0.09, 0.15, 0.20)

# Scene 2: Septic leach drips & comic bubbles (9.0 - 14.5s)
for bt in [9.2, 10.4, 11.7, 12.8, 13.8]:
    add_chirp(bt, 0.14, 240, 520, 0.11, decay=0.06)
add_band_noise(9.0, 14.4, 380, 1600, 0.06, 0.2, 0.3)

# Scene 3: Metallic CLANG on solid granite bedrock (18.05s) + springy bend twang
add_chirp(18.05, 0.45, 1680, 1620, 0.18, decay=0.12)
add_chirp(18.05, 0.38, 2540, 2480, 0.13, decay=0.09)
add_band_noise(18.05, 18.28, 800, 4200, 0.24, 0.01, 0.14)
add_chirp(18.25, 0.42, 340, 190, 0.14, decay=0.16)

# Scene 4: Rotary Drill Rig diesel rumble + granite chewing + compressed air blast (21.5 - 29.1s)
add_band_noise(21.4, 29.1, 65, 220, 0.16, 0.25, 0.25)
add_band_noise(23.2, 29.1, 450, 2400, 0.14, 0.20, 0.20)
for gt in np.arange(23.5, 29.0, 0.45):
    add_chirp(gt, 0.12, 190, 95, 0.08, decay=0.04)

# Scene 5: Aquifer burst (29.4s) + loose dirt wall collapse (32.2 - 36.6s)
add_band_noise(29.3, 31.4, 500, 2800, 0.13, 0.15, 0.25)
for ct in [32.3, 33.1, 34.0, 34.9, 35.7]:
    add_band_noise(ct, ct + 0.38, 100, 720, 0.18, 0.02, 0.22)
    add_chirp(ct, 0.20, 95, 45, 0.14, decay=0.06)

# Scene 6: Metallic casing slide (37.2s) + thick grout pour (39.5 - 41.8s) + lock click (42.2s)
add_chirp(37.2, 0.90, 520, 310, 0.11, decay=0.35)
add_band_noise(37.2, 38.8, 300, 1400, 0.11, 0.10, 0.25)
add_band_noise(39.4, 41.8, 180, 950, 0.12, 0.20, 0.25)
add_chirp(42.2, 0.12, 920, 680, 0.14, decay=0.04)

# Scene 7: Surface suction pump dry sputter-cough & stall (44.8 - 49.0s)
for st in [45.0, 45.7, 46.5, 47.4, 48.2]:
    add_band_noise(st, st + 0.22, 600, 2600, 0.16, 0.02, 0.10)
    add_chirp(st, 0.18, 220, 110, 0.12, decay=0.07)

# Scene 8: Submersible pump electric hum + pressurized cyan surge upward (49.8 - 54.7s)
add_chirp(49.8, 4.8, 118, 122, 0.08, decay=None)
add_band_noise(50.4, 54.8, 650, 3600, 0.13, 0.25, 0.25)

# Scene 9: Brass tap turn (55.2s) + refreshing glass pour (55.5 - 58.6s) + happy glass clink (58.8s)
add_chirp(55.15, 0.12, 1150, 880, 0.11, decay=0.04)
add_band_noise(55.4, 58.6, 850, 4400, 0.14, 0.15, 0.25)
add_chirp(58.85, 0.35, 2850, 2820, 0.12, decay=0.11)

# Calibrate loudness strictly to locked standard (HOWWEREWIRED/GEMINI.md):
# Target: mean_volume ~ -45.0 dB, max_volume <= -22.5 dB
peak = float(np.max(np.abs(mix))) + 1e-6
mix = mix / peak
# Target max peak around -23.0 dB (~0.0708), then verify with ffmpeg volumedetect
MASTER_GAIN = 0.068
mix = mix * MASTER_GAIN
pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)

out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx_ep02.wav")
with wave.open(out_path, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())

print(f"Generated {out_path} ({DUR:.1f}s)")
