"""Music for philosophy_of_math.mp4: a slow ambient pad (same recipe as classical_particles/videos/code/make_music.py, from DM_review ep01). No samples, so no licence issues.

Usage: python philosophy_of_math_music.py [DURATION_S]  -> audio/pm_music.wav (48 kHz stereo)
Four chords (Am - Fmaj7 - C - G/B) of detuned soft saw voices, low-passed,
with a sub-bass root, a sparse bell motif, and a synthetic reverb.
"""
import os
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 57.0
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def saw(f, phase=0.0, harmonics=12):
    out = np.zeros(N)
    for k in range(1, harmonics + 1):
        out += np.sin(2 * np.pi * k * f * t + k * phase) / k
    return out


CHORDS = [  # MIDI notes; bass root, pad voicing
    (45, [57, 60, 64, 69]),   # Am
    (41, [57, 60, 64, 65]),   # Fmaj7
    (48, [55, 60, 64, 67]),   # C
    (47, [55, 59, 62, 67]),   # G/B
]
CH = 7.0  # seconds per chord
n_ch = int(np.ceil(DUR / CH)) + 1

pad = np.zeros((2, N))
bass = np.zeros(N)
for c in range(n_ch):
    root, notes = CHORDS[c % 4]
    t0 = c * CH
    # raised-cosine crossfade envelope spanning 1.5 chord lengths
    x = (t - t0 + 0.25 * CH) / (1.5 * CH)
    env = np.where((x > 0) & (x < 1), np.sin(np.pi * np.clip(x, 0, 1)) ** 2, 0.0)
    if not env.any():
        continue
    for m in notes:
        for ch, det in ((0, -0.08), (1, 0.08)):
            pad[ch] += env * saw(hz(m + det), rng.uniform(0, 6)) * 0.12
    bass += env * np.sin(2 * np.pi * hz(root - 12) * t) * 0.35

sos = butter(2, 900, 'low', fs=SR, output='sos')
pad = sosfilt(sos, pad, axis=1)
# slow filter-like breathing
pad *= 0.8 + 0.2 * np.sin(2 * np.pi * t / 11.0)

# sparse bell motif (A pentatonic), soft
bells = np.zeros(N)
motif = [76, 81, 79, 76, 72, 74, 76, 69]
for i, start in enumerate(np.arange(3.5, DUR - 4, 3.5)):
    f = hz(motif[i % len(motif)])
    s = int(start * SR)
    L = min(int(4 * SR), N - s)
    tt = np.arange(L) / SR
    tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2.76 * f * tt) * np.exp(-tt * 3))
    bells[s:s + L] += 0.07 * tone * np.exp(-tt * 1.2) * (1 - np.exp(-tt * 200))

mix = pad + bass[None, :] + np.stack([bells * 0.8, bells * 1.0])

# synthetic reverb: decaying stereo noise impulse response (3 s)
L = int(3.0 * SR)
tt = np.arange(L) / SR
ir = rng.standard_normal((2, L)) * np.exp(-tt * 2.3)
ir = sosfilt(butter(1, 3000, 'low', fs=SR, output='sos'), ir, axis=1)
ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
wet = np.stack([fftconvolve(mix[i], ir[i])[:N] for i in range(2)])
out = 0.65 * mix + 0.5 * wet

# fade in 2 s, out 4 s; normalise to -3 dBFS peak
fade = np.minimum(1, t / 2.0) * np.minimum(1, (DUR - t) / 4.0)
out *= np.clip(fade, 0, 1)
out *= 10 ** (-3 / 20) / np.abs(out).max()

here = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(here, 'audio'), exist_ok=True)
wavfile.write(os.path.join(here, 'audio', 'pm_music.wav'), SR, (out.T * 32767).astype(np.int16))
print(f'wrote audio/pm_music.wav, {DUR:.1f} s')
