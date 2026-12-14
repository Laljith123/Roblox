# Version 2 visual effects pass: 3D-anchored particles + screen effects over the rendered frames.
# usage: python3 vfx.py WORKER NWORKERS  (writes /home/user/render/frames_vfx/fNNNN.jpg)
import sys, os, math, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/user/scripts')
from proj import A, project, IDX

import timemap
W, H, FPS = 1080, 1920, 24
NF = timemap.NF; TS = timemap.TS; FOF = timemap.frame_of
OUT = '/home/user/render/frames_vfx7'; os.makedirs(OUT, exist_ok=True)
EV = json.load(open('/home/user/audio7/events.json'))
rng = np.random.default_rng(11)
P = A['P']
def objpos(f, name): return P[min(max(f, 0), NF - 1)][IDX[name]]
def sstep(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)

# ------------------------------------------------------------------ particle systems (world space)
SYS = []   # dicts of arrays
def system(kind, t0, p0, v, life, size, col, drag=0.6, g=-9.8, fade=(0.05, 0.6), vis=None, glow=1.0, spin=None):
    n = len(t0)
    SYS.append(dict(kind=kind, t0=np.asarray(t0, float), p0=np.asarray(p0, float).reshape(n, 3), v=np.asarray(v, float).reshape(n, 3),
                    life=np.asarray(life, float), size=np.asarray(size, float), col=np.asarray(col, float).reshape(n, 3),
                    drag=drag, g=g, fade=fade, vis=vis, glow=glow,
                    spin=spin if spin is not None else rng.uniform(0, 6.28, (n, 2))))

def cone(n, up_lo, up_hi, side):
    return np.stack([rng.normal(0, side, n), rng.normal(0, side, n), rng.uniform(up_lo, up_hi, n)], 1)
def hot(n, a=(1.0, 0.55, 0.15), b=(1.0, 0.9, 0.5)):
    u = rng.uniform(0, 1, (n, 1)); return np.array(a) * (1 - u) + np.array(b) * u


def LAVA(t):
    return min(-1.5 + 27.0 * float(np.clip((t - 3.2) / 31.2, 0, 1)) ** 1.2, 25.5)
TEAL = np.array([0.35, 1.0, 0.95]); RED = np.array([1.0, 0.18, 0.1])
CONF = np.array([[1, .25, .3], [1, .8, .1], [.2, .85, .4], [.25, .6, 1], [1, .45, .85], [1, 1, 1]])
import random
def splash(t, p, big=1.0):
    n = int(60 * big); system('glow', t + rng.uniform(0, 0.08, n), np.tile(p, (n, 1)) + rng.normal(0, 0.3, (n, 3)) * [1, 1, 0],
                   cone(n, 4, 11, 2.0), rng.uniform(0.6, 1.4, n), rng.uniform(0.05, 0.12, n), hot(n), drag=0.4, g=-14, vis=('lava', p))
    n = int(12 * big); system('glow', t + rng.uniform(0, 0.05, n), np.tile(p, (n, 1)), cone(n, 2, 6, 1.0), rng.uniform(0.5, 0.9, n),
                   rng.uniform(0.35, 0.6, n), hot(n, (1.0, 0.45, 0.1), (1.0, 0.7, 0.25)), drag=1.0, g=-10, vis=('lava', p), glow=0.6)
# 1. hook lava cubes: splash where each leaves and lands (same seeds as the scene)
for k in range(26):
    r = random.Random(300 + k)
    t0 = r.uniform(-0.4, 2.6); dur = r.uniform(1.2, 2.0)
    ang = r.uniform(0, 2 * math.pi); rad = r.uniform(9, 19)
    x0, y0 = rad * math.cos(ang), rad * math.sin(ang)
    vx, vy = r.uniform(-3, 3), r.uniform(-3, 3)
    if t0 > -0.1: splash(t0, np.array([x0, y0, -1.5]), 0.8)
    splash(t0 + dur, np.array([x0 + vx * dur, y0 + vy * dur, -1.5]), 0.8)
for k in range(16):
    r = random.Random(700 + k)
    t0 = r.uniform(4, 32); dur = r.uniform(1.0, 1.6)
    ang = r.uniform(0, 2 * math.pi); rad = r.uniform(9, 19); x0, y0 = rad * math.cos(ang), rad * math.sin(ang)
    splash(t0, np.array([x0, y0, LAVA(t0)]), 0.6); splash(t0 + dur, np.array([x0, y0, LAVA(t0 + dur)]), 0.6)
