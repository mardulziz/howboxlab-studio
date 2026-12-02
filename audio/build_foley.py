#!/usr/bin/env python3
"""Synthesize clean tactile Foley SFX for HOWBOXLAB Scene 2 (zero continuous BGM).
Includes: gentle pool water ambience, soft low pump hum, aerated return-jet bubble pops,
and subtle mechanical clicks timed to the 4 cutaway callouts."""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
DUR = 8.0
N = int(SR * DUR)
rng = np.random.default_rng(42)

t = np.linspace(0, DUR, N, endpoint=False)
mix = np.zeros(N, dtype=np.float32)

# 1. Gentle filtered water circulation ambience (bandpass noise 350-1800 Hz)
noise = rng.normal(0, 1, N).astype(np.float32)
b, a = butter(3, [350 / (SR / 2), 1800 / (SR / 2)], btype="band")
water_amb = filtfilt(b, a, noise) * (0.045 + 0.015 * np.sin(2 * np.pi * 0.65 * t))
mix += water_amb

# 2. Soft low miniature pump hum (95 Hz + 190 Hz harmonic, gentle fade-in around 1.2s)
pump_env = np.clip((t - 0.8) / 1.0, 0, 1) * np.clip((DUR - t) / 0.4, 0, 1)
pump = (0.032 * np.sin(2 * np.pi * 95 * t) + 0.014 * np.sin(2 * np.pi * 190 * t)) * pump_env
mix += pump

# 3. Tactile aerated water bubble pops (rising pitch sine chirps)
bubble_times = np.linspace(0.6, 7.6, 26) + rng.uniform(-0.08, 0.08, 26)
for bt in bubble_times:
    s = int(max(0, bt) * SR)
    blen = int(0.065 * SR)
    if s + blen >= N:
        continue
    lt = np.linspace(0, 0.065, blen, endpoint=False)
    f0 = rng.uniform(420, 760)
    f1 = f0 * rng.uniform(1.6, 2.2)
    phase = 2 * np.pi * (f0 * lt + 0.5 * (f1 - f0) * (lt ** 2) / 0.065)
    env = np.sin(np.pi * lt / 0.065) ** 1.5
    mix[s:s + blen] += 0.085 * np.sin(phase) * env

# 4. Crisp subtle mechanical tick/pop on the 4 cutaway callout moments
for ct in [1.2, 2.7, 4.2, 5.7]:
    s = int(ct * SR)
    clen = int(0.035 * SR)
    if s + clen >= N:
        continue
    lt = np.linspace(0, 0.035, clen, endpoint=False)
    tick = np.sin(2 * np.pi * (1200 - 700 * lt / 0.035) * lt) * np.exp(-lt / 0.008)
    mix[s:s + clen] += 0.18 * tick

# Fade edges & normalize gently (-14 LUFS feel)
fade = int(0.12 * SR)
mix[:fade] *= np.linspace(0, 1, fade)
mix[-fade:] *= np.linspace(1, 0, fade)
peak = np.max(np.abs(mix)) or 1.0
mix = np.clip(mix / max(peak, 0.45) * 0.72, -1.0, 1.0)

out_path = os.path.join(HERE, "sfx.wav")
wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
print(f"Wrote {out_path} ({DUR}s, {SR}Hz)")
