"""Snowman sound: voices (giant pitched down, Mia optionally up), sound effects, music, mix to -14 LUFS.
usage: python3 audio9.py TIMELINE.json VOICE_DIR EXT OUT.wav [MUSIC_FILE]
With MUSIC_FILE that track plays under the voices (looped, shaped to the story); without it a built-in
creepy music-box score plays. Env: GIANT_PITCH (default 0.84), MIA_PITCH (default 1.0)."""
import sys, os, json, math, subprocess, re
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import load as load_voice

TLP, VDIR, EXT, OUT = sys.argv[1:5]
MUSIC = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else ''
GP = float(os.environ.get('GIANT_PITCH') or 0.84)
MP = float(os.environ.get('MIA_PITCH') or 1.0)
TP = float(os.environ.get('THEO_PITCH') or 1.0)
TL = json.load(open(TLP)); LN = TL['lines']
SR = 44100; DUR = TL['total']; N = int(SR * DUR) + SR // 10
rng = np.random.default_rng(9)
MUS = np.zeros((N, 2)); HITS = np.zeros((N, 2)); SFX = np.zeros((N, 2)); VOX = np.zeros((N, 2))
SH = {n: s for n, s in TL['shots']}
SHN = [n for n, s in TL['shots']]
def S(name): return SH[name]
def D(name):
    i = SHN.index(name); return (SH[SHN[i + 1]] if i + 1 < len(SHN) else DUR) - SH[name]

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
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def noise(sec): return rng.standard_normal(max(1, int(sec * SR)))
def reverb(x, dec=1.8, wet=0.35, pre=0.02):
    n = int(dec * SR); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / dec)
    ir = bandpass(ir, 150, 6000); ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n; X = np.fft.rfft(x, L); y = np.fft.irfft(X * np.fft.rfft(ir, L), L)
    out = np.zeros(L); out[:len(x)] += x * (1 - wet)
    k = int(pre * SR); out[k:] += y[:L - k] * wet * 1.5
    return out

def pitch(a, r):
    """pitch by ratio r, same length (ffmpeg asetrate + atempo)."""
    if abs(r - 1) < 1e-3: return a
    sf.write('/tmp/_p_in.wav', a.astype(np.float32), SR)
    t = 1 / r; chain = []
    while t > 2.0: chain.append('atempo=2.0'); t /= 2
    while t < 0.5: chain.append('atempo=0.5'); t /= 0.5
    chain.append(f'atempo={t:.5f}')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/_p_in.wav', '-af',
                    f'asetrate={int(SR * r)},aresample={SR},' + ','.join(chain), '/tmp/_p_out.wav'], check=True)
    b, _ = sf.read('/tmp/_p_out.wav')
    if b.ndim > 1: b = b.mean(1)
    out = np.zeros(len(a)); n = min(len(a), len(b)); out[:n] = b[:n]
    return out

# ------------------------------------------------------------------ voices
venv = np.zeros(N)
for k, (a, b) in LN.items():
    v = load_voice(f'{VDIR}/{k}.{EXT}').astype(np.float64)
    if k[0] == 'G':
        v = pitch(v, GP)
        v = bandpass(v, 60, 9000)
        sub = pitch(v, 0.5) * 0.25          # a darker double an octave down
        v = v + bandpass(sub, 40, 600)
    elif k[0] in 'MT':
        v = pitch(v, MP if k[0] == 'M' else TP); v = bandpass(v, 120, 12000)
    else:
        v = bandpass(v, 80, 12000)
    v = v / (np.sqrt(np.mean(v ** 2)) + 1e-9) * 0.12
    pan = 0.1 if k[0] == 'M' else 0.0
    if k[0] == 'G':
        w = reverb(v, 2.6, 0.32, 0.04); add(VOX, w / (np.sqrt(np.mean(w ** 2)) + 1e-9) * 0.12, a, 1.0)
    else:
        add(VOX, v, a, 1.0, pan)
        if k[0] == 'M': add(VOX, bandpass(v, 300, 3500), a + 0.08, 0.1, -pan)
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
def pff(t, g=0.6, pan=0.0, big=1.0):
    """a fingertip tapping a snowman: soft thud + snow puff."""
    n = int(0.5 * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(95 + 80 * np.exp(-tt * 40)) / SR) * np.exp(-tt * 18) * 0.9 * big
    s += bandpass(noise(0.5), 900, 7000) * np.exp(-tt * 9) * 0.45
    add(SFX, s, t, g, pan)
