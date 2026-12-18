"""Whistle Town sound: voices, original suspense score, sound effects, mix to -14 LUFS.
usage: python3 audio8.py TIMELINE.json VOICE_DIR EXT OUT.wav [MUSIC_FILE]
With MUSIC_FILE (the repo's music/ track) that track plays under the voices instead of the built-in score."""
import sys, json, math, subprocess, re
import numpy as np, soundfile as sf
sys.path.insert(0, __import__('os').path.dirname(__file__))
from timeline import load as load_voice

TLP, VDIR, EXT, OUT = sys.argv[1:5]
MUSIC = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else ''
TL = json.load(open(TLP)); LN = TL['lines']
SR = 44100; DUR = TL['total']; N = int(SR * DUR) + SR // 10
rng = np.random.default_rng(8)
MUS = np.zeros((N, 2)); HITS = np.zeros((N, 2)); SFX = np.zeros((N, 2)); VOX = np.zeros((N, 2))
SH = {n: s for n, s in TL['shots']}

def bandpass(x, lo, hi, order=4):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if lo: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** order)
    if hi: m *= 1 / (1 + (f / hi) ** order)
    return np.fft.irfft(X * m, len(x))
def add(bus, sig, t0, g=1.0, pan=0.0):
    i = int(round(t0 * SR))
    if sig.ndim == 1:
        gl = g * math.cos((pan + 1) * math.pi / 4) * 1.414; gr = g * math.sin((pan + 1) * math.pi / 4) * 1.414
        sig = np.stack([sig * gl, sig * gr], 1)
    else: sig = sig * g
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N - i)
    if n > 0: bus[i:i + n] += sig[:n]
def env_ad(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def noise(sec): return rng.standard_normal(int(sec * SR))
def reverb(x, dec=1.8, wet=0.35, pre=0.02):
    n = int(dec * SR); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / dec)
    ir = bandpass(ir, 150, 6000); ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n; X = np.fft.rfft(x, L); y = np.fft.irfft(X * np.fft.rfft(ir, L), L)
    out = np.zeros(L); out[:len(x)] += x * (1 - wet)
    k = int(pre * SR); out[k:] += y[:L - k] * wet * 1.5
    return out

# ------------------------------------------------------------------ voices
venv = np.zeros(N)
for k, (a, b) in LN.items():
    if k.startswith('W'): continue
    v = load_voice(f'{VDIR}/{k}.{EXT}').astype(np.float64)
    v = bandpass(v, 80, 12000)
    v = v / (np.sqrt(np.mean(v ** 2)) + 1e-9) * 0.12
    pan = 0.1 if k == 'M1' else (-0.1 if k == 'G1' else 0.0)
    add(VOX, v, a, 1.0, pan)
    if k[0] in 'MG':
        add(VOX, bandpass(v, 300, 3500), a + 0.08, 0.12, -pan)
    i0 = int(a * SR); venv[i0:i0 + len(v)] = 1
kk = int(0.12 * SR); venv = np.convolve(venv, np.ones(kk) / kk, mode='same')

# ------------------------------------------------------------------ sound effects
def whoosh(t, dur=0.55, g=0.5, lo=300, hi=4000, pan=0.0):
    n = int(dur * SR); u = np.arange(n) / n
    s = bandpass(noise(dur), lo, hi) * np.sin(np.pi * u ** 0.7) ** 2
    s += 0.25 * np.sin(2 * np.pi * np.cumsum(np.linspace(180, 90, n)) / SR) * np.sin(np.pi * u) ** 2
    add(SFX, s / (np.abs(s).max() + 1e-9), t - dur * 0.55, g, pan)
def boom(t, g=1.0, dur=2.5, f0=55):
    n = int(dur * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.6 * np.exp(-tt * 6))) / SR) * np.exp(-tt * 2.2)
    s += bandpass(noise(dur), 30, 300) * np.exp(-tt * 3) * 0.6
    add(SFX, np.tanh(s * 1.5) * 0.8, t, g)
