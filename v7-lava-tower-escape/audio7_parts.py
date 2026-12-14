# v7 sound design + original 132 BPM score + voice mix ("30 Seconds To Escape")
import numpy as np, json, math, soundfile as sf
rng = np.random.default_rng(77)
SR = 48000; DUR = 45.0; N = int(SR * DUR); FPS = 24
MAP = False
O = lambda x: x
L = np.zeros(N); R = np.zeros(N); ML = np.zeros(N); MR = np.zeros(N); VL = np.zeros(N); VR = np.zeros(N)
TL = json.load(open('/home/user/audio7/timeline.json'))
EV = json.load(open('/home/user/audio7/events.json'))
_c = np.load('/home/user/render/v7_cam.npz'); campos = _c['pos']; camaim = _c['aim']
_p = np.load('/home/user/render/v7_paths.npz'); pmax = _p['max']; pzoe = _p['zoe']; LAVA = _p['lava']; VIS = _p['vis']
t_all = np.arange(N) / SR

def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo: m *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))

def add(bus, sig, t0, gain=1.0, pan=0.0):
    a, b = bus
    if MAP: t0 = float(O(t0))
    i = int(t0 * SR)
    if i >= N: return
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N - i)
    gl = gain * math.cos((pan + 1) * math.pi / 4) * 1.414; gr = gain * math.sin((pan + 1) * math.pi / 4) * 1.414
    a[i:i + n] += sig[:n] * gl; b[i:i + n] += sig[:n] * gr

SFX = (L, R); MUS = (ML, MR); VOX = (VL, VR)
def env_exp(n, tau): return np.exp(-np.arange(n) / (tau * SR))
def noise(sec): return rng.standard_normal(int(sec * SR))

# ================================================================ VERSION 2 SOUND EFFECTS (all new)
def tone_sweep(f0, f1, dur, shape=2.0):
    n_ = int(dur * SR); u = np.arange(n_) / n_
    f = f0 + (f1 - f0) * u ** shape
    return np.sin(2 * math.pi * np.cumsum(f) / SR)
def lp_noise(dur, lo, hi): return bandpass(noise(dur), lo, hi)
def hann_env(n_, a=0.3):
    e = np.ones(n_); k1 = max(int(n_ * a), 1); k2 = max(int(n_ * (1 - a)), 1)
    e[:k1] = np.sin(np.linspace(0, math.pi / 2, k1)) ** 2; e[-k2:] = np.cos(np.linspace(0, math.pi / 2, k2)) ** 2
    return e

# -- camera moves: tonal "swish" whooshes (filtered noise sweeping up then down + airy whistle + sub thump)
pos = campos; d = camaim - campos
d = d / np.linalg.norm(d, axis=1, keepdims=True)
lin = np.linalg.norm(np.gradient(pos, axis=0), axis=1) * FPS
ang = np.arccos(np.clip(np.sum(d[1:] * d[:-1], axis=1), -1, 1)) * FPS
ang = np.r_[ang, ang[-1]]
yawrate = np.r_[d[:-1, 0] * d[1:, 1] - d[:-1, 1] * d[1:, 0], 0] * FPS
spd = np.clip(lin / 9.0 + ang / 2.2, 0, 1.6)
base = np.convolve(spd, np.ones(13) / 13, mode='same')
move = np.clip(spd - 0.25 * base, 0, None) ** 1.3
fr_t = np.arange(len(spd)) / FPS
mv = np.interp(t_all, fr_t, move); pan_c = np.clip(np.interp(t_all, fr_t, -yawrate * 0.8), -0.8, 0.8)
air = bandpass(rng.standard_normal(N), 900, 6000) * mv ** 1.8 * 0.35          # soft continuous air bed
L += air * np.cos((pan_c + 1) * math.pi / 4); R += air * np.sin((pan_c + 1) * math.pi / 4)
peaks = [i for i in range(2, len(move) - 2) if move[i] > 0.35 and move[i] == move[max(i - 5, 0):i + 6].max()]
def swish(t, amt, pan):
    dur = 0.42 + 0.18 * min(amt, 1.2); n_ = int(dur * SR); u = np.arange(n_) / n_
    e = np.sin(np.pi * u) ** 2.5
    out = np.zeros(n_)
    # 4 bands opening and closing to fake a moving band-pass sweep
    for lo, hi, ctr in [(250, 700, 0.35), (700, 1800, 0.45), (1800, 4500, 0.52), (4500, 10000, 0.58)]:
        b = bandpass(rng.standard_normal(n_), lo, hi)
        out += b * np.exp(-((u - ctr) / 0.16) ** 2)
    whistle = tone_sweep(500 + 300 * rng.random(), 1600 + 600 * rng.random(), dur, 1.0) * np.exp(-((u - 0.5) / 0.12) ** 2) * 0.06
    tt = np.arange(int(0.3 * SR)) / SR
    thump = np.sin(2 * math.pi * (55 + 40 * np.exp(-tt * 20)) * tt) * np.exp(-tt * 14)
    s = (out * e + whistle)
    i0 = int(n_ * 0.55); s[i0:i0 + len(thump)] += thump[:n_ - i0] * 0.5
    add(SFX, s, t - dur * 0.55, 0.6 * min(amt, 1.4), pan)
    if amt > 0.8:
        m = int(0.6 * SR); tt = np.arange(m) / SR
        hit = np.sin(2 * math.pi * np.cumsum(40 + 120 * np.exp(-tt * 25)) / SR) * np.exp(-tt * 7) + bandpass(rng.standard_normal(m), 1500, 9000) * np.exp(-tt * 40) * 0.5
        add(SFX, np.tanh(hit * 1.5), t + 0.02, 0.35 * min(amt, 1.4), pan)