# 2. hook eruption: a column of embers rushing up past the camera in the first seconds
n = 420; ts = rng.uniform(-0.6, 2.4, n)
system('glow', ts, np.stack([rng.uniform(-9, 9, n), rng.uniform(-14, 4, n), rng.uniform(4, 18, n)], 1),
       np.stack([rng.normal(0, 1.0, n), rng.normal(0, 1.0, n), rng.uniform(5, 12, n)], 1), rng.uniform(1.5, 2.8, n),
       rng.uniform(0.03, 0.08, n), hot(n), drag=0.3, g=1.0, fade=(0.1, 0.7))
# 3. jump pad: teal ring + column at launch, dust ring at landing
PADP = np.array(EV['pad_pos']); tl = EV['pad'][1]
ang = np.linspace(0, 2 * math.pi, 70, endpoint=False)
system('glow', np.full(70, tl), np.tile(PADP + [0, 0, 0.2], (70, 1)), np.stack([np.cos(ang) * 6, np.sin(ang) * 6, np.zeros(70)], 1),
       np.full(70, 0.55), np.full(70, 0.06), np.tile(TEAL, (70, 1)), drag=3.5, g=0, fade=(0.0, 0.5))
n = 90; system('glow', tl + rng.uniform(0, 0.5, n), np.tile(PADP, (n, 1)) + rng.normal(0, 0.25, (n, 3)),
               cone(n, 4, 10, 0.5), rng.uniform(0.5, 1.1, n), rng.uniform(0.03, 0.07, n), np.tile(TEAL, (n, 1)), drag=1.0, g=-3)
n = 40; system('confetti', tl + rng.uniform(0, 0.1, n), np.tile(PADP + [0, 0, 0.5], (n, 1)), cone(n, 3, 7, 2.0),
               rng.uniform(1.2, 2.0, n), rng.uniform(0.06, 0.1, n), CONF[rng.integers(0, 6, n)], drag=1.6, g=-5.0)
def dust_ring(ts, who, amp=1.0):
    f = FOF(ts); q = P[f][IDX[who]].copy(); q[2] += 0.1
    a_ = rng.uniform(0, 2 * math.pi, 24)
    system('dust', np.full(24, ts), np.tile(q, (24, 1)), np.stack([np.cos(a_), np.sin(a_), np.full(24, 0.3)], 1) * 2.4 * amp,
           rng.uniform(0.5, 0.9, 24), rng.uniform(0.2, 0.4, 24), np.tile([0.6, 0.58, 0.56], (24, 1)), drag=2.5, g=0, fade=(0.05, 0.6))
dust_ring(EV['pad'][2], 'Zoe', 1.2)
for nm, kind, t0, t1 in EV['jumps']:
    dust_ring(t1, 'Max' if nm == 'max' else 'Zoe')
# 4. spinner laser: sparks flying off both tips
SP = np.array(EV['spin']); n = 900; ts = rng.uniform(17.5, 27.5, n)
th = ts * 2 * math.pi * 1.2; side = rng.choice([-1, 1], n)
tip = SP + np.stack([np.cos(th) * 1.5 * side, np.sin(th) * 1.5 * side, np.zeros(n)], 1)
tang = np.stack([-np.sin(th) * side, np.cos(th) * side, np.zeros(n)], 1) * 11.3
system('glow', ts, tip, tang * rng.uniform(0.3, 0.8, (n, 1)) + rng.normal(0, 0.8, (n, 3)) + [0, 0, 1.0], rng.uniform(0.2, 0.45, n),
       rng.uniform(0.02, 0.045, n), hot(n, (1, .25, .15), (1, .8, .6)), drag=0.6, g=-9.8, fade=(0.0, 0.5))
# 5. portal teleport flash + sparkles
PORT = np.array([0.0, 0.5, 25.9])
for tt, who in [(EV['jumpin'] + 0.25, 'zoe'), (EV['gone'], 'max')]:
    ang = np.linspace(0, 2 * math.pi, 60, endpoint=False)
    system('glow', np.full(60, tt), np.tile(PORT, (60, 1)), np.stack([np.cos(ang) * 5, np.zeros(60), np.sin(ang) * 5], 1),
           np.full(60, 0.5), np.full(60, 0.07), np.tile(TEAL, (60, 1)), drag=3.5, g=0, fade=(0.0, 0.5))