def rumble(t, dur, g=0.6):
    n = int(dur * SR); u = np.arange(n) / n
    s = bandpass(noise(dur), 25, 180) * np.sin(np.pi * u) ** 0.6 * 1.6
    s += bandpass(noise(dur), 200, 1200) * (rng.random(n) < 0.0009).astype(float).cumsum() % 2 * 0.08
    add(SFX, s, t, g)
def crumble(t, dur=1.4, g=0.4, pan=-0.3):
    n = int(dur * SR); s = np.zeros(n)
    for _ in range(int(dur * 18)):
        i = rng.integers(0, n - 4000); m = rng.integers(800, 4000)
        s[i:i + m] += bandpass(rng.standard_normal(m), 200, 3000) * np.exp(-np.arange(m) / (m / 4)) * rng.uniform(0.2, 1)
    add(SFX, s, t, g, pan)
def tick(t, g=0.25, f=2800):
    n = int(0.05 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * tt) + 0.5 * bandpass(rng.standard_normal(n), 2000, 8000)) * np.exp(-tt * 120)
    add(SFX, s, t, g, 0.1)
def clunk(t, g=0.7):
    n = int(0.6 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 140 * tt) + 0.6 * np.sin(2 * np.pi * 377 * tt) + 0.3 * np.sin(2 * np.pi * 911 * tt)) * np.exp(-tt * 9)
    s += bandpass(rng.standard_normal(n), 500, 5000) * np.exp(-tt * 60) * 0.6
    add(SFX, reverb(s, 1.2, 0.3), t, g)
def whistle(t, notes, dur, g, base_oct=0, breath=0.12, vib=5.5, giant=False):
    """notes: list of (midi, rel_start, rel_len) ; glide between notes"""
    n = int(dur * SR); tt = np.arange(n) / SR
    f = np.zeros(n); amp = np.zeros(n)
    for m, s0, ln in notes:
        i0 = int(s0 * SR); i1 = min(n, int((s0 + ln) * SR))
        f[i0:i1] = hz(m + 12 * base_oct)
        a = np.ones(i1 - i0); r = min(len(a) // 3, int(0.05 * SR)); a[:r] = np.linspace(0, 1, r); a[-r:] = np.linspace(1, 0, r)
        amp[i0:i1] = np.maximum(amp[i0:i1], a)
    k = int(0.04 * SR); f = np.convolve(np.maximum.accumulate(f + (f == 0) * 0) if False else f, np.ones(k) / k, mode='same')
    nz = f > 0; f[~nz] = np.interp(np.where(~nz)[0], np.where(nz)[0], f[nz])
    f = f * (1 + 0.012 * np.sin(2 * np.pi * vib * tt) * np.clip(tt / 0.3, 0, 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + 0.08 * np.sin(2 * ph)
    s += bandpass(rng.standard_normal(n), 800 if not giant else 120, 6000 if not giant else 1500) * breath
    s *= amp
    if giant:
        s = s + 0.6 * np.sin(ph / 2) * amp
        s = reverb(s, 3.5, 0.55, 0.05)
    else:
        s = reverb(s, 2.2, 0.3)
        echo = bandpass(s, 600, 3000)
        s2 = np.zeros(len(s) + int(1.5 * SR)); s2[:len(s)] += s
        for d, gg in ((0.42, 0.35), (0.86, 0.18), (1.3, 0.09)):
            i = int(d * SR); s2[i:i + len(echo)] += echo * gg
        s = s2
    add(SFX, s / (np.abs(s).max() + 1e-9), t, g)
def birds(t0, t1, g=0.08):
    for _ in range(int((t1 - t0) * 2.2)):
        t = rng.uniform(t0, t1 - 0.3); n = int(0.18 * SR); tt = np.arange(n) / SR
        f0 = rng.uniform(2800, 4200)
        s = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(2 * np.pi * rng.uniform(14, 24) * tt)) / SR) * np.sin(np.pi * tt / tt[-1]) ** 2
        add(SFX, s, t, g * rng.uniform(0.4, 1), rng.uniform(-0.7, 0.7))
def bed(t0, t1, lo, hi, g, fade=0.3):
    n = int((t1 - t0) * SR)
    if n <= 0: return
    s = bandpass(noise(t1 - t0), lo, hi); e = np.ones(n); k = int(fade * SR); e[:k] = np.linspace(0, 1, k); e[-k:] = np.linspace(1, 0, k)
    add(SFX, s * e / (np.sqrt(np.mean(s ** 2)) + 1e-9) * 0.1, t0, g)
def crickets(t0, t1, g=0.05):
    t = t0
    while t < t1 - 0.2:
        n = int(0.12 * SR); tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * 4300 * tt) * (np.sin(2 * np.pi * 45 * tt) > 0) * np.sin(np.pi * tt / tt[-1])
        add(SFX, s, t, g, rng.uniform(-0.6, 0.6)); t += rng.uniform(0.35, 0.8)

