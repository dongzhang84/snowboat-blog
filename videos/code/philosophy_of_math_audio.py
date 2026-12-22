# Narration + synthesized music for the 'Philosophization of Mathematics' video.
# Usage: python philosophy_of_math_audio.py silent.mp4 out.mp4
# Narration uses the macOS `say` voice Daniel; the music is generated here (no samples, no copyright).
# The video is held on its last frame for HOLD seconds so the final line can finish.
import sys, os, subprocess, tempfile
import numpy as np
from scipy.signal import fftconvolve
from scipy.io import wavfile

SR, VID, HOLD = 48000, 22.0, 1.0
DUR = VID+HOLD
VOICE, RATE = 'Daniel', 190
LINES = [(0.3, 'A math textbook. One evening, two or three pages.'),
         (3.5, 'To reach condensed mathematics, you must first cross this whole map.'),
         (7.5, 'With AI, first ask: what structure, and why?'),
         (10.5, "A textbook's core ideas, in days, not months."),
         (13.6, 'See the structure, not just the theorems.'),
         (17.0, 'Bourbaki: all of mathematics, one edifice of structures.'),
         (20.4, 'The philosophization of mathematics.')]
rng = np.random.default_rng(1)
t = np.arange(int(DUR*SR))/SR
def ss(a, b, x): y = np.clip((x-a)/(b-a), 0, 1); return y*y*(3-2*y)
def hz(m): return 440*2**((m-69)/12)

