#!/usr/bin/env python3
"""Full 60.0s Tactile Foley SFX for HOWBOXLAB Pilot #1 (zero continuous BGM, sits cleanly under Rami VO)."""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
DUR = 60.0
N = int(SR * DUR)
rng = np.random.default_rng(101)
mix = np.zeros(N, dtype=np.float32)


def add_band_noise(t0, t1, lo, hi, amp, attack=0.1, release=0.15):
    s, e = int(t0 * SR), min(N, int(t1 * SR))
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
    s = int(t0 * SR)
    L = int(dur * SR)
    if s + L >= N:
        return
    lt = np.linspace(0, dur, L, endpoint=False)
    phase = 2 * np.pi * (f0 * lt + 0.5 * (f1 - f0) * (lt ** 2) / dur)
    env = np.exp(-lt / decay) if decay else (np.sin(np.pi * lt / dur) ** 1.4)
    mix[s:s + L] += amp * np.sin(phase) * env


# Beat 1: Shovel digs (2.25s, 2.95s) + garden hose filling (3.55-5.85s)
for dt in [2.25, 2.95]:
    add_band_noise(dt, dt + 0.30, 180, 1600, 0.22, 0.02, 0.18)
    add_chirp(dt, 0.18, 120, 55, 0.14, decay=0.05)
add_band_noise(3.55, 5.85, 650, 3400, 0.10, 0.12, 0.18)

# Beat 2: Water draining & mud wall collapse (8.3-12.1s)
add_band_noise(8.3, 10.6, 220, 1100, 0.11, 0.2, 0.3)
for mt in [10.55, 11.15, 11.65]:
    add_band_noise(mt, mt + 0.35, 90, 650, 0.18, 0.02, 0.22)
    add_chirp(mt, 0.22, 95, 42, 0.15, decay=0.07)

# Beat 3: Steel rebar metallic clanks (13.9-15.6s) + concrete spray (16.2-18.3s)
for rt in [13.95, 14.65, 15.30]:
    add_chirp(rt, 0.28, 1480, 1420, 0.09, decay=0.09)
    add_chirp(rt, 0.28, 2210, 2180, 0.06, decay=0.07)
add_band_noise(16.2, 18.3, 400, 2600, 0.11, 0.15, 0.20)

# Beat 4: Sandpaper scrape + comedic OUCH hops (21.9-24.3s)
add_band_noise(20.6, 22.4, 1400, 5200, 0.08, 0.10, 0.15)
for ot in [21.95, 22.65, 23.35]:
    add_chirp(ot, 0.12, 520, 880, 0.11)

# Beat 5: Smooth plaster glide (25.2-28.0s) + tile shimmer + refill water (28.85-30.40s) + fake-out clink (31.3s)
add_band_noise(25.2, 28.0, 500, 2000, 0.07, 0.15, 0.20)
add_chirp(28.2, 0.25, 1200, 1850, 0.08, decay=0.09)
add_band_noise(28.85, 30.40, 650, 3200, 0.10, 0.15, 0.20)
add_chirp(31.30, 0.22, 2450, 2440, 0.07, decay=0.05)

# Beat 6: 3-day Sun/Moon timelapse swooshes (33.3, 34.4, 35.5s) + swamp mosquito buzz (35.5-39.2s)
for sw in [33.30, 34.40, 35.50]:
    add_band_noise(sw, sw + 0.45, 280, 1400, 0.10, 0.14, 0.20)
    add_chirp(sw, 0.35, 320, 620, 0.045)
s, e = int(35.5 * SR), int(39.2 * SR)
lt = np.linspace(0, (e - s) / SR, e - s, endpoint=False)
buzz_env = np.clip(lt / 0.4, 0, 1) * np.clip((lt[-1] - lt) / 0.4, 0, 1)
buzz = (np.sin(2 * np.pi * (460 + 25 * np.sin(2 * np.pi * 2.1 * lt)) * lt) * 0.035) * buzz_env
mix[s:e] += buzz

# Beat 7: Underground cutaway whoosh (39.25s) + callout ticks (43.4, 45.75, 48.0) + pump hum + return jet bubbles
add_band_noise(39.25, 40.40, 120, 700, 0.15, 0.10, 0.30)
for ct in [43.40, 45.75, 48.00]:
    add_chirp(ct, 0.04, 1250, 550, 0.16, decay=0.01)
s, e = int(45.0 * SR), int(58.5 * SR)
lt = np.linspace(0, (e - s) / SR, e - s, endpoint=False)
p_env = np.clip(lt / 0.5, 0, 1) * np.clip((lt[-1] - lt) / 0.6, 0, 1)
mix[s:e] += (0.028 * np.sin(2 * np.pi * 95 * lt) + 0.012 * np.sin(2 * np.pi * 190 * lt)) * p_env
add_band_noise(47.8, 58.5, 400, 2200, 0.06, 0.3, 0.5)
for bt in np.linspace(48.0, 58.0, 28):
    add_chirp(bt + rng.uniform(-0.08, 0.08), 0.065, rng.uniform(440, 720), rng.uniform(850, 1300), 0.06)

# Beat 8: Celebratory iced-tea glass clink (54.2s)
add_chirp(54.2, 0.25, 2450, 2440, 0.09, decay=0.06)
add_chirp(54.35, 0.22, 2850, 2840, 0.07, decay=0.05)

peak = np.max(np.abs(mix)) or 1.0
mix = np.clip(mix / max(peak, 0.5) * 0.42, -1.0, 1.0)
out_path = os.path.join(HERE, "sfx_full.wav")
wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
print(f"Wrote {out_path} ({DUR}s)")