def knock(t, g=0.7):
    """knuckle on glass"""
    n = int(0.35 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 1850 * tt) * 0.5 + np.sin(2 * np.pi * 3120 * tt) * 0.3 + np.sin(2 * np.pi * 260 * tt)) * np.exp(-tt * 28)
    s += bandpass(noise(0.35), 2000, 9000) * np.exp(-tt * 70) * 0.4
    add(SFX, reverb(s, 0.8, 0.2), t, g)
def clunk(t, g=0.7, pan=0.0):
    n = int(0.6 * SR); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 140 * tt) + 0.6 * np.sin(2 * np.pi * 377 * tt) + 0.3 * np.sin(2 * np.pi * 911 * tt)) * np.exp(-tt * 9)
    s += bandpass(rng.standard_normal(n), 500, 5000) * np.exp(-tt * 60) * 0.6
    add(SFX, reverb(s, 1.2, 0.3), t, g, pan)
def crunch(t0, t1, rate, g=0.35):
    """footsteps / rolling in snow"""
    t = t0
    while t < t1:
        n = int(0.12 * SR); s = bandpass(rng.standard_normal(n), 600, 6000) * np.exp(-np.arange(n) / SR * 30)
        s *= (rng.random(n) < 0.35)
        add(SFX, s, t, g * rng.uniform(0.6, 1), rng.uniform(-0.3, 0.3)); t += rate * rng.uniform(0.85, 1.15)
def creak(t, dur=0.9, g=0.4):
    n = int(dur * SR); tt = np.arange(n) / SR
    s = bandpass(np.sign(np.sin(2 * np.pi * np.cumsum(70 + 35 * np.sin(2 * np.pi * 1.7 * tt)) / SR)), 200, 2500)
    add(SFX, s * np.sin(np.pi * tt / dur) * 0.25, t, g)
def wind(t0, t1, g):
    n = int((t1 - t0) * SR)
    if n <= 0: return
    tt = np.arange(n) / SR
    s = bandpass(noise(t1 - t0), 250, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * tt + 1) * np.sin(2 * np.pi * 0.07 * tt))
    e = np.ones(n); k = min(n // 3, int(0.4 * SR)); e[:k] = np.linspace(0, 1, k); e[-k:] = np.linspace(1, 0, k)
    s2 = np.stack([s * e, np.roll(s, 3000) * e], 1)
    add(SFX, s2 / (np.sqrt(np.mean(s2 ** 2)) + 1e-9) * 0.08, t0, g)
def bells(t0, t1, g=0.05):   # far sleigh bells in the day shots
    t = t0
    while t < t1 - 0.2:
        n = int(0.25 * SR); tt = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * f * tt) for f in (2900, 4100, 5300)) * np.exp(-tt * 20) / 3
        add(SFX, s, t, g * rng.uniform(0.5, 1), rng.uniform(-0.5, 0.5)); t += rng.uniform(0.09, 0.16)
def sneeze_burst(t, g=0.7):
    n = int(0.9 * SR); tt = np.arange(n) / SR
    s = bandpass(noise(0.9), 400, 8000) * np.exp(-tt * 5) + bandpass(noise(0.9), 60, 400) * np.exp(-tt * 9) * 1.5
    add(SFX, s, t, g)

wind(0, DUR - 0.5, 0.8)
bells(S('rowday'), S('toomany')); bells(S('morning'), S('hug'), 0.035); bells(S('newsm'), S('found'), 0.03)
for nm in SHN:
    if nm in ('blink1', 'black', 'freeze', 'between', 'theoq', 'theoq2', 'hugclose', 'blink2', 'blink3'): continue
    whoosh(S(nm), 0.45, 0.25, pan=rng.uniform(-0.4, 0.4))
whoosh(S('hiding'), 0.7, 0.5, 150, 2500)
def blinkclick(t, g=0.5):   # a tiny wet click when a snowman blinks
    n = int(0.12 * SR); tt = np.arange(n) / SR
    s_ = (np.sin(2 * np.pi * 1400 * tt) * np.exp(-tt * 90) + bandpass(rng.standard_normal(n), 2000, 9000) * np.exp(-tt * 120) * 0.5)
    add(SFX, reverb(s_, 0.5, 0.15), t, g)
