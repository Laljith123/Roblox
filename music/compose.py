"""Original dark suspense track for the shorts (D minor, 108 BPM, 64 bars, about 142 s, loops cleanly).
Same mood as the reference (low held bass, sub drops, eerie high pad, slow build), with its own notes.
usage: python3 compose.py OUT.wav"""
import sys, math
import numpy as np, soundfile as sf

SR = 44100; BPM = 108; BEAT = 60 / BPM; BAR = 4 * BEAT; NBAR = 64
DUR = NBAR * BAR; N = int(DUR * SR)
rng = np.random.default_rng(108)
BUS = {k: np.zeros((N + SR * 4, 2)) for k in ('dry', 'verb')}

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def tt(n): return np.arange(n) / SR
def lp(x, fc, order=2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** (2 * order)) ** 0.5, len(x))
def hp(x, fc, order=2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (fc / np.maximum(f, 1e-3)) ** (2 * order)) ** 0.5, len(x))
def bp(x, lo, hi): return lp(hp(x, lo), hi)
def put(sig, t0, g=1.0, pan=0.0, verb=0.3):
    i = int(round(t0 * SR)) % N          # wrap so the tail of the last bar lands at the start (clean loop)
    gl = g * math.cos((pan + 1) * math.pi / 4) * 1.414; gr = g * math.sin((pan + 1) * math.pi / 4) * 1.414
    st = np.stack([sig * gl, sig * gr], 1)
    for k, w in (('dry', 1 - verb), ('verb', verb)):
        n = min(len(st), N + SR * 4 - i); BUS[k][i:i + n] += st[:n] * w
def env(n, a, r, hold=None):
    e = np.ones(n); ka = max(1, int(a * SR)); kr = max(1, int(r * SR))
    e[:ka] = np.linspace(0, 1, ka) ** 1.5; e[-kr:] *= np.linspace(1, 0, kr) ** 1.5
    return e
def saw(f, n, det=(-0.1, 0, 0.1), vib=0.0, vr=5.0):
    t = tt(n); out = np.zeros(n)
    for d in det:
        fm = f * (1 + d / 100) * (1 + vib * np.sin(2 * np.pi * vr * t + rng.random() * 6))
        ph = (np.cumsum(fm) / SR + rng.random()) % 1; out += 2 * ph - 1
    return out / len(det)

# ---------------------------------------------------------------- instruments
def drone(t0, bars, root, g):                      # sub + low fifth, slowly breathing
    n = int(bars * BAR * SR); t = tt(n)
    s = np.sin(2 * np.pi * hz(root) * t) + 0.5 * np.sin(2 * np.pi * hz(root + 7) * t) + 0.25 * lp(saw(hz(root + 12), n), 300)
    s *= 0.8 + 0.2 * np.sin(2 * np.pi * t / (2 * BAR))
    put(s * env(n, 1.5, 1.5), t0, g, 0, 0.1)
def bass(t0, m, dur, g):                           # dark plucked bass (the held low notes)
    n = int(dur * SR); t = tt(n)
    s = lp(saw(hz(m), n, (-0.05, 0.05)), 620) * np.exp(-t * 2.2) + 0.6 * np.sin(2 * np.pi * hz(m) * t) * np.exp(-t * 1.5)
    put(np.tanh(1.6 * s) * env(n, 0.005, 0.05), t0, g, 0, 0.08)
def pad(t0, dur, notes, g, pan=0.0):              # eerie high strings
    n = int(dur * SR)
    s = sum(saw(hz(m), n, (-0.15, 0, 0.12), vib=0.003, vr=4.6) for m in notes)
    s = bp(s, 300, 2200)
    put(s * env(n, dur * 0.35, dur * 0.35) * 0.35, t0, g, pan, 0.6)
def choir(t0, dur, notes, g):                      # "ah" formants
    n = int(dur * SR); s = sum(saw(hz(m), n, (-0.2, 0.2), vib=0.004, vr=5.2) for m in notes)
    s = 0.7 * bp(s, 600, 900) + 0.4 * bp(s, 1050, 1300) + 0.2 * bp(s, 2400, 2700)
    put(s * env(n, dur * 0.4, dur * 0.4) * 0.6, t0, g, 0, 0.7)