for i in peaks:
    swish(i / FPS, move[i], float(np.clip(-yawrate[i] * 0.8, -0.8, 0.8)))

# -- lava bed: deep roar, thick gloopy bubbles, fire crackle
near = np.interp(t_all, fr_t, np.clip((-campos[:, 2] - 0) / 10, 0, 1))
roar = bandpass(rng.standard_normal(N), 30, 120) * 0.45 + bandpass(rng.standard_normal(N), 120, 400) * 0.08
lfo = 0.75 + 0.25 * np.sin(2 * math.pi * 0.13 * t_all) * np.sin(2 * math.pi * 0.31 * t_all + 1)
roar *= lfo * (0.45 + 1.3 * near)
L += roar; R += np.roll(roar, 900)
def gloop(t, g, pan):
    dur = rng.uniform(0.18, 0.35); n_ = int(dur * SR); tt = np.arange(n_) / SR
    f0 = rng.uniform(60, 140)
    s = np.sin(2 * math.pi * np.cumsum(f0 * (1 + 3.5 * (tt / dur) ** 2)) / SR) * np.sin(np.pi * tt / dur) ** 1.5
    s += lp_noise(dur, 100, 900) * np.exp(-tt * 25) * 0.3
    add(SFX, s, t, g, pan)
for _ in range(160):
    t = rng.uniform(0, DUR); gloop(t, 0.04 + 0.3 * near[min(int(t * SR), N - 1)], rng.uniform(-0.8, 0.8))
for _ in range(500):   # fire crackle, denser near the lava
    t = rng.uniform(0, DUR); nn = near[min(int(t * SR), N - 1)]
    if rng.random() > 0.35 + 0.65 * nn: continue
    ln = rng.uniform(0.003, 0.012); c = bandpass(noise(ln), 1200, 7000) * np.hanning(int(ln * SR))
    add(SFX, c, t, rng.uniform(0.03, 0.12), rng.uniform(-1, 1))
# -- game sounds
def coin_arp(t, notes, g=0.25, step=0.07, wave='sq'):
    for j, m in enumerate(notes):
        dur = 0.35; n_ = int(dur * SR); tt = np.arange(n_) / SR; f = 440 * 2 ** ((m - 69) / 12)
        s = np.sign(np.sin(2 * math.pi * f * tt)) * 0.5 if wave == 'sq' else np.sin(2 * math.pi * f * tt)
        s = bandpass(s, 200, 6000) * np.exp(-tt * 9)
        add(SFX, s, t + j * step, g, (j % 2) * 0.4 - 0.2)