for k, off in (('N1', -0.4), ('N15', -0.4)): blinkclick(LN[k][1] + off + 0.05, 0.9)
blinkclick(LN['N8'][0] + 0.5, 0.9)
# taps
pff(S('hook') + 0.55, 0.8, -0.2, 1.3); pff(S('hook') + 1.6, 0.6, -0.2)
for i in range(3): pff(S('tap') + 0.1 + i * D('tap') * 0.33, 0.7, -0.3 + 0.3 * i)
crunch(S('build'), S('take'), 0.22, 0.3)
pff(S('take') + D('take') * 0.6, 0.5); whoosh(S('take') + D('take') * 0.85, 0.6, 0.5, 400, 5000)
for i in range(2): pff(S('taps') + 0.1 + i * D('taps') * 0.27, 0.75, -0.4 + 0.3 * i)
pff(S('hundred') + 0.45, 0.9, 0.0, 1.2)
# lights go out street by street
for k, t0 in enumerate((0.35, 0.6, 0.85, 0.95, 1.1, 1.2)):
    clunk(S('lightsout') + t0, 0.55 + 0.05 * k, -0.5 + 0.2 * k)
boom(S('lightsout') + 1.25, 0.9, 3.0, 40)
boom(S('between') + 0.2, 0.5, 2.0, 60)
# the swap
crunch(S('roll'), S('freeze') - 0.1, 0.07, 0.4)
boom(S('freeze'), 0.4, 1.5, 70)
creak(S('runhome') + D('runhome') - 0.55, 0.8, 0.6); crunch(S('runhome'), S('newsm') - 0.2, 0.15, 0.45)
boom(S('found'), 1.1, 3.0, 36)

# ------------------------------------------------------------------ score
BPM = 104; beat = 60 / BPM; bar = 3 * beat          # a slow, creepy waltz
PROG = [(45, [57, 60, 64]), (41, [53, 57, 60]), (43, [55, 59, 62]), (40, [52, 56, 59])]   # Am F G E
MEL = [76, 72, 69, 72, 76, 79, 77, 74, 71, 74, 77, 76, 72, 69, 72, 71, 68, 64]
def celesta(t, m, g):
    n = int(1.6 * SR); tt = np.arange(n) / SR; f = hz(m)
    s = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 6) + 0.15 * np.sin(2 * np.pi * 4.2 * f * tt) * np.exp(-tt * 12))
    s *= np.exp(-tt * 2.4) * (1 - np.exp(-tt * 400))
    add(MUS, s * 0.5, t, g, rng.uniform(-0.3, 0.3))
def pad(t0, t1, notes, g):
    n = int((t1 - t0) * SR)
    if n <= 0: return
    tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * hz(m) * tt + rng.random() * 6) + 0.3 * np.sin(2 * np.pi * hz(m) * 1.003 * tt) for m in notes)
    e = np.ones(n); k = min(n // 3, int(0.4 * SR)); e[:k] = np.linspace(0, 1, k); e[-k:] = np.linspace(1, 0, k)
    add(MUS, s * e * 0.06, t0, g, 0)
def pulse(t, m, g):
    n = int(beat * SR * 0.9); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * hz(m) * tt) + 0.4 * np.sin(4 * np.pi * hz(m) * tt)) * np.exp(-tt * 6)
    add(MUS, s, t, g)
def kick(t, g):
    n = int(0.35 * SR); tt = np.arange(n) / SR
    add(MUS, np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 9), t, g)
def hat(t, g):
    n = int(0.04 * SR); s = bandpass(rng.standard_normal(n), 7000, 14000) * np.exp(-np.arange(n) / SR * 90)
    add(MUS, s, t, g, rng.uniform(-0.3, 0.3))
def hit(bus_g, t, g):
    n = int(2.5 * SR); tt = np.arange(n) / SR
    s = bandpass(noise(2.5), 40, 3000) * np.exp(-tt * 2.5) * 0.5 + np.sin(2 * np.pi * 36 * tt) * np.exp(-tt * 1.5)
    s2 = reverb(s, 2.5, 0.4)
    add(HITS, s2, t, g)
    n = int(0.35 * SR); tt = np.arange(n) / SR
    add(HITS, np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 9), t, g * 1.3)
def riser(t0, t1, g):
    n = int((t1 - t0) * SR); u = np.arange(n) / n
    s = bandpass(noise(t1 - t0), 400, 9000) * u ** 2 + 0.3 * np.sin(2 * np.pi * np.cumsum(200 + 900 * u ** 2) / SR) * u ** 2
    add(HITS, s, t0, g)

def lvl(t):
    if t < S('hook'): return 1               # the blink: almost nothing
    if t < S('build'): return 2              # music-box waltz
    if t < S('morning'): return 3            # Theo goes out
    if t < S('hug'): return 2
    if t < S('lightsout'): return 2
    if t < S('count'): return 1              # lights out
    if t < S('melt'): return 3
    if t < S('hundred'): return 4            # the swap
    if t < S('newsm'): return 2
    if t < S('blink3'): return 3
    if t < S('found'): return 1              # the last blink: hold your breath
    if t < S('black'): return 4
    return 0
