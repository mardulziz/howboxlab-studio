#!/usr/bin/env python3
"""Tactile Foley SFX for Scene 1 (5.5s Opening Hook) — zero BGM, low level under Rami VO."""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
DUR = 5.5
N = int(SR * DUR)
rng = np.random.default_rng(7)
mix = np.zeros(N, dtype=np.float32)

# 1. Shovel dirt crunch hits at 2.15s & 2.85s (when mascot swings shovel)
for dt in [2.15, 2.85]:
    s = int(dt * SR)
    clen = int(0.32 * SR)
    if s + clen >= N:
        continue
    lt = np.linspace(0, 0.32, clen, endpoint=False)
    n_raw = rng.normal(0, 1, clen).astype(np.float32)
    b, a = butter(3, [180 / (SR / 2), 1600 / (SR / 2)], btype="band")
    crunch = filtfilt(b, a, n_raw) * np.exp(-lt / 0.09)
    thump = np.sin(2 * np.pi * (110 - 55 * lt / 0.32) * lt) * np.exp(-lt / 0.05)
    mix[s:s + clen] += 0.24 * crunch + 0.14 * thump

# 2. Garden hose water stream & pool filling (3.55s - 5.45s)
ws, we = int(3.55 * SR), int(5.45 * SR)
wlen = we - ws
lt = np.linspace(0, (we - ws) / SR, wlen, endpoint=False)
n_raw = rng.normal(0, 1, wlen).astype(np.float32)
b, a = butter(3, [650 / (SR / 2), 3400 / (SR / 2)], btype="band")
stream = filtfilt(b, a, n_raw)
env = np.clip(lt / 0.15, 0, 1) * np.clip((lt[-1] - lt) / 0.18, 0, 1)
mix[ws:we] += 0.11 * stream * env

# Subtle splash bubbles during filling
for bt in np.linspace(3.75, 5.25, 10):
    s = int(bt * SR)
    blen = int(0.06 * SR)
    if s + blen >= N:
        continue
    blt = np.linspace(0, 0.06, blen, endpoint=False)
    f0 = rng.uniform(450, 750)
    phase = 2 * np.pi * (f0 * blt + 0.5 * f0 * (blt ** 2) / 0.06)
    mix[s:s + blen] += 0.06 * np.sin(phase) * (np.sin(np.pi * blt / 0.06) ** 1.5)

peak = np.max(np.abs(mix)) or 1.0
mix = np.clip(mix / max(peak, 0.5) * 0.45, -1.0, 1.0)
out_path = os.path.join(HERE, "sfx_s1.wav")
wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
print(f"Wrote {out_path} ({DUR}s)")
