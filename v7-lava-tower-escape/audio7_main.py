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
