"""Synthesize calibrated tactile mechanical watch Foley SFX for HOWBOXLAB Episode 3 (68.00s).
Calibrated strictly to HOWBOXLAB audio hygiene: mean_volume ~ -45 dB, max_volume <= -22.5 dB.
"""
import math
import wave
import numpy as np
from scipy.signal import butter, lfilter

SR = 24000
DUR = 68.0
N = int(SR * DUR)
rng = np.random.default_rng(303)
buf = np.zeros(N, dtype=np.float64)


def add_sig(t0, sig, gain=1.0):
    i0 = int(round(t0 * SR))
    if i0 >= N or i0 + len(sig) <= 0:
        return
    a = max(0, i0)
    b = min(N, i0 + len(sig))
    buf[a:b] += sig[a - i0:b - i0] * gain


def bandpass(x, lo, hi, order=3):
    b, a = butter(order, [lo / (SR * 0.5), hi / (SR * 0.5)], btype="band")
    return lfilter(b, a, x)


def metal_click(freq=3400, dur=0.028, decay=180.0):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * decay)
    noise = bandpass(rng.standard_normal(len(t)), max(600, freq * 0.6), min(11000, freq * 1.5))
    tone = np.sin(2 * np.pi * freq * t) + 0.45 * np.sin(2 * np.pi * freq * 1.63 * t)
    return (0.55 * tone + 0.45 * noise) * env


def tick_tock_pulse(is_tick=True):
    f1 = 4200 if is_tick else 3550
    f2 = 7100 if is_tick else 6200
    t = np.arange(int(SR * 0.032)) / SR
    env = np.exp(-t * 210.0)
    sig = (np.sin(2 * np.pi * f1 * t) * 0.6 + np.sin(2 * np.pi * f2 * t) * 0.35) * env
    # Subtle micro-double-impulse like real Swiss lever pallet lock + unlock
    d = int(0.0045 * SR)
    out = sig.copy()
    if d < len(out):
        out[d:] += sig[:-d] * 0.45
    return out


# Scene 1 (0.00 - 9.80s): Winding ratchet clicks + violent mainspring snap & rapid spin!
for k in range(14):
    add_sig(1.40 + k * 0.24, metal_click(2800 + (k % 3) * 180, 0.025, 190.0), gain=0.22)

# Violent mainspring uncoil snap at 7.55s
t_snap = np.arange(int(SR * 1.85)) / SR
f_sweep = 950.0 * np.exp(-t_snap * 2.2) + 180.0
phase = 2 * np.pi * np.cumsum(f_sweep) / SR
twang = np.sin(phase) * np.exp(-t_snap * 2.4) * 0.55
whoosh = bandpass(rng.standard_normal(len(t_snap)), 450, 3200) * np.exp(-t_snap * 1.8) * 0.45
add_sig(7.55, twang + whoosh, gain=0.45)
for k in range(18):
    add_sig(7.65 + k * 0.075, metal_click(3800 - k * 90, 0.018, 240.0), gain=0.16 * (1.0 - k / 22.0))

# Scene 2 (9.80 - 18.65s): Gear drops + accelerating freewheel whirr
for t_drop, f_drop in [(10.35, 2200), (11.05, 2650), (11.75, 3100)]:
    add_sig(t_drop, metal_click(f_drop, 0.055, 95.0), gain=0.28)

t_whir = np.arange(int(SR * 3.8)) / SR
whir_freq = 320 + 1650 * (t_whir / 3.8) ** 1.5
whir_ph = 2 * np.pi * np.cumsum(whir_freq) / SR
whir_env = np.sin(np.pi * np.clip(t_whir / 3.8, 0, 1)) ** 0.7
whir_sig = (0.35 * np.sin(whir_ph) + 0.65 * bandpass(rng.standard_normal(len(t_whir)), 1200, 5200)) * whir_env
add_sig(14.55, whir_sig, gain=0.20)