def S(name): return SH[name]
night0 = S('nighttower'); end_t = S('black')
# ambience
bed(0, night0, 200, 2000, 0.6); birds(0.2, S('painting')); birds(S('church'), night0)
bed(S('painting'), S('church'), 80, 600, 0.3)  # room tone
bed(night0, S('lightsout') + 0.6, 100, 900, 0.7); crickets(night0, S('wave'))
crickets(S('nothing'), S('tilt'), 0.06)
# whooshes on cuts / big moves
for nm, g in [('sign', 0.35), ('aerial', 0.5), ('thumbmove', 0.4), ('tiltup', 0.45), ('painting', 0.3), ('arrive', 0.3),
              ('nighttower', 0.45), ('ladder', 0.3), ('wave', 0.55), ('clockstop', 0.35), ('greta', 0.3), ('reveal', 0.6), ('awake', 0.4)]:
    whoosh(S(nm), 0.55, g, pan=rng.uniform(-0.4, 0.4))
whoosh(S('rise') + 0.9, 1.8, 0.8, 200, 3000)          # long rise
# the mountain moves
boom(S('thumbmove') + 0.05, 0.9); rumble(S('thumbmove'), 1.6, 0.7); crumble(S('thumbmove') + 0.2, 1.3, 0.45)
# cloth on the cage
n = int(0.4 * SR); add(SFX, bandpass(noise(0.4), 1500, 7000) * np.sin(np.pi * np.arange(n) / n) ** 2, S('cage') + 0.3, 0.25, -0.3)
# painting: soft creak
# clock ticking from the night tower to the stop
t = math.ceil(night0)
while t < S('clockstop') + 0.75:
    tick(t, 0.22 if t > S('nothing') else 0.12); t += 1.0
for x in np.arange(S('clockstop'), S('clockstop') + 0.75, 0.25): tick(x, 0.3)
clunk(S('clockstop') + 0.75, 0.8)
# Milo's whistle: a little rising tune
W1 = LN['W1'][0]
whistle(W1, [(76, 0.0, 0.3), (79, 0.28, 0.25), (83, 0.52, 0.5)], 1.15, 0.55)
# the valley tilts
boom(S('tilt') + 0.05, 1.1, 3.0, 45); rumble(S('tilt'), 1.8, 0.9); crumble(S('tilt') + 0.4, 1.2, 0.4, 0.3)
n = int(1.6 * SR); tt = np.arange(n) / SR
creak = bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(55 + 20 * np.sin(2 * np.pi * 1.1 * tt)) / SR)), 90, 1400) * np.sin(np.pi * tt / 1.6)
add(SFX, creak * 0.2, S('tilt') + 0.2, 0.7)
# thumb bends
rumble(S('thumbbend'), 1.5, 0.8); crumble(S('thumbbend') + 0.1, 1.2, 0.45, -0.4)
# reveal hit, awake: deep breath of the giant
boom(S('reveal'), 0.9, 3.0, 40)
n = int(1.4 * SR); u = np.arange(n) / n
add(SFX, bandpass(noise(1.4), 60, 500) * np.sin(np.pi * u) ** 2 * 1.2, S('awake') + 0.2, 0.6)
# the giant whistles back (same tune, two octaves down, huge)
W2 = LN['W2'][0]
whistle(W2, [(76, 0.0, 0.45), (79, 0.42, 0.4), (83, 0.8, 1.1)], 2.0, 1.0, base_oct=-2, breath=0.3, vib=3.5, giant=True)
rumble(W2, 2.2, 0.8)
# lights out: power-down + huge boom
lo_ = S('lightsout') + 0.3
n = int(0.7 * SR); tt = np.arange(n) / SR
pd = np.sin(2 * np.pi * np.cumsum(np.linspace(120, 25, n)) / SR) * np.exp(-tt * 3)
add(SFX, pd, lo_, 0.5); boom(lo_, 1.3, 3.0, 38)