if MUSIC:
    tr, tsr = sf.read(MUSIC, always_2d=True); tr = tr[:, :2] if tr.shape[1] > 1 else np.repeat(tr, 2, 1)
    if tsr != SR:
        idx = np.arange(int(len(tr) * SR / tsr)) * tsr / SR
        tr = np.stack([np.interp(idx, np.arange(len(tr)), tr[:, c]) for c in range(2)], 1)
    reps = N // len(tr) + 1; MUS[:] = np.tile(tr, (reps, 1))[:N]
    gmap = {0: 0.0, 1: 0.4, 2: 0.8, 3: 1.0, 4: 1.12}
    g = np.array([gmap[lvl(i / SR)] for i in range(0, N, SR // 100)])
    g = np.convolve(np.repeat(g, SR // 100)[:N], np.ones(SR // 5) / (SR // 5), mode='same')
    if len(g) < N: g = np.pad(g, (0, N - len(g)), mode='edge')
    MUS *= g[:, None]
else:
    nb = int(DUR / bar) + 1; mi = 0
    for k in range(nb):
        tb = k * bar; root, ch = PROG[k % 4]
        if tb >= S('black'): break
        for i in range(3):
            t = tb + i * beat
            if t >= S('black'): break
            L_ = lvl(t)
            if L_ == 0: continue
            if L_ >= 2 and i == 0: pulse(t, root - 12 if L_ < 4 else root, 0.45 if L_ < 3 else 0.6)
            if L_ >= 2: celesta(t, MEL[mi % len(MEL)] - (12 if L_ >= 3 and mi % 2 else 0), 0.35 if L_ == 2 else 0.28); mi += 1
            if L_ >= 3 and i > 0: celesta(t + beat / 2, ch[(i + k) % 3] + 12, 0.15)
            if L_ >= 3: hat(t + beat / 2, 0.1)
            if L_ >= 4: kick(t, 0.55 if i == 0 else 0.3)
            if L_ == 1 and i == 0: pulse(t, root - 12, 0.25)
        if lvl(tb) >= 1: pad(tb, min(tb + bar + 0.3, S('black')), [m - 12 for m in ch], 0.8 if lvl(tb) < 3 else 1.0)
riser(S('lightsout') + 0.2, S('lightsout') + 1.25, 0.25)
riser(S('freeze') - 1.0, S('freeze'), 0.3)
riser(S('blink3'), S('found'), 0.35)
for t, g in ((0.0, 0.5), (S('hook'), 0.8), (S('take') + D('take') * 0.85, 0.7), (S('blink2') + 0.55, 0.6), (S('lightsout') + 1.25, 0.9),
             (S('hiding'), 0.7), (S('freeze'), 0.6), (S('found'), 1.0)):
    hit(None, t, g)

# ------------------------------------------------------------------ mix
def lufs(x):
    sf.write('/tmp/_m.wav', x.astype(np.float32), SR)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', '/tmp/_m.wav', '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
duck = 1 - 0.35 * np.clip(venv, 0, 1)
v_l = lufs(VOX); m_l = lufs(MUS); s_l = lufs(SFX); h_l = lufs(HITS)
MUS *= 10 ** ((v_l - 16 - m_l) / 20)      # music 16 dB under the voices
HITS *= 10 ** ((v_l - 13 - h_l) / 20)
MUS += HITS
SFX *= 10 ** ((v_l - 9 - s_l) / 20)
mix = VOX + MUS * duck[:, None] + SFX * (1 - 0.3 * np.clip(venv, 0, 1))[:, None]
e0 = int(S('black') * SR) + int(0.9 * SR)     # fade out in the black
if e0 < N: mix[e0:] *= np.linspace(1, 0, N - e0)[:, None] ** 2
fl = int(0.05 * SR); mix[:fl] *= np.linspace(0, 1, fl)[:, None]
for it in range(3):
    g = 10 ** ((-14 - lufs(mix)) / 20); mix *= g
    pk = np.abs(mix).max()
    if pk > 0.89:
        thr = 0.7; a = np.abs(mix); m = a > thr
        mix[m] = np.sign(mix[m]) * (thr + (0.89 - thr) * np.tanh((a[m] - thr) / (0.89 - thr)))
print('voice-music gap dB', round(lufs(VOX) - lufs(MUS * duck[:, None]), 1), 'final LUFS', round(lufs(mix), 2), 'peak', round(float(np.abs(mix).max()), 3))
sf.write(OUT, mix.astype(np.float32), SR, subtype='PCM_24')