def bell(t0, m, g, pan=0.0):                       # music-box / glass bell
    n = int(3.5 * SR); t = tt(n); f = hz(m)
    s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 1.3), (2.76, 0.45, 2.5), (5.4, 0.25, 4.5), (8.93, 0.12, 7)))
    put(s * env(n, 0.002, 0.2), t0, g, pan, 0.55)
def stab(t0, m, g, pan=0.0):                       # short string ostinato note
    n = int(BEAT / 2 * SR * 0.8); t = tt(n)
    s = lp(saw(hz(m), n, (-0.08, 0.08)), 2600) * np.exp(-t * 9)
    put(s * env(n, 0.004, 0.03), t0, g, pan, 0.35)
def heart(t0, g):                                  # lub-dub
    for dt, gg in ((0, 1.0), (0.17, 0.7)):
        n = int(0.3 * SR); t = tt(n)
        s = np.sin(2 * np.pi * np.cumsum(42 + 40 * np.exp(-t * 25)) / SR) * np.exp(-t * 14)
        put(s, t0 + dt, g * gg, 0, 0.05)
def kick(t0, g):
    n = int(0.5 * SR); t = tt(n)
    s = np.sin(2 * np.pi * np.cumsum(45 + 120 * np.exp(-t * 28)) / SR) * np.exp(-t * 6)
    put(np.tanh(1.5 * s), t0, g, 0, 0.1)
def tick(t0, g, pan=0.0):                          # clock tick
    n = int(0.03 * SR); s = bp(rng.standard_normal(n), 2500, 7000) * np.exp(-tt(n) * 160)
    put(s, t0, g, pan, 0.2)
def braam(t0, root, g):                            # big low brass hit that sinks
    n = int(3.2 * SR); t = tt(n)
    drop = np.where(t > 1.6, -2.0 * ((t - 1.6) / 1.6) ** 2, 0)   # sinks two semitones at the end
    s = np.zeros(n)
    for m in (root, root + 12, root + 7):
        f = hz(m) * 2 ** (drop / 12); ph = np.cumsum(f) / SR
        s += (2 * (ph % 1) - 1) + 0.5 * (2 * ((ph * 1.003) % 1) - 1)
    cut = 120 + 1400 * np.exp(-t * 2.2)              # filter opens fast, closes slowly
    y = np.zeros(n); a = 0.0
    for i in range(0, n, 256):                       # block-wise one-pole sweep
        c = 1 - math.exp(-2 * math.pi * cut[i] / SR); seg = s[i:i + 256]
        out = np.empty_like(seg)
        for j, v in enumerate(seg):
            a += c * (v - a); out[j] = a
        y[i:i + 256] = out
    y = np.tanh(2.2 * y) * env(n, 0.01, 1.2)
    put(y, t0, g, 0, 0.45)
def subdrop(t0, g):                                # pitch-falling sub boom
    n = int(2.6 * SR); t = tt(n)
    s = np.sin(2 * np.pi * np.cumsum(95 * np.exp(-t * 1.1) + 28) / SR) * np.exp(-t * 1.4)
    s += 0.3 * bp(rng.standard_normal(n), 60, 900) * np.exp(-t * 4)
    put(np.tanh(1.3 * s), t0, g, 0, 0.25)
def riser(t0, dur, g):
    n = int(dur * SR); u = np.arange(n) / n
    s = bp(rng.standard_normal(n), 500, 9000) * u ** 2.5 + 0.4 * np.sin(2 * np.pi * np.cumsum(220 + 1200 * u ** 2) / SR) * u ** 2
    put(s * env(n, 0.01, 0.05), t0, g, 0, 0.4)

# ---------------------------------------------------------------- the piece
# chords per 2 bars: Dm, Bb, Gm, A (each with its bass note and pad voicing)
PROG = [(38, [62, 65, 69]), (34, [62, 65, 70]), (31, [62, 67, 70]), (33, [61, 64, 69])]
MOTIF = [(0, 81), (1.5, 77), (2.5, 76), (4, 74), (6, 73)]          # bell line over 2 bars (beats, midi)
MOTIF2 = [(0, 77), (1, 76), (2, 74), (3.5, 72), (4, 74), (6, 69)]
#            bars : section
SECT = [(0, 'intro'), (8, 'build'), (24, 'tense'), (32, 'full'), (48, 'calm'), (56, 'rise')]
def sect(b):
    s = 'intro'
    for b0, nm in SECT:
        if b >= b0: s = nm
    return s