# ------------------------------------------------------------------ score: D minor suspense pulse, 100 BPM
BPM = 100; beat = 60 / BPM; bar = 4 * beat
PROG = [(38, [62, 65, 69]), (34, [58, 62, 65]), (31, [55, 58, 62]), (33, [57, 61, 64])]
def saw(f, n, det=(-0.08, 0, 0.08)):
    tt = np.arange(n) / SR; out = np.zeros(n)
    for dd in det:
        ph = (f * (1 + dd / 100) * tt + rng.random()) % 1; out += 2 * ph - 1
    return out / len(det)
def pad(t0, t1, notes, g):
    n = int((t1 - t0) * SR)
    if n <= 0: return
    s = sum(saw(hz(m), n) for m in notes)
    s = bandpass(s, 120, 1800)
    e = np.ones(n); k = min(n // 3, int(0.4 * SR)); e[:k] = np.linspace(0, 1, k); e[-k:] = np.linspace(1, 0, k)
    add(MUS, s * e * 0.12, t0, g, 0)
def pulse(t, m, g):   # bass 8th pulse
    n = int(beat / 2 * SR * 0.9); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * hz(m) * tt) + 0.4 * np.sin(4 * np.pi * hz(m) * tt)) * np.exp(-tt * 7)
    add(MUS, s, t, g)
def hat(t, g):
    n = int(0.04 * SR); s = bandpass(rng.standard_normal(n), 7000, 14000) * np.exp(-np.arange(n) / SR * 90)
    add(MUS, s, t, g, rng.uniform(-0.3, 0.3))
def kick(t, g):
    n = int(0.35 * SR); tt = np.arange(n) / SR
    add(MUS, np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 9), t, g)
def hit(t, g):
    kick(t, g * 1.3); n = int(2.5 * SR); tt = np.arange(n) / SR
    s = bandpass(noise(2.5), 40, 3000) * np.exp(-tt * 2.5) * 0.5 + np.sin(2 * np.pi * 36 * tt) * np.exp(-tt * 1.5)
    add(MUS, reverb(s, 2.5, 0.4), t, g * 0.8)
def riser(t0, t1, g):
    n = int((t1 - t0) * SR); u = np.arange(n) / n
    s = bandpass(noise(t1 - t0), 400, 9000) * u ** 2 + 0.3 * np.sin(2 * np.pi * np.cumsum(200 + 900 * u ** 2) / SR) * u ** 2
    add(MUS, s, t0, g)
def riser_h(t0, t1, g):
    global MUS
    keep = MUS; MUS = HITS; riser(t0, t1, g); MUS = keep
def hit_h(t, g):
    global MUS
    keep = MUS; MUS = HITS; hit(t, g); MUS = keep
def lvl(t):
    if t < S('nighttower'): return 2
    if t < S('nothing'): return 3
    if t < S('tilt'): return 1         # "nothing happened" - only the drone and the clock
    if t < S('rise'): return 4
    if t < S('awake'): return 2
    if t < S('lightsout') + 0.3: return 3
    return 0