def pop(t, g=0.4):
    m = int(0.08 * SR); tt = np.arange(m) / SR
    add(SFX, np.sin(2 * math.pi * (900 * np.exp(-tt * 40) + 300) * tt) * np.exp(-tt * 45), t, g)
def sparkle(t, dur=1.2, g=0.2, density=40, lo=2000, hi=5000):
    for _ in range(int(density * dur)):
        tt0 = t + rng.uniform(0, dur); f = rng.uniform(lo, hi); m = int(0.12 * SR); tt = np.arange(m) / SR
        add(SFX, np.sin(2 * math.pi * f * tt) * np.exp(-tt * 35), tt0, g * rng.uniform(0.3, 1.0), rng.uniform(-0.8, 0.8))
def confetti_pop(t, g=1.0):
    n_ = int(0.5 * SR); tt = np.arange(n_) / SR
    s = lp_noise(0.5, 1500, 9000) * np.exp(-tt * 14) + np.sin(2 * math.pi * 180 * tt) * np.exp(-tt * 30) * 0.6
    add(SFX, s, t, 0.45 * g)
    for _ in range(40):   # paper flutter
        j = t + 0.1 + rng.uniform(0, 1.4); m = int(0.02 * SR)
        add(SFX, lp_noise(0.02, 3000, 9000) * np.hanning(m), j, 0.05, rng.uniform(-1, 1))
# ================================================================ VERSION 4 MUSIC: 128 BPM high-energy (original, synthesized)
BPM = 132; beat = 60 / BPM; s16 = beat / 4
def note_hz(n): return 440 * 2 ** ((n - 69) / 12)
SC = np.ones(N)          # sidechain gain curve (ducks pads/bass under every kick)
def kick(t, g=1.0):
    n_ = int(0.42 * SR); tt = np.arange(n_) / SR
    s = np.sin(2 * math.pi * np.cumsum(48 + 160 * np.exp(-tt * 35)) / SR) * np.exp(-tt * 7.5)
    s += bandpass(rng.standard_normal(n_), 2000, 8000) * np.exp(-tt * 300) * 0.35
    s = np.tanh(s * 1.8) * 0.75
    add(MUS, s * g, t)
    i = int(t * SR); m = int(beat * 0.9 * SR)
    if 0 <= i < N:
        e = 1 - 0.7 * np.exp(-np.arange(m) / (0.09 * SR)); k_ = min(m, N - i)
        SC[i:i + k_] = np.minimum(SC[i:i + k_], e[:k_])
def clap(t, g=1.0):
    n_ = int(0.3 * SR); tt = np.arange(n_) / SR; s = np.zeros(n_)
    for d in (0, 0.011, 0.022):
        j = int(d * SR); s[j:] += bandpass(rng.standard_normal(n_ - j), 900, 6000) * np.exp(-tt[:n_ - j] * 22)
    s += np.sin(2 * math.pi * 200 * tt) * np.exp(-tt * 30) * 0.4
    add(MUS, s * 0.32 * g, t, 1.0, 0.05)
def hat(t, g=1.0, open_=False):
    n_ = int((0.18 if open_ else 0.04) * SR); s = bandpass(rng.standard_normal(n_), 7500, 15000) * env_exp(n_, 0.06 if open_ else 0.01)
    add(MUS, s * 0.2 * g, t, 1.0, 0.35)
def sawv(f, n_, det=(-0.1, 0, 0.1)):
    t = np.arange(n_) / SR; s = np.zeros(n_)
    for d in det:
        ff = f * 2 ** (d / 12); s += 2 * ((ff * t + rng.random()) % 1.0) - 1
    return s / len(det)
PADBUF = (np.zeros(N), np.zeros(N))   # sidechained bus
def padsc(t0, t1, notes, g):
    n_ = int((t1 - t0) * SR); s = sum(sawv(note_hz(m), n_, (-0.12, 0, 0.12)) for m in notes) / len(notes)
    s = bandpass(s, 120, 3500)
    e = np.minimum(1, np.minimum(np.arange(n_) / (0.05 * SR), (n_ - np.arange(n_)) / (0.1 * SR)))
    add(PADBUF, s * e * 0.16 * g, t0, 1.0, -0.25); add(PADBUF, np.roll(s, 400) * e * 0.16 * g, t0, 1.0, 0.25)