# Scene 3 (18.65 - 27.30s): Pallet fork drop + crisp Swiss lever tick-tock!
add_sig(19.10, metal_click(3100, 0.045, 110.0), gain=0.26)
t_cur = 19.65
step = 0
while t_cur < 27.15:
    add_sig(t_cur, tick_tock_pulse(step % 2 == 0), gain=0.28)
    t_cur += 0.25
    step += 1

# Scene 4 (27.30 - 36.00s): Metal-on-metal grinding & sluggish stall
t_gr = np.arange(int(SR * 5.6)) / SR
gr_noise = bandpass(rng.standard_normal(len(t_gr)), 1800, 6500)
gr_mod = 0.5 + 0.5 * np.sin(2 * np.pi * (9.0 - 5.5 * (t_gr / 5.6)) * t_gr)
gr_env = np.clip(t_gr / 0.4, 0, 1) * np.clip((5.6 - t_gr) / 0.6, 0, 1)
add_sig(29.35, gr_noise * gr_mod * gr_env, gain=0.24)
# Labored slowing ticks -> stall
for idx, dt in enumerate([29.6, 30.0, 30.5, 31.15, 31.95, 32.95, 34.25]):
    add_sig(dt, metal_click(2600 - idx * 140, 0.032, 140.0), gain=0.22)

# Scene 5 (36.00 - 44.55s): Synthetic ruby jewel press-fit clicks + silky smooth spin
for idx, dt in enumerate([36.45, 37.05, 37.65, 38.25]):
    add_sig(dt, metal_click(4900 + idx * 250, 0.030, 180.0), gain=0.26)
t_cur = 39.20
step = 0
while t_cur < 44.35:
    add_sig(t_cur, tick_tock_pulse(step % 2 == 0), gain=0.18)
    t_cur += 0.20
    step += 1

# Scene 6 (44.55 - 52.80s): Gravity tilt drift — erratic fast-then-slow ticking!
erratic_intervals = [0.16, 0.14, 0.12, 0.11, 0.13, 0.19, 0.28, 0.36, 0.42, 0.34, 0.18, 0.13, 0.11, 0.15, 0.26, 0.38, 0.44, 0.48]
t_cur = 47.20
for idx, dt in enumerate(erratic_intervals):
    if t_cur < 52.55:
        add_sig(t_cur, tick_tock_pulse(idx % 2 == 0), gain=0.24)
    t_cur += dt

# Scene 7 (52.80 - 60.85s): Balance wheel & hairspring — rock-solid hypnotic 6-beat/s heartbeat!
add_sig(53.25, metal_click(4400, 0.04, 130.0), gain=0.26)
t_cur = 53.80
step = 0
while t_cur < 60.75:
    add_sig(t_cur, tick_tock_pulse(step % 2 == 0), gain=0.24)
    t_cur += 0.1667  # 6 Hz steady Swiss sweep
    step += 1

# Scene 8 (60.85 - 68.00s): Case snap-lock + clean chronometer sweep fading out smoothly
add_sig(61.10, metal_click(1900, 0.065, 75.0), gain=0.30)
t_cur = 61.50
step = 0
while t_cur < 67.40:
    fade = max(0.0, 1.0 - max(0.0, t_cur - 65.5) / 2.0)
    add_sig(t_cur, tick_tock_pulse(step % 2 == 0), gain=0.22 * fade)
    t_cur += 0.1667
    step += 1

# Calibrate strictly to mean_volume ~ -45.0 dB and max_volume <= -23.0 dB!
rms_db = 20.0 * math.log10(max(1e-9, float(np.sqrt(np.mean(buf ** 2)))))
target_mean_db = -45.0
gain_lin = 10.0 ** ((target_mean_db - rms_db) / 20.0)
buf *= gain_lin

# Soft-limit peaks to <= -23.0 dB (0.0708)
peak_cap = 10.0 ** (-23.0 / 20.0)
peak = float(np.max(np.abs(buf)))
if peak > peak_cap:
    buf = np.tanh(buf / peak_cap) * peak_cap

pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
out_wav = "episodes/ep03/audio/sfx_ep03.wav"
with wave.open(out_wav, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print(f"Saved {out_wav} ({DUR:.2f}s)")