if MUSIC:   # the chosen music track, looped, with the same loud/quiet shape as the story
    tr, tsr = sf.read(MUSIC, always_2d=True); tr = tr[:, :2] if tr.shape[1] > 1 else np.repeat(tr, 2, 1)
    if tsr != SR:
        idx = np.arange(int(len(tr) * SR / tsr)) * tsr / SR
        tr = np.stack([np.interp(idx, np.arange(len(tr)), tr[:, c]) for c in range(2)], 1)
    reps = N // len(tr) + 1; MUS[:] = np.tile(tr, (reps, 1))[:N]
    gmap = {0: 0.0, 1: 0.45, 2: 0.8, 3: 1.0, 4: 1.12}
    g = np.array([gmap[lvl(i / SR)] for i in range(0, N, SR // 100)])
    g = np.convolve(np.repeat(g, SR // 100)[:N], np.ones(SR // 5) / (SR // 5), mode='same')
    if len(g) < N: g = np.pad(g, (0, N - len(g)), mode='edge')
    MUS *= g[:, None]
else:
    nb = int(DUR / bar) + 1
    for k in range(nb):
        tb = k * bar; root, ch = PROG[k % 4]
        if tb > end_t: break
        L_ = lvl(tb)
        if L_ == 0: continue
        pad(tb, min(tb + bar + 0.3, S('lightsout') + 0.4), ch, 0.6 if L_ < 3 else 0.8)
        for i in range(8):
            t = tb + i * beat / 2
            if t >= S('lightsout') + 0.3: break
            L2 = lvl(t)
            if L2 >= 2: pulse(t, root + (12 if i % 4 == 3 else 0), 0.35 if L2 == 2 else 0.5)
            if L2 >= 3: hat(t + beat / 4, 0.12)
            if L2 >= 4 and i % 2 == 0: kick(t, 0.6)
            if L2 == 1 and i % 4 == 0: pulse(t, root - 12 + 12, 0.18)
riser_h(S('whistle') - 1.2, S('whistle'), 0.25)
riser_h(S('rise'), S('reveal'), 0.5)
hit_h(0.0, 0.7); hit_h(S('thumbmove') + 0.05, 0.6); hit_h(S('nighttower'), 0.55); hit_h(S('tilt'), 0.8); hit_h(S('reveal'), 1.0); hit_h(S('lightsout') + 0.3, 1.0)

# ------------------------------------------------------------------ mix
def lufs(x):
    sf.write('/tmp/_m.wav', x.astype(np.float32), SR)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', '/tmp/_m.wav', '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
duck = 1 - 0.35 * np.clip(venv, 0, 1)
v_l = lufs(VOX); m_l = lufs(MUS); s_l = lufs(SFX); h_l = lufs(HITS)
MUS *= 10 ** ((v_l - 16 - m_l) / 20)      # music 16 dB under the voices
HITS *= 10 ** ((v_l - 13 - h_l) / 20)     # story hits and risers a little above the music bed
MUS += HITS
SFX *= 10 ** ((v_l - 9 - s_l) / 20)       # effects sit under the voices too
mix = VOX + MUS * duck[:, None] + SFX * (1 - 0.3 * np.clip(venv, 0, 1))[:, None]
fl = int(0.05 * SR); mix[:fl] *= np.linspace(0, 1, fl)[:, None]
for it in range(3):
    g = 10 ** ((-14 - lufs(mix)) / 20); mix *= g
    pk = np.abs(mix).max()
    if pk > 0.89:   # soft limit peaks above -1 dBFS
        thr = 0.7; a = np.abs(mix); m = a > thr
        mix[m] = np.sign(mix[m]) * (thr + (0.89 - thr) * np.tanh((a[m] - thr) / (0.89 - thr)))
print('voice-music gap dB', round(lufs(VOX) - lufs(MUS * duck[:, None]), 1), 'final LUFS', round(lufs(mix), 2), 'peak', round(float(np.abs(mix).max()), 3))
sf.write(OUT, mix.astype(np.float32), SR, subtype='PCM_24')