n = 160; system('glow', EV['jumpin'] + rng.uniform(-0.2, 0.9, n), np.tile(PORT, (n, 1)) + rng.uniform(-1, 1, (n, 3)) * [1.3, 0.3, 1.9],
                rng.normal(0, 1.5, (n, 3)), rng.uniform(0.4, 0.9, n), rng.uniform(0.03, 0.07, n),
                np.tile(TEAL, (n, 1)) * rng.uniform(0.9, 1.3, (n, 1)), drag=1.2, g=0)
# 6. lava floods the top: a wall of embers
n = 300; system('glow', 32.9 + rng.uniform(0, 0.7, n), np.stack([rng.uniform(-6, 6, n), rng.uniform(-6, 6, n), np.full(n, 24.6)], 1),
                cone(n, 3, 10, 2.5), rng.uniform(0.6, 1.4, n), rng.uniform(0.04, 0.1, n), hot(n), drag=0.5, g=-9.8)
# 7. kids pop back onto the rim
for q in [(0.8, 22.75, 30.6), (-0.9, 22.75, 30.6)]:
    n = 50; system('confetti', EV['back'] + rng.uniform(0, 0.1, n), np.tile(q, (n, 1)), cone(n, 2, 5, 1.6),
                   rng.uniform(1.2, 2.0, n), rng.uniform(0.06, 0.1, n), CONF[rng.integers(0, 6, n)], drag=1.6, g=-4.0)
    n = 40; system('glow', np.full(n, EV['back']), np.tile(q, (n, 1)), rng.normal(0, 1, (n, 3)) * 3.0, rng.uniform(0.3, 0.6, n),
                   rng.uniform(0.04, 0.07, n), np.tile([1, 0.95, 0.6], (n, 1)), drag=3.0, g=-2)
# 8. ambient embers rising off the lava the whole time
n = 1100; t0 = rng.uniform(-8, 46, n); zl = np.array([LAVA(max(x, 0)) for x in t0])
xy = rng.uniform(-20.5, 20.5, (n, 2))
system('glow', t0, np.c_[xy, zl + rng.uniform(0, 1.5, n)],
       np.stack([rng.normal(0, 0.3, n), rng.normal(0, 0.3, n), rng.uniform(1.0, 2.6, n)], 1), rng.uniform(4, 8, n),
       rng.uniform(0.025, 0.06, n), hot(n, (1, .45, .1), (1, .75, .35)), drag=0.05, g=0.15, fade=(0.15, 0.7), glow=0.9)

def particle_state(S, t):
    a = t - S['t0']; m = (a >= 0) & (a < S['life'])
    if not m.any(): return None
    a = a[m]; k = max(S['drag'], 1e-3); e = (1 - np.exp(-k * a)) / k
    gv = np.array([0, 0, S['g']])
    p = S['p0'][m] + S['v'][m] * e[:, None] + gv * ((a - e) / k)[:, None]
    u = a / S['life'][m]; fi, fo = S['fade']
    al = sstep(u, 0, max(fi, 1e-3)) * (1 - sstep(u, fo, 1.0)) if fi > 0 else 1 - sstep(u, fo, 1.0)
    return m, p, al, u

# ------------------------------------------------------------------ helpers
BINS = [(0, 1.6, 1.0, 1), (1.6, 3.2, 2.0, 1), (3.2, 7, 4.5, 2), (7, 16, 10, 4), (16, 999, 22, 8)]
def splat(buf_list, x, y, r, val):
    """val: (n,c). accumulate gaussian blobs of radius r into per-bin buffers"""
    for bi, (lo, hi, sig, ds) in enumerate(BINS):
        mm = (r >= lo) & (r < hi)
        if not mm.any(): continue
        b = buf_list[bi]; h, w = b.shape[:2]
        xi = (x[mm] / ds).astype(int); yi = (y[mm] / ds).astype(int)
        ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
        np.add.at(b, (yi[ok], xi[ok]), val[mm][ok] * (2 * math.pi * (sig / ds) ** 2))
def resolve(buf_list, ch):
    out = np.zeros((H, W, ch), np.float32)
    for bi, (lo, hi, sig, ds) in enumerate(BINS):
        b = buf_list[bi]
        if not b.any(): continue
        s = sig / ds; k = int(s * 3) * 2 + 1
        bb = cv2.GaussianBlur(b, (k, k), s)
        if ds > 1: bb = cv2.resize(bb, (W, H), interpolation=cv2.INTER_LINEAR)
        out += bb.reshape(H, W, ch)
    return out