def bass(t, m, dur, g=1.0):
    n_ = int(dur * SR); tt = np.arange(n_) / SR; f = note_hz(m)
    s = np.sin(2 * math.pi * f * tt) * 0.8 + bandpass(sawv(f, n_, (0,)), 30, 900) * 0.5
    s = np.tanh(s * 1.5) * np.minimum(1, tt / 0.005) * np.minimum(1, (dur - tt) / 0.02)
    add(PADBUF, s * 0.42 * g, t)
def pluck(t, m, g=1.0, pan=0.0, dec=0.12):
    n_ = int(0.35 * SR); tt = np.arange(n_) / SR
    s = bandpass(sawv(note_hz(m), n_, (-0.08, 0.08)), 300, 7000) * np.exp(-tt / dec)
    add(MUS, s * 0.2 * g, t, 1.0, pan)
def stab(t, notes, g=1.0, dur=0.18):
    n_ = int(dur * SR); tt = np.arange(n_) / SR
    s = sum(sawv(note_hz(m), n_, (-0.15, 0, 0.15)) for m in notes) / len(notes)
    s = bandpass(s, 250, 8000) * np.exp(-tt * 9)
    add(MUS, s * 0.3 * g, t, 1.0, -0.15); add(MUS, s * 0.3 * g, t + 0.012, 1.0, 0.15)
def impact(t, g=1.0):
    n_ = int(2.2 * SR); tt = np.arange(n_) / SR
    s = np.sin(2 * math.pi * np.cumsum(32 + 90 * np.exp(-tt * 9)) / SR) * np.exp(-tt * 1.8)
    s += bandpass(rng.standard_normal(n_), 300, 9000) * np.exp(-tt * 5) * 0.35
    add(MUS, np.tanh(s * 1.3) * 0.85 * g, t)
def riser(t0, t1, g=1.0):
    n_ = int((t1 - t0) * SR); u = np.arange(n_) / n_
    s = bandpass(rng.standard_normal(n_), 500, 11000) * u ** 2.2 * 0.3
    s += np.sin(2 * math.pi * np.cumsum(180 + 1400 * u ** 2) / SR) * u ** 2 * 0.1
    add(MUS, s * g, t0)
def snare_roll(t0, t1, g=1.0):
    t = t0; k = 0; tot = t1 - t0
    while t < t1:
        u = (t - t0) / tot; step = beat / (2 if u < 0.4 else 4 if u < 0.75 else 8)
        clap(t, (0.35 + 0.65 * u) * g); t += step

PROG = [(50, [62, 65, 69]), (46, [58, 62, 65]), (53, [60, 65, 69]), (48, [60, 64, 67])]   # Dm Bb F C
def groove(t0, t1, level=3, ci=0, lead=False):
    """level 1: kick+hats  2: +clap +bass  3: +16th hats +plucks  4: +stabs/lead"""
    t = t0
    while t < t1 - 0.01:
        root, ch = PROG[ci % 4]; bar_end = min(t + 4 * beat, t1)
        if level >= 2: padsc(t, bar_end, ch, 0.8 if level < 4 else 1.0)
        for b in range(16):
            tb = t + b * s16
            if tb >= bar_end: break
            if b % 4 == 0: kick(tb)
            if level >= 2 and b in (4, 12): clap(tb)
            if b % 4 == 2: hat(tb, 1.0, open_=(level >= 3))
            if level >= 3 and b % 2 == 1: hat(tb, 0.5)
            if level >= 2 and b % 4 in (2,) : bass(tb, root - 12, s16 * 1.8)
            if level >= 3 and b % 4 == 3: bass(tb, root - 12 + (12 if b == 15 else 0), s16 * 0.9, 0.8)
            if level >= 3: pluck(tb, ch[(b * 2) % 3] + 12 + (12 if b % 8 == 7 else 0), 0.6, 0.3 if b % 2 else -0.3)
            if level >= 4 and b in (0, 3, 6, 10, 14): stab(tb, [n + 12 for n in ch], 0.8)
        t = bar_end; ci += 1
    return ci