# ---------------- narration ----------------
def narration(tmp):
    v = np.zeros(len(t))
    for i, (t0, s) in enumerate(LINES):
        a, w = f'{tmp}/l{i}.aiff', f'{tmp}/l{i}.wav'
        subprocess.run(['say', '-v', VOICE, '-r', str(RATE), '-o', a, s], check=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-ar', str(SR), '-ac', '1', w], check=True)
        sr, x = wavfile.read(w); x = x.astype(float)/32768
        k = int(t0*SR); n = min(len(x), len(v)-k); v[k:k+n] += x[:n]
        print(f'line {i+1}: {t0:.1f}-{t0+len(x)/SR:.2f} s  {s}')
    return v/np.max(np.abs(v))

# ---------------- music ----------------
def pad_note(f, t0, t1, amp, att=1.2, rel=1.6):
    """Soft pad: a few detuned partials, slow attack and release."""
    m = (t > t0-.01) & (t < t1+rel+.1); x = t[m]; env = ss(t0, t0+att, x)*(1-ss(t1, t1+rel, x))
    y = np.zeros(m.sum())
    for det in (-.12, 0, .12):
        ff = f*2**(det/12/100*30)
        for h, g in ((1, 1), (2, .35), (3, .12), (4, .05)):
            y += g*np.sin(2*np.pi*ff*h*x+rng.uniform(0, 6.3))
    out = np.zeros(len(t)); out[m] = amp*env*y/3; return out
def bell(f, t0, amp, dec=1.4):
    m = (t >= t0) & (t < t0+dec*5); x = t[m]-t0
    y = (np.sin(2*np.pi*f*x)+.4*np.sin(2*np.pi*f*2.76*x)*np.exp(-x*3)+.2*np.sin(2*np.pi*f*5.4*x)*np.exp(-x*6))*np.exp(-x/dec)*np.minimum(x/.004, 1)
    out = np.zeros(len(t)); out[m] = amp*y; return out

def music():
    L = np.zeros(len(t)); R = np.zeros(len(t))
    def add(y, pan=0.):
        nonlocal L, R; L += y*np.sqrt((1-pan)/2); R += y*np.sqrt((1+pan)/2)
    # 0-3 s: the wall of symbols: low filtered noise and a dark cluster
    nz = fftconvolve(rng.standard_normal(len(t)), np.exp(-np.arange(400)/60.), 'same'); nz /= np.abs(nz).max()
    add(.10*nz*ss(0, 1.0, t)*(1-ss(2.6, 4.0, t)))
    for m in (38, 45, 51, 52):                       # D2 A2 Eb3 E3: uneasy
        add(pad_note(hz(m), 0, 3.0, .05, att=1.5, rel=1.2), rng.uniform(-.4, .4))
    # chords: Dm (map grows) -> Bb (AI sweep) -> F -> C (structures) -> Gm/Bb swell (Bourbaki) -> D major (title)
    CH = [(3.0, 7.3, [50, 57, 62, 65]), (7.3, 10.4, [46, 53, 58, 62]), (10.4, 13.2, [41, 53, 57, 60]),
          (13.2, 16.9, [48, 55, 60, 64, 67]), (16.9, 20.2, [43, 50, 58, 62, 65]), (20.2, DUR-.6, [38, 50, 57, 62, 66, 69])]
    for a, b, notes in CH:
        for j, m in enumerate(notes):
            add(pad_note(hz(m), a, b, .06 if m > 45 else .09, att=1.0, rel=1.4), (-1)**j*.35)
    add(pad_note(hz(26), 16.9, 20.2, .10, att=2.2, rel=1.0))      # deep swell under Bourbaki
    add(pad_note(hz(26), 20.2, DUR-.6, .08, att=.3, rel=1.0))
    # bells: nodes appearing (3.6-5.8), AI sweep reaching each theory, Cantor dust, new structures
    pent = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83]
    for k, tb in enumerate([3.9, 4.4, 4.4, 4.9, 5.0, 5.0, 4.9, 5.6]):
        add(bell(hz(pent[k % 5]+12), tb+rng.uniform(0, .05), .05, 1.2), rng.uniform(-.6, .6))
    for k, ta in enumerate([8.09, 9.27, 9.27, 10.45, 10.45, 10.45, 10.45]):
        add(bell(hz([74, 79, 81, 83, 86, 88, 90][k]), ta+.06*k % .2, .07, 1.6), (k % 3-1)*.5)
    for k in range(28):                               # Cantor dust: a quickening shimmer 13.2-16
        tk = 13.2+2.8*(k/28)**1.3
        add(bell(hz(pent[k % len(pent)]+12), tk, .035, .9), rng.uniform(-.8, .8))
    for k in range(14):                               # new structures sprouting 19.9-21
        add(bell(hz(pent[rng.integers(5, 10)]+12), 19.9+rng.uniform(0, 1.1), .045, 1.5), rng.uniform(-.8, .8))
    add(bell(hz(62), 20.2, .12, 2.5)); add(bell(hz(69), 20.22, .08, 2.5), .3)
    # reverb
    n = int(2.2*SR); ir = rng.standard_normal(n)*np.exp(-np.arange(n)/SR/0.55); ir[0] = 0; ir /= np.sqrt((ir**2).sum())
    Lw, Rw = fftconvolve(L, ir)[:len(t)], fftconvolve(R, np.roll(ir, 97))[:len(t)]
    L, R = .7*L+.55*Lw, .7*R+.55*Rw
    fade = ss(0, .4, t)*(1-ss(DUR-1.4, DUR, t))
    peak = max(np.abs(L).max(), np.abs(R).max()); return L*fade/peak, R*fade/peak

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    with tempfile.TemporaryDirectory() as tmp:
        v = narration(tmp); mL, mR = music()
        # duck the music under the voice
        env = fftconvolve(np.abs(v), np.ones(int(.25*SR))/(.25*SR), 'same'); env = np.clip(env/(env.max()*.25), 0, 1)
        duck = 1-.55*env
        L = .9*v+.45*mL*duck; R = .9*v+.45*mR*duck
        mix = np.c_[L, R]; mix *= .89/np.abs(mix).max()
        wav = f'{tmp}/mix.wav'; wavfile.write(wav, SR, (mix*32767).astype(np.int16))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-i', wav,
                        '-filter_complex', f'[0:v]tpad=stop_mode=clone:stop_duration={HOLD}[v];[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]',
                        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', str(SR), '-movflags', '+faststart', '-t', str(DUR), out], check=True)
    print('wrote', out)