def new_bufs(ch): return [np.zeros((H // ds, W // ds, ch), np.float32) for (_, _, _, ds) in BINS]

def lava_mask(img):
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    return ((r > 0.6) & (g > 0.25) & (g < 0.85) & (b < 0.4) & (r > g + 0.15)).astype(np.float32)

# camera motion per frame
Mw = A['M']; fwd = -Mw[:, :3, 2]
ang = np.r_[0, np.arccos(np.clip(np.sum(fwd[1:] * fwd[:-1], 1), -1, 1))] * FPS
lin = np.r_[0, np.linalg.norm(np.diff(Mw[:, :3, 3], axis=0), axis=1)] * FPS
spd = np.convolve(np.clip(ang / 3.0 + lin / 14, 0, 2), np.ones(3) / 3, 'same')

# shake impulses (time, pixels)
IMP = [(3.0, 6), (13.38, 5), (14.48, 3), (30.95, 3), (32.95, 6), (33.0, 8), (33.45, 7), (35.0, 6), (35.3, 3), (39.7, 5)] + \
      [(t1, 2) for nm, k, t0, t1 in EV['jumps']]
def noise1(t, seed):
    return sum(math.sin(t * f + seed * p) / (j + 1) for j, (f, p) in enumerate([(37, 1.3), (61, 2.1), (89, 0.7)]))
def shake(t):
    dx = dy = rot = 0.0
    for ti, amp in IMP:
        a = t - ti
        if 0 <= a < 0.6:
            e = amp * math.exp(-a * 7)
            dx += e * noise1(t, ti + 1); dy += e * noise1(t, ti + 7); rot += e * 0.05 * noise1(t, ti + 3)
    e = 0.5 + 1.6 * sstep(t, 20, 33) * (1 - sstep(t, 33.2, 33.5))   # lava rumble grows toward zero
    if 3.0 < t < 33.5:
        dx += e * noise1(t * 1.7, 5); dy += e * noise1(t * 1.7, 9)
    return dx, dy, rot
ZPUNCH = [(3.0, 0.045), (13.38, 0.03), (32.95, 0.04), (33.45, 0.035), (39.7, 0.045)]
def zoom(t):
    z = 1.035
    for ti, amp in ZPUNCH:
        a = t - ti
        if 0 <= a < 0.5: z += amp * math.exp(-a * 9)
    return z

# UI popups
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
POPS = [(3.0, 'GO!', (90, 240, 120)), (13.42, 'SUPER JUMP!', (90, 240, 230)), (22.4, 'DODGE!', (255, 205, 60)),
        (23.85, 'CLOSE CALL!', (255, 130, 60)), (32.95, 'ESCAPED!', (90, 240, 120)), (39.85, 'LEVEL 2?!', (255, 70, 60))]
def popup_layer(t):
    lay = None
    for ti, txt, col in POPS:
        a = t - ti
        if not (0 <= a < 1.7): continue
        if a < 0.32:
            u = a / 0.32; c1, c3 = 1.7, 2.7
            s = 0.3 + 0.7 * (1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2); op = min(1, u * 3)
        elif a < 1.4: s = 1 + 0.02 * math.sin((a - 0.32) * 9); op = 1
        else: u = (a - 1.4) / 0.3; s = 1 + 0.25 * u; op = 1 - u
        fs = int(118 * s)
        if fs < 8: continue
        font = ImageFont.truetype(FONT, fs)
        tmp = Image.new('RGBA', (W, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
        bb = d.textbbox((0, 0), txt, font=font, stroke_width=int(fs * 0.11))
        tw, th = bb[2] - bb[0], bb[3] - bb[1]; x0 = (W - tw) // 2 - bb[0]; y0 = (400 - th) // 2 - bb[1]
        d.text((x0 + 8, y0 + 10), txt, font=font, fill=(0, 0, 0, 150), stroke_width=int(fs * 0.11), stroke_fill=(0, 0, 0, 150))
        d.text((x0, y0), txt, font=font, fill=col + (255,), stroke_width=int(fs * 0.11), stroke_fill=(18, 18, 32, 255))
        hl = Image.new('RGBA', tmp.size, (0, 0, 0, 0))
        ImageDraw.Draw(hl).text((x0, y0 - int(fs * 0.05)), txt, font=font, fill=tuple(min(255, c + 80) for c in col) + (110,))
        m = Image.new('L', tmp.size, 0); ImageDraw.Draw(m).text((x0, y0), txt, font=font, fill=255)
        hl.putalpha(Image.fromarray((np.asarray(hl)[..., 3].astype(np.float32) * np.asarray(m) / 255).astype(np.uint8)))
        tmp.alpha_composite(hl)
        tmp = tmp.rotate(4 * math.sin(a * 3) - 3, resample=Image.BICUBIC, center=(W / 2, 200))
        if op < 1:
            al = np.asarray(tmp)[..., 3].astype(np.float32) * op; tmp.putalpha(Image.fromarray(al.astype(np.uint8)))
        if lay is None: lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        lay.alpha_composite(tmp, (0, int(H * 0.25) - 200))
    return lay


# countdown timer at the top of the screen
def timer_layer(t):
    if t < 1.55 or t > 34.0: return None
    n = int(np.clip(math.ceil(33.0 - t - 1e-6), 0, 30)) if t >= 3.0 else 30
    since = (t - 3.0) % 1.0 if 3.0 <= t < 33.0 else 9.0
    a_in = t - 1.55
    s = 0.3 + 0.7 * min(1, a_in / 0.25) + 0.12 * math.exp(-max(a_in - 0.25, 0) * 6) * (a_in > 0.25)
    red = n <= 10
    if 3.0 <= t < 33.0: s *= 1 + (0.16 if red else 0.06) * math.exp(-since * 7)
    op = 1.0
    if t >= 33.0: op = (0.55 + 0.45 * (int((t - 33.0) * 8) % 2 == 0)) * (1 - sstep(t, 33.6, 34.0))
    col = (255, 70, 55) if red else (255, 255, 255)
    fs = int(104 * s)
    if fs < 10: return None
    font = ImageFont.truetype(FONT, fs)
    txt = f'0:{n:02d}'
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    bb = d.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = tw + int(130 * s), th + int(56 * s); cx, cy = W // 2, 175
    x0, y0 = cx - pw // 2, cy - ph // 2
    d.rounded_rectangle((x0 + 6, y0 + 8, x0 + pw + 6, y0 + ph + 8), radius=int(ph * 0.35), fill=(0, 0, 0, int(110 * op)))
    d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=int(ph * 0.35), fill=(18, 18, 32, int(215 * op)),
                        outline=col + (int(255 * op),), width=max(3, int(6 * s)))
    # small clock
    r = int(th * 0.32); ccx, ccy = x0 + int(52 * s), cy
    d.ellipse((ccx - r, ccy - r, ccx + r, ccy + r), outline=col + (int(255 * op),), width=max(3, int(5 * s)))
    hand = -math.pi / 2 + (t * 2 * math.pi if 3.0 <= t < 33.0 else 0)
    d.line((ccx, ccy, ccx + int(r * 0.75 * math.cos(hand)), ccy + int(r * 0.75 * math.sin(hand))), fill=col + (int(255 * op),), width=max(3, int(5 * s)))
    d.text((x0 + int(95 * s) - bb[0], cy - th // 2 - bb[1]), txt, font=font, fill=col + (int(255 * op),))
    return lay

# speed line pattern
SL = np.zeros((H, W), np.float32)
yy, xx = np.mgrid[0:H, 0:W]; cx, cy = W / 2, H * 0.45
ANG = np.arctan2(yy - cy, xx - cx); RAD = np.hypot(xx - cx, yy - cy) / np.hypot(W / 2, H / 2)
LINE_ANG = rng.uniform(-math.pi, math.pi, 90)
def speed_lines(seed):
    r2 = np.random.default_rng(seed); m = np.zeros((H, W), np.float32)
    for a0 in r2.choice(LINE_ANG, 40, replace=False):
        d = np.abs(np.angle(np.exp(1j * (ANG - a0 - r2.normal(0, 0.01)))))
        m = np.maximum(m, np.clip(1 - d / 0.0045, 0, 1))
    return m * sstep(RAD, 0.42, 0.85)
RUNS = [(3.2, 8.6), (24.6, 28.4)]

def frame(fi):
    t = float(TS[fi]); tout = fi / FPS
    src = Image.open(f'/home/user/render/frames7/f{fi + 1:04d}.png').convert('RGB').resize((W, H), Image.LANCZOS)
    img = np.asarray(src).astype(np.float32) / 255
    lm = lava_mask(img)
    # heat haze over lava
    if lm.mean() > 0.01:
        lms = cv2.GaussianBlur(lm, (0, 0), 18)
        dx = (np.sin(yy * 0.045 + t * 7.0 + np.sin(xx * 0.01) * 2) * 2.6 * lms).astype(np.float32)
        dy = (np.sin(xx * 0.03 - t * 5.0) * 1.6 * lms).astype(np.float32)
        img = cv2.remap(img, (xx + dx).astype(np.float32), (yy + dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # particles
    gb = new_bufs(3); db = new_bufs(4); conf = []
    nsub = 3
    for S in SYS:
        for si in range(nsub):
            ts = t + si / nsub * 0.5 / FPS
            st = particle_state(S, ts)
            if st is None: continue
            m, p, al, u = st
            pr, fpx = project(fi, p); x, y, z = pr.T
            ok = (z > 0.15) & (x > -50) & (x < W + 50) & (y > -50) & (y < H + 50)
            if not ok.any(): continue
            if S['vis'] is not None:
                q, _ = project(fi, S['vis'][1]); qx, qy, qz = q[0]
                if qz <= 0 or not (0 <= qx < W and 0 <= qy < H): vfac = 0.0
                else:
                    x0, x1 = int(max(qx - 40, 0)), int(min(qx + 40, W)); y0, y1 = int(max(qy - 40, 0)), int(min(qy + 40, H))
                    vfac = float(sstep(lm[y0:y1, x0:x1].mean(), 0.05, 0.3)) if x1 > x0 and y1 > y0 else 0.0
                if vfac <= 0: continue
                al = al * vfac
            r = S['size'][m] * fpx / np.maximum(z, 0.1)
            x, y, r, al2, col = x[ok], y[ok], r[ok], al[ok], S['col'][m][ok]
            if S['kind'] == 'glow':
                inten = (al2 * S['glow'] / nsub)[:, None] * col * np.clip(r / 3, 0.5, 1.0)[:, None]
                splat(gb, x, y, np.clip(r, 0.8, 34), inten)
            elif S['kind'] == 'dust':
                a_ = (al2 * 0.35 / nsub)[:, None]
                splat(db, x, y, np.clip(r, 2, 200), np.c_[col * a_, a_])
            elif si == 0:   # rocks + confetti drawn as shapes once
                spin = S['spin'][m][ok]; tt = ts - S['t0'][m][ok]
                for j in range(len(x)):
                    conf.append((x[j], y[j], max(r[j], 1.5), col[j], al2[j], spin[j], tt[j], S['kind']))
    dust = resolve(db, 4)
    a_ = np.clip(dust[..., 3:4], 0, 0.85)
    img = img * (1 - a_) + np.where(a_ > 1e-4, dust[..., :3] / np.maximum(dust[..., 3:4], 1e-4), 0) * a_
    if conf:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for (x, y, r, col, al, sp, tt, kind) in conf:
            if kind == 'confetti':
                th = sp[0] + tt * 9; fl = abs(math.cos(sp[1] + tt * 12))
                w_, h_ = r * 1.2, r * 0.7 * (0.25 + 0.75 * fl)
            else:
                th = sp[0] + tt * 5; w_, h_ = r, r * 0.8
            c, s_ = math.cos(th), math.sin(th)
            pts = [(x + c * dx_ - s_ * dy_, y + s_ * dx_ + c * dy_) for dx_, dy_ in [(-w_, -h_), (w_, -h_), (w_, h_), (-w_, h_)]]
            shade = 0.75 + 0.25 * (math.cos(sp[1] + tt * 12) if kind == 'confetti' else 1)
            d.polygon(pts, fill=tuple(int(255 * min(1, v * shade)) for v in col) + (int(255 * al),))
        la = np.asarray(lay).astype(np.float32) / 255
        img = img * (1 - la[..., 3:4]) + la[..., :3] * la[..., 3:4]
    glow = resolve(gb, 3)
    img = img + glow
    # anamorphic streaks from bright lights
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    br = np.clip(small - 0.78, 0, None)
    st = cv2.blur(br, (61, 1)); st = cv2.blur(st, (61, 1))
    img = img + cv2.resize(st, (W, H)) * np.array([0.55, 0.75, 1.0], np.float32) * 1.4
    # mood colour: danger pulse while the bridge falls, teal wash at the reveal, flashes
    vig = np.clip(RAD - 0.35, 0, 1)[..., None]
    beat = 0.5 + 0.5 * math.sin(2 * math.pi * (132 / 60) * tout)
    dz = float(sstep(t, 22.5, 23.2) * (1 - sstep(t, 32.9, 33.3)))
    img = img + vig * np.array([0.55, 0.02, 0.0]) * 0.38 * dz * beat
    tz = float(sstep(t, 32.5, 32.7) * (1 - sstep(t, 32.95, 33.8)))
    img = img + np.array([0.1, 0.55, 0.5]) * 0.25 * tz
    rz = float(sstep(t, 39.7, 40.3))
    img = img + vig * np.array([0.6, 0.03, 0.0]) * 0.3 * rz * (0.6 + 0.4 * beat)
    for ti, cc, amt in [(3.0, (0.8, 1, 0.7), 0.2), (13.38, (0.6, 1, 1), 0.15), (32.95, (0.6, 1, 1), 0.3), (33.45, (1, 0.9, 0.7), 0.25), (35.3, (1, 1, 0.8), 0.12), (39.7, (1, 0.3, 0.2), 0.25)]:
        a = t - ti
        if 0 <= a < 0.4: img = img + np.array(cc) * amt * math.exp(-a * 11)
    # speed lines on the two runs
    for r0, r1 in RUNS:
        if r0 <= t <= r1:
            k = float(sstep(t, r0, r0 + 0.3) * (1 - sstep(t, r1 - 0.3, r1)))
            img = img + speed_lines(fi)[..., None] * 0.22 * k
    # whip moves: zoom blur + colour fringing
    s = float(spd[fi])
    if s > 0.35:
        k = min((s - 0.35) / 0.8, 1.0); acc = img.copy()
        for j, zz in enumerate([1.012, 1.024, 1.036]):
            Mz = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + (zz - 1) * k)
            acc += cv2.warpAffine(img, Mz, (W, H), borderMode=cv2.BORDER_REFLECT)
        img = acc / 4
    ca = 1.5 + 9 * min(s, 1.2)
    for ti, amp in IMP:
        if 0 <= t - ti < 0.4: ca += amp * 0.5 * math.exp(-(t - ti) * 8)
    if ca > 0.5:
        Mr = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + ca / W); Mb = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 - ca / W)
        img[..., 0] = cv2.warpAffine(np.ascontiguousarray(img[..., 0]), Mr, (W, H), borderMode=cv2.BORDER_REFLECT)
        img[..., 2] = cv2.warpAffine(np.ascontiguousarray(img[..., 2]), Mb, (W, H), borderMode=cv2.BORDER_REFLECT)
    # sign glitch as it switches on
    if 33.3 <= t < 33.75 or 39.65 <= t < 39.9:
        r2 = np.random.default_rng(fi)
        for _ in range(9):
            y0 = r2.integers(0, H - 80); hh = r2.integers(8, 70); sh = r2.integers(-60, 60)
            img[y0:y0 + hh] = np.roll(img[y0:y0 + hh], sh, axis=1)
        img[..., 0] = np.roll(img[..., 0], int(r2.integers(4, 14)), axis=1)
        img = img * (0.92 + 0.08 * (np.arange(H) % 4 < 2)[:, None, None])
    # camera shake + zoom punch
    dx, dy, rot = shake(t)
    Ms = cv2.getRotationMatrix2D((W / 2, H / 2), rot, zoom(t)); Ms[0, 2] += dx; Ms[1, 2] += dy
    img = cv2.warpAffine(img, Ms, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    pl = popup_layer(t)
    tl_ = timer_layer(t)
    if tl_ is not None: out = Image.alpha_composite(out.convert('RGBA'), tl_).convert('RGB')
    if pl is not None: out = Image.alpha_composite(out.convert('RGBA'), pl).convert('RGB')
    out.save(f'{OUT}/f{fi + 1:04d}.jpg', quality=96)

if __name__ == '__main__':
    wk, nw = int(sys.argv[1]), int(sys.argv[2])
    only = [int(x) for x in sys.argv[3:]]
    todo = only if only else range(wk, NF, nw)
    for fi in todo:
        if not only and os.path.exists(f'{OUT}/f{fi + 1:04d}.jpg'): continue
        frame(fi)
        print('DONE', fi + 1, flush=True)
