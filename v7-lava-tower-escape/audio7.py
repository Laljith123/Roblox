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
near = np.interp(t_all, fr_t, np.clip(1 - (campos[:, 2] - LAVA) / 14.0, 0, 1))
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
# ---- v7 story sounds (all times in output seconds)
near = np.interp(t_all, fr_t, np.clip(1 - (campos[:, 2] - LAVA) / 14.0, 0, 1))
JUMPS = EV['jumps']
def airborne(nm, t):
    for (n_, k_, a_, b_) in JUMPS:
        if n_ == nm and a_ - 0.03 <= t <= b_ + 0.03: return True
    pad = EV['pad']
    if nm == 'zoe' and pad[1] <= t <= pad[2]: return True
    if EV['jumpin'] <= t <= EV['back']: return True
    return False
def steps(p, nm):
    v = np.gradient(p[:, :2], axis=0) * FPS; s = np.linalg.norm(v, axis=1)
    ph = np.cumsum(s / FPS) / 1.25 * math.pi; k_ = np.floor(ph / math.pi)
    for i in range(1, len(ph)):
        t = i / FPS
        if k_[i] != k_[i - 1] and s[i] > 0.3 and not airborne(nm, t) and VIS[i] > 0.5:
            dist = np.linalg.norm(p[i] - campos[i]); g = np.clip(3.0 / max(dist, 1), 0.08, 1.0)
            m = int(0.09 * SR); tt = np.arange(m) / SR; f0 = rng.uniform(380, 520)
            st = (np.sin(2 * math.pi * f0 * tt) + 0.5 * np.sin(2 * math.pi * f0 * 2.7 * tt)) * np.exp(-tt * 60)
            st += lp_noise(0.09, 1500, 6000)[:m] * np.exp(-tt * 120) * 0.6 + np.sin(2 * math.pi * 80 * tt) * np.exp(-tt * 35) * 0.6
            add(SFX, st, t, (0.45 if s[i] > 2.5 else 0.3) * g, rng.uniform(-0.2, 0.2))
steps(pmax, 'max'); steps(pzoe, 'zoe')

def thud(t, g=1.0, pan=0.0):
    m = int(0.45 * SR); tt = np.arange(m) / SR
    add(SFX, np.sin(2 * math.pi * (55 + 90 * np.exp(-tt * 18)) * tt) * np.exp(-tt * 10) + lp_noise(0.45, 300, 3000) * np.exp(-tt * 18) * 0.4, t, g, pan)
def jump_swoosh(t, g=1.0, pan=0.0, up=1.0):
    dur = 0.35; n_ = int(dur * SR); u = np.arange(n_) / n_
    s = bandpass(rng.standard_normal(n_), 1200, 7000) * np.sin(np.pi * u) ** 2 * 0.5 + tone_sweep(300, 300 + 900 * up, dur, 1.0) * np.sin(np.pi * u) ** 2 * 0.25
    add(SFX, s, t, g, pan)
for (nm, kind, a_, b_) in JUMPS:
    pan = 0.15 if nm == 'max' else -0.15
    jump_swoosh(a_, 0.55, pan); thud(b_, 0.6, pan)
    if kind == 'spin':   # laser zap as they clear it
        m = int(0.25 * SR); tt = np.arange(m) / SR
        z = np.sign(np.sin(2 * math.pi * np.cumsum(1400 - 900 * tt / 0.25) / SR)) * np.exp(-tt * 14) * 0.35
        add(SFX, bandpass(z, 400, 8000), (a_ + b_) / 2, 0.45, pan)
# laser spinner hum when the camera is near it
spin = np.array(EV['spin']); dsp = np.linalg.norm(campos - spin, axis=1)
prox = np.interp(t_all, fr_t, np.clip(1 - (dsp - 3) / 12, 0, 1)) ** 1.5
hum = (np.sin(2 * math.pi * 110 * t_all) * 0.6 + np.sign(np.sin(2 * math.pi * 220 * t_all)) * 0.15) * (0.6 + 0.4 * np.sin(2 * math.pi * 1.2 * 2 * t_all) ** 2)
L += hum * prox * 0.12; R += hum * prox * 0.12
# jump pad: spring boing + big rising whoosh + landing
pad = EV['pad']
n_ = int(0.9 * SR); tt = np.arange(n_) / SR
boing = np.sin(2 * math.pi * np.cumsum(180 + 260 * np.sin(2 * math.pi * 7 * tt) * np.exp(-tt * 3) + 300 * tt) / SR) * np.exp(-tt * 4)
add(SFX, boing, pad[1], 0.5, -0.2)
jump_swoosh(pad[1] + 0.05, 0.9, -0.2, 3.0); jump_swoosh(pad[1] + 0.35, 0.5, 0.2, 2.0)
coin_arp(pad[1], [72, 79, 84, 91], 0.12, 0.05); thud(pad[2], 0.75, -0.1); sparkle(pad[1], 0.8, 0.08, 30, 3000, 8000)
# reaching the top + the one-player sign buzzer
coin_arp(EV['zoe_top'], [76, 79, 84], 0.1, 0.06, 'sine'); coin_arp(EV['max_top'], [79, 84, 88], 0.1, 0.06, 'sine')
for k in range(3):
    m = int(0.14 * SR); tt = np.arange(m) / SR
    add(SFX, bandpass(np.sign(np.sin(2 * math.pi * 150 * tt)), 100, 3000) * 0.4, 30.95 + k * 0.17, 0.35)