for b in range(0, NBAR, 2):
    t = b * BAR; root, ch = PROG[(b // 2) % 4]; S = sect(b)
    drone(t, 2, 26, 0.55 if S != 'full' else 0.45)
    pad(t, 2 * BAR + 0.6, [m + 12 for m in ch], {'intro': 0.5, 'build': 0.6, 'tense': 0.7, 'full': 0.8, 'calm': 0.5, 'rise': 0.75}[S], 0.15 if b % 4 else -0.15)
    if S in ('full', 'rise') or (S == 'tense' and b >= 28):
        choir(t, 2 * BAR + 0.5, [ch[0] - 12, ch[2] - 12], 0.5 if S != 'rise' else 0.4)
    # bass: held notes in the intro and calm parts, driving 8ths elsewhere
    if S in ('intro', 'calm'):
        bass(t, root, BAR * 1.9, 0.55); bass(t + BAR * 1.5, root + 7 if b % 4 else root - 2, BAR * 0.5, 0.3)
    else:
        for i in range(16):
            m = root + (12 if i % 8 == 7 else 0) + (7 if i % 16 == 14 else 0)
            bass(t + i * BEAT / 2, m, BEAT / 2 * 0.95, 0.5 if i % 2 == 0 else 0.38)
    # bell motif
    mot = MOTIF if (b // 2) % 2 == 0 else MOTIF2
    if S in ('intro', 'calm', 'build', 'full'):
        for bt, m in mot:
            bell(t + bt * BEAT, m + (12 if S == 'full' else 0), 0.22 if S != 'full' else 0.16, 0.25 if bt % 2 else -0.25)
    # string ostinato
    if S in ('tense', 'full', 'rise'):
        pat = [ch[0], ch[1], ch[2], ch[1]]
        for i in range(16):
            stab(t + i * BEAT / 2, pat[i % 4] - 12 + (12 if S == 'full' and i % 8 >= 4 else 0), 0.28, 0.3 if i % 2 else -0.3)
    # rhythm
    for k in range(8):
        tb = t + k * BEAT
        if S in ('intro', 'calm') and k % 2 == 0: heart(tb, 0.7)
        if S in ('build', 'tense'):
            tick(tb + BEAT / 2, 0.25, 0.4 if k % 2 else -0.4)
            if k % 2 == 0: heart(tb, 0.75)
        if S in ('full', 'rise'):
            if k % 2 == 0: kick(tb, 0.85)
            tick(tb + BEAT / 2, 0.3, 0.4 if k % 2 else -0.4); tick(tb + BEAT / 4 * 3, 0.15)

# hits and builds
for b in (0, 8, 24, 32, 40, 48, 56):
    subdrop(b * BAR, 0.9)
for b in (8, 16, 32, 36, 40, 44, 58, 62):
    braam(b * BAR, 26 if b % 8 == 0 else 31, 0.55)
riser(22 * BAR, 2 * BAR, 0.35); riser(30 * BAR, 2 * BAR, 0.45); riser(62 * BAR, 2 * BAR, 0.45)   # last riser leads back into bar 0

# ---------------------------------------------------------------- reverb + master
def reverb(x, dec=3.2):
    n = int(dec * SR); ir = rng.standard_normal((n, 2)) * np.exp(-tt(n) * 6.9 / dec)[:, None]
    ir = np.stack([bp(ir[:, 0], 200, 7000), bp(ir[:, 1], 200, 7000)], 1); ir /= np.sqrt((ir ** 2).sum(0))
    L = len(x) + n
    return np.stack([np.fft.irfft(np.fft.rfft(x[:, c], L) * np.fft.rfft(ir[:, c], L), L)[:len(x)] for c in range(2)], 1)
mix = BUS['dry'] + reverb(BUS['verb']) * 1.2
mix[:SR * 4] += mix[N:N + SR * 4]                 # fold the tail back to the start: seamless loop
mix = mix[:N]
mix = np.stack([hp(mix[:, c], 25) for c in range(2)], 1)
mix /= np.abs(mix).max() / 0.89
sf.write(sys.argv[1], mix.astype(np.float32), SR, subtype='PCM_24')
print('wrote', sys.argv[1], round(DUR, 2), 's')