# portal hum on the tower top
pd = np.linalg.norm(campos - np.array([0, 0.6, 26.0]), axis=1)
pp = np.interp(t_all, fr_t, np.clip(1 - (pd - 3) / 10, 0, 1)) * (t_all < 33.0)
ph_ = np.sin(2 * math.pi * 73 * t_all + 2 * np.sin(2 * math.pi * 0.5 * t_all)) + 0.4 * np.sin(2 * math.pi * 146 * t_all)
L += ph_ * pp * 0.08; R += ph_ * pp * 0.08
# jump into the portal: teleport zap + sparkle
tj = EV['jumpin']; jump_swoosh(tj, 0.6, 0, 2.0)
m = int(0.6 * SR); tt = np.arange(m) / SR
zap = np.sin(2 * math.pi * np.cumsum(300 + 2500 * (tt / 0.6) ** 1.5) / SR) * np.exp(-tt * 4) * 0.5 + bandpass(rng.standard_normal(m), 2000, 12000) * np.exp(-tt * 8) * 0.3
add(SFX, zap, EV['gone'] - 0.1, 0.8); sparkle(EV['gone'] - 0.1, 0.9, 0.12, 50, 3000, 9000)
# lava floods the tower top
n_ = int(1.6 * SR); tt = np.arange(n_) / SR
flood = lp_noise(1.6, 60, 1200) * np.minimum(1, tt / 0.15) * np.exp(-tt * 1.6) + np.sin(2 * math.pi * (40 + 40 * np.exp(-tt * 5)) * tt) * np.exp(-tt * 2) * 0.6
add(SFX, flood, 33.0, 0.8)
# countdown: tick every second from 30 down to 0, higher and louder in the last 10
for k in range(31):
    t = 3.0 + k; left = 30 - k
    m = int(0.07 * SR); tt = np.arange(m) / SR
    f = 1500 if left > 10 else 2100
    add(SFX, np.sin(2 * math.pi * f * tt) * np.exp(-tt * 55), t, 0.10 if left > 10 else 0.2, 0.3)
# start horn at 3.0 (GO)
n_ = int(0.8 * SR); tt = np.arange(n_) / SR
horn = sum(np.sign(np.sin(2 * math.pi * f * tt)) for f in (233, 294, 349)) / 3
add(SFX, bandpass(horn, 150, 4000) * np.minimum(1, tt / 0.02) * np.exp(-tt * 2.2) * 0.45, 3.0, 0.7)
# end-of-timer buzzer, swallowed by the flood
n_ = int(0.7 * SR); tt = np.arange(n_) / SR
add(SFX, bandpass(np.sign(np.sin(2 * math.pi * 98 * tt)), 80, 2500) * np.exp(-tt * 3) * 0.4, 33.0, 0.6)
# lava cubes splashing out in the hook and during the climb
for (t0, x0, y0) in EV['blobs']:
    if t0 < 0: continue
    m = int(0.3 * SR); tt = np.arange(m) / SR
    add(SFX, lp_noise(0.3, 150, 2500) * np.exp(-tt * 12) + np.sin(2 * math.pi * (90 + 60 * tt) * tt) * np.exp(-tt * 10) * 0.4, t0, 0.35, float(np.clip(x0 / 20, -0.8, 0.8)))
# --- the reveal: lights switch on, room tone, giant
m = int(0.3 * SR); tt = np.arange(m) / SR
add(SFX, np.sin(2 * math.pi * (120 * np.exp(-tt * 30) + 60) * tt) * np.exp(-tt * 18) + lp_noise(0.3, 800, 6000) * np.exp(-tt * 60) * 0.6, 33.42, 0.9)
n_ = int(11.6 * SR); tt = np.arange(n_) / SR
room = bandpass(rng.standard_normal(n_), 60, 400) * 0.12 + np.sin(2 * math.pi * 50 * tt) * 0.02
add(SFX, room * np.minimum(1, tt / 0.3), 33.45, 1.0)
m = int(3.0 * SR); tt = np.arange(m) / SR
boom = np.sin(2 * math.pi * np.cumsum(28 + 70 * np.exp(-tt * 6)) / SR) * np.exp(-tt * 1.4)
add(SFX, np.tanh(boom * 1.6) * 0.9, 33.45, 1.0)
add(SFX, np.tanh(boom * 1.4) * 0.7, 35.0, 0.7)        # giant leans in: creak + rumble
n_ = int(1.2 * SR); tt = np.arange(n_) / SR
creak = bandpass(np.sign(np.sin(2 * math.pi * np.cumsum(60 + 25 * np.sin(2 * math.pi * 1.3 * tt)) / SR)), 100, 1500) * np.sin(np.pi * tt / 1.2) * 0.25
add(SFX, creak, 34.8, 0.6)
# kids pop back on the rim
pop(EV['back'], 0.45); sparkle(EV['back'], 0.7, 0.1, 40, 3000, 8000); coin_arp(EV['back'] + 0.05, [84, 88, 91], 0.08, 0.05, 'sine')
# giant hand reaches: deep whoosh + rumble
n_ = int(1.6 * SR); u = np.arange(n_) / n_
add(SFX, bandpass(rng.standard_normal(n_), 60, 900) * np.sin(np.pi * u) ** 2 * 0.8, EV['reach'], 0.9)
thud(EV['reach'] + 1.4, 0.6)

# ---- music: one continuous 132 BPM groove, never drops out
bar = 4 * beat
PROG_A = PROG
PROG_B = [(50, [62, 65, 69]), (46, [58, 62, 65]), (43, [55, 58, 62]), (45, [57, 61, 64])]
def lvl(t):
    if t < 3.0: return 3
    if t < 15.4: return 4
    if t < 17.8: return 3
    if t < 33.3: return 4
    if t < 39.5: return 3
    return 4
nb = int(math.ceil(DUR / bar))
for k in range(nb):
    tb = k * bar
    PROG = PROG_B if tb >= 33.4 - bar * 0.5 else PROG_A
    groove(tb, min(tb + bar, DUR + 0.5), level=lvl(tb), ci=k)
PROG = PROG_A
impact(0.0, 1.0); impact(3.0, 0.9)
for x, g in [(EV['pad'][1], 0.8), (15.4, 0.6), (EV['max_top'], 0.7), (33.45, 1.4), (EV['back'], 0.6), (39.7, 1.0)]:
    impact(x, g)
for a_, b_, g in [(1.6, 3.0, 0.7), (12.1, EV['pad'][1], 0.6), (21.4, 22.3, 0.5), (31.6, 33.45, 1.1), (38.6, 39.7, 0.7)]:
    riser(a_, b_, g)
for a_, b_, g in [(2.3, 2.99, 0.8), (32.3, 33.42, 1.0)]:
    snare_roll(a_, b_, g)
stab(DUR - 0.42, [62, 65, 69, 74], 1.3, 0.4); kick(DUR - 0.42, 1.2)
ML += PADBUF[0] * SC; MR += PADBUF[1] * SC

# ---- voices
venv = np.zeros(N)
for k_, Ln in TL.items():
    a, sr = sf.read(f'/home/user/audio7/{k_}.wav')
    a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    a = bandpass(a, 70 if Ln['spk'] == 'G' else 90, 11000)
    a = a / (np.sqrt(np.mean(a ** 2)) + 1e-9) * 0.2
    spk = Ln['spk']; g = {'N': 1.05, 'M': 1.0, 'Z': 1.0, 'G': 1.15}[spk]
    pan = {'N': 0.0, 'M': 0.12, 'Z': -0.12, 'G': 0.0}[spk]
    add(VOX, a, Ln['start'], g, pan)
    if spk == 'G':   # big room echo for the giant
        for d_, gg in [(0.09, 0.25), (0.19, 0.16), (0.31, 0.1)]:
            add(VOX, bandpass(a, 80, 2500), Ln['start'] + d_, gg * g, rng.uniform(-0.4, 0.4))
    elif spk != 'N':
        add(VOX, bandpass(a, 200, 4000), Ln['start'] + 0.09, 0.1 * g, -pan)
    i0 = int(Ln['start'] * SR); venv[i0:i0 + len(a)] = 1
kk = int(0.15 * SR); venv = np.convolve(venv, np.ones(kk) / kk, mode='same')
duck = 1 - 0.42 * np.clip(venv, 0, 1); duck_sfx = 1 - 0.4 * np.clip(venv, 0, 1)
mixL = VL * 1.25 + ML * duck * 0.6 + L * duck_sfx * 0.9
mixR = VR * 1.25 + MR * duck * 0.6 + R * duck_sfx * 0.9
fade = np.ones(N); fl = int(0.3 * SR); fade[-fl:] = np.linspace(1, 0, fl) ** 2
mixL *= fade; mixR *= fade
def soft(x, thr=0.8):
    y = np.copy(x); m = np.abs(x) > thr
    y[m] = np.sign(x[m]) * (thr + (1 - thr) * np.tanh((np.abs(x[m]) - thr) / (1 - thr)))
    return y
mix = np.stack([mixL, mixR], 1)
mix = mix / np.percentile(np.abs(mix), 99.95) * 0.85
mix = soft(mix) * 0.95
sf.write('/home/user/audio7/mix7.wav', mix.astype(np.float32), SR)
q = np.sqrt(np.mean(mix.reshape(-1, SR // 4, 2)[:int(N // (SR // 4))] ** 2, axis=(1, 2)))
print('peak', np.abs(mix).max().round(3), 'rms dBFS', round(20 * np.log10(np.sqrt(np.mean(mix ** 2))), 1), 'min quarter-sec dB', round(20 * np.log10(q.min()), 1))
