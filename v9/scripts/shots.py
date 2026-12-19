# Per-frame scene state for the snowman-counting giant short. apply(t) sets everything for time t (seconds).
import bpy, math, json, random
from mathutils import Vector, Matrix
import rig
from rig import O, set_env, set_cam, pose, giant, hand, puff, flakes, hide_all_chars, area
from world import *

TL = None
def load(path):
    global TL; TL = json.load(open(path))
    rig.load_meta(bpy.data.filepath)
    _pick()

def L(k): return TL['lines'][k]
def env_at(k, t):
    a, b = L(k)
    if t < a or t > b: return 0.0
    e = TL['env'][k]; i = int((t - a) * 100)
    return e[min(i, len(e) - 1)]
def mouth(k, t, gain=1.5):
    return min(1.0, env_at(k, t) * gain)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)
def eout(x):
    x = clamp(x); return 1 - (1 - x) ** 3
def ein(x):
    x = clamp(x); return x ** 3
def lerp(a, b, x):
    if isinstance(a, (tuple, list, Vector)):
        out = tuple(lerp(p, q, x) for p, q in zip(a, b))
        return Vector(out) if len(out) == 3 else out
    return a + (b - a) * x
def shake(t, amp, freq=11.0, seed=0):
    return tuple(amp * (math.sin(t * freq * (1.3 + 0.37 * i) + seed * 2.1 + i * 1.7) * 0.6 +
                        math.sin(t * freq * 2.7 * (1 + 0.21 * i) + i) * 0.4) for i in range(3))

# ------------------------------------------------------------------ the giant stands across the street (south), facing the north yards
GN = Vector((0.0, -44.0, 24.0)); GROT = (0, 0, 180)
def shoulder(head, tip, face=(0, 1, 0), side=None):
    f = Vector(face); f.z = 0; f.normalize()
    sv = Vector((f.y, -f.x, 0))
    if side is not None: sv = sv * side
    elif (Vector(tip) - Vector(head)).dot(sv) < 0: sv = -sv
    return Vector(head) + sv * 9.0 + f * 2.0 + Vector((0, 0, -16.0))
def finger(tip, head=GN, bend=None, face=(0, 1, 0), side=None):
    tip = Vector(tip); d = (tip - shoulder(head, tip, face, side)).normalized()
    if bend is not None: d = (d + Vector(bend)).normalized()
    hand(tip, d)
def aim(tip, side=1, a=9.0, b=13.0, c=6.0):
    """point the finger at tip so it comes in from the side of the frame (side -1 left, 1 right), above, and a little from behind"""
    tip = Vector(tip); cam = O('Cam').location
    v = (tip - cam); v.z = 0; v.normalize()
    right = v.cross(Vector((0, 0, 1))).normalized()
    src = tip + right * side * a + Vector((0, 0, b)) + v * c
    hand(tip, (tip - src).normalized())
def eye_world(sx):
    bpy.context.view_layer.update()
    return O(f'g_eye{sx}').matrix_world.translation.copy()
def head_world(local):
    bpy.context.view_layer.update()
    return O('head_pivot').matrix_world @ Vector(local)
def keyface(energy=6000, side=1, head=GN):
    area('keylight', (head[0] + side * 14, head[1] + 22, head[2] + 10), head, energy, 10, (0.75, 0.85, 1.0))
def rimlight(pos, target, energy, size=4.0, color=(0.6, 0.75, 1.0)):
    area('rimlight', pos, target, energy, size, color)
def fill(pos, target, energy, size=3.0, color=(0.6, 0.72, 1.0)):
    area('room_fill', pos, target, energy, size, color)

SM = []
def _pick():
    global SM, SM_TAP, SM_TAPS, SM_PAIR
    SM = [s for s in rig.META['snowmen'] if s[0] != 'sm_theo' and s[2] > 0]
    SM.sort(key=lambda s: s[1])
    SM_TAP = [s for s in SM if -55 < s[1] < -15][:3]
    SM_TAPS = [s for s in SM if -30 < s[1] < -6][-2:] + [['sm_theo', YS.x, YS.y]]
    pairs = [(a, b) for a, b in zip(SM, SM[1:]) if abs(a[1] - b[1]) < 2.6 and abs(a[1]) > 8]
    SM_PAIR = pairs[0] if pairs else (SM[0], SM[1])
def smhead(s, top=True):
    return Vector((s[1], s[2], 2.95 if top else 2.5))

def tap_path(lt, pts, times, lift=1.6):
    """fingertip hopping between touch points pts[i] at times[i]; returns (tip, index of the last touch, time since it)"""
    pts = [Vector(p) for p in pts]
    if lt <= times[0]:
        k = ease((lt - (times[0] - 0.45)) / 0.45)
        return pts[0] + Vector((0, 0, lift * (1 - k) * 1.5)), -1, 0
    for i in range(len(times) - 1):
        if lt < times[i + 1]:
            u = (lt - times[i]) / (times[i + 1] - times[i])
            p = pts[i].lerp(pts[i + 1], ease(u)) + Vector((0, 0, lift * math.sin(math.pi * u)))
            return p, i, lt - times[i]
    u = lt - times[-1]
    return pts[-1] + Vector((0, 0, lift * eout(u / 0.5))), len(times) - 1, u

def reset():
    hide_all_chars()
    giant(GN, GROT, show=False)
    hand(None)
    puff('puff', None, 0); puff('puff2', None, 0)
    O('bigflake').location = (0, 0, -50)
    O('mia_door').rotation_euler = (0, 0, 0)
    sm = O('sm_theo'); sm.location = (YS.x, YS.y, 0); sm.hide_render = False
    flakes(T, show=False)

T = 0.0
INFO = {}
def head_pos(name):
    bpy.context.view_layer.update()
    return O(name + '_neck').matrix_world @ Vector((0.0, 0.0, 0.36))

YM = Vector((MIA[0] + YARD['mia'][0], YARD['mia'][1], 0)); YT = Vector((MIA[0] + YARD['theo'][0], YARD['theo'][1], 0))
YS = Vector((MIA[0] + YARD['snowman'][0], YARD['snowman'][1], 0))

# ------------------------------------------------------------------ shots (lt local time, d duration)
def blinkf(t, at, dur=0.22):
    u = (t - at) / dur
    return 0.0 if u <= 0 or u >= 1 else math.sin(math.pi * u) ** 0.6
def no_sm(): O('sm_theo').hide_render = True
def facecam(name, yaw, dist, up=-0.25, side=0.0, push=0.0, lens=40, fstop=2.8):
    h = head_pos(name); f = Vector((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0))
    r = Vector((-f.y, f.x, 0))
    c = h + f * (dist - push) + r * side + Vector((0, 0, up))
    set_cam(c, h + Vector((0, 0, up * 0.6)), lens, fstop, focus=(h - c).length)
    return h, c

def s_blink1(lt, d):
    # hook: a snowman's face in the dark street... and it blinks
    set_env('night')
    s = [x for x in SM if -15 < x[1] < -6][0]
    kp = Vector((s[1] + 2.0, s[2] - 0.1, 0))
    tb = L('N1')[1] - 0.4
    pose('kid3', kp, -90, arms=(0, 0, -25, -25), snow=1.0, brows=0.6, eyes=(0.25 * math.sin(lt * 1.3), 0.05),
         blink=blinkf(T, tb, 0.24))
    h = head_pos('kid3')
    c = h + lerp(Vector((0.5, -4.2, 0.2)), Vector((0.3, -3.1, 0.15)), eout(lt / d))
    set_cam(c, h + Vector((0, 0, 0.12)), 45, 4.0, focus=(h - c).length)
    fill(h + Vector((0.8, -2.6, 1.2)), h, 260, 1.5)
    rimlight(h + Vector((-1.5, 3, 2)), h, 250)
    flakes(T, box=6, size=0.02, near=1.4)

def s_build(lt, d):
    # midnight: Theo sneaks out and pats a snowman together in the yard
    set_env('night')
    sm = O('sm_theo'); sm.location = (YT.x, YT.y, 0)
    look = 35 * math.sin(lt * 2.1) if lt > d * 0.55 else 0
    pose('theo', YT + Vector((0.7, -0.9, 0)), 128, arms=(60 + 15 * math.sin(lt * 9), 45 + 25 * math.sin(lt * 9 + 1.5), 0, 0),
         head=(look, -8), smile=0 if lt > d * 0.55 else 1, brows=0.5 if lt > d * 0.55 else 0.0)
    puff('puff', Vector((YT.x + 0.4, YT.y - 0.3, 1.6)), (lt * 1.8) % 1.0, 0.35)
    c = lerp(Vector((YT.x - 3.4, YT.y - 3.2, 1.0)), Vector((YT.x - 2.7, YT.y - 2.5, 1.1)), ease(lt / d))
    set_cam(c, YT + Vector((0.35, -0.45, 1.15)), 28, 5.6)
    fill(c + Vector((0, -1, 3)), YT + Vector((0.5, 0, 1.2)), 350)
    rimlight((YT.x - 2, YT.y + 4, 5), YT + Vector((0.5, 0, 1.2)), 300)
    flakes(T)

def s_morning(lt, d):
    set_env('day'); no_sm()
    pose('theo', YT, -90, arms=(0, 0, -25, -25), snow=1.0, brows=0.2)
    c = lerp((-5.0, 5.4, 1.0), (-11.0, 5.7, 1.1), ease(lt / d))
    set_cam(c, Vector(c) + Vector((-6.0, 2.3, 0.3)), 26, 8)

def s_hat(lt, d):
    set_env('day'); no_sm()
    pose('theo', YT, -90, arms=(0, 0, -25, -25), snow=1.0, brows=0.2)
    pose('mia', YT + Vector((1.8, -0.9, 0)), 200, arms=(10, 10, 0, 0), brows=0.2 + 0.3 * ease(lt / d), head=(-10, 5))
    h = head_pos('theo')
    k = eout(lt / d)
    c = h + lerp(Vector((1.0, -5.2, -0.6)), Vector((0.35, -2.6, 0.1)), k)
    set_cam(c, lerp(h + Vector((0.6, 0, -0.5)), h + Vector((0, 0, 0.15)), k), 32, 5.6)

def s_theoq(lt, d):
    set_env('day'); no_sm()
    m = mouth('M1', T)
    pose('theo', YT, -90, arms=(0, 0, -25, -25), snow=1.0, brows=0.2)
    pose('mia', YT + Vector((1.8, -0.9, 0)), 200, arms=(10, 10, 0, 0), brows=0.6, mouth=m, head=(-10, 5))
    facecam('mia', 200, 2.8, side=0.6, push=0.3 * ease(lt / d), lens=40)

def s_blink2(lt, d):
    set_env('day'); no_sm()
    tb = L('N8')[0] + 0.45
    pose('theo', YT, -90, arms=(0, 0, -25, -25), snow=1.0, brows=0.6, eyes=(0.8 * ease(lt / 0.3), 0), blink=blinkf(T, tb, 0.24))
    h = head_pos('theo')
    c = h + lerp(Vector((0.3, -2.8, 0.1)), Vector((0.2, -2.3, 0.08)), ease(lt / d))
    set_cam(c, h + Vector((0, 0, 0.1)), 45, 4.0, focus=(h - c).length)

def s_hug(lt, d):
    set_env('night'); no_sm()
    k = ease(lt / d)
    pose('theo', YT, -90, arms=(0, 0, -6, -6), snow=1.0 - 0.35 * k, brows=0.6, eyes=(0.7, 0))
    pose('miap', YT + Vector((1.0, -0.1, 0)), 175, arms=(80, 80, -30, -30), brows=0.3, head=(0, -5))
    mid = YT + Vector((0.3, 0, 1.3))
    c = lerp(mid + Vector((-2.6, -3.8, 0.2)), mid + Vector((-2.0, -3.0, 0.15)), k)
    set_cam(c, mid, 28, 5.6)
    fill(mid + Vector((1, -4, 3)), mid, 380, 3.0, (1.0, 0.78, 0.55))
    rimlight((YT.x - 1, YT.y + 4, 5), mid, 350)
    puff('puff', YT + Vector((0, 0, 1.0)), (lt * 0.7) % 1.0, 0.4)
    flakes(T)

def s_hugclose(lt, d):
    set_env('night'); no_sm()
    k = ease(lt / d)
    pose('theo', YT, -90, arms=(0, 0, -6, -6), snow=0.65 - 0.1 * k, brows=0.55, eyes=(0.7, 0), smile=1)
    pose('miap', YT + Vector((1.0, -0.1, 0)), 175, arms=(80, 80, -30, -30), brows=0.3, head=(0, -5))
    h = (head_pos('theo') + head_pos('miap')) / 2
    c = h + lerp(Vector((-1.2, -3.9, 0.0)), Vector((-1.0, -3.4, 0.0)), k)
    set_cam(c, h + Vector((0, 0, -0.05)), 40, 4.0, focus=(h - c).length)
    fill(h + Vector((1, -2.5, 1)), h, 220, 1.5, (1.0, 0.78, 0.55))
    flakes(T, box=6, size=0.02, near=1.4)

def s_melt(lt, d):
    set_env('dark'); no_sm()
    k = ease(lt / d)
    pose('theo', YT, -90, arms=(0, 0, -25, -25), snow=0.5 - 0.25 * k, brows=0.9, eyes=(0.8, 0.3), mouth=0.3)
    pose('miap', YM, -90, brows=0.7 - 0.6 * k, eyes=(1.0 - 1.0 * k, 0), head=(-25 * (1 - k), 0))
    puff('puff', YT + Vector((0, 0, 1.3)), (lt / d), 0.6)
    mid = (YM + YT) / 2 + Vector((0, 0, 1.2))
    set_cam(lerp(mid + Vector((0.2, -5.6, 0.3)), mid + Vector((0.1, -4.6, 0.25)), ease(lt / d)), mid, 24, 8)
    fill(mid + Vector((1, -4, 3)), mid, 350)
    rimlight((1.2, 11, 5), mid, 350)
    flakes(T, near=1.6)

def s_runhome(lt, d):
    set_env('dark'); no_sm()
    O('mia_door').rotation_euler = (0, 0, math.radians(-100 * eout((lt - (d - 0.55)) / 0.3)))
    k = clamp(lt / d)
    p = lerp((YT.x - 0.5, 7.9, 0.0), (0.3, 11.9, 0.0), k)
    pose('theo', p, 100, walk=1.0, phase=lt * 2.6, brows=0.8, lean=12)
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.6, snow=1.0, eyes=(0.6, 0))
    set_cam(lerp((3.6, 4.4, 1.1), (3.2, 5.0, 1.2), ease(lt / d)), (0.9, 9.8, 1.2), 24, 8)
    fill((3, 5, 4), Vector(p) + Vector((0, 0, 1)), 900)
    rimlight((0, 15, 4), (0, 10, 1), 300)
    flakes(T)

def s_newsm(lt, d):
    set_env('day'); no_sm()
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.2, snow=1.0)
    pose('theo', YM + Vector((-0.7, -1.6, 0)), 66, brows=0.6, head=(0, 8), arms=(5, 5, 0, 0))
    c = lerp(YM + Vector((2.9, -4.4, 1.2)), YM + Vector((2.3, -3.6, 1.25)), ease(lt / d))
    set_cam(c, YM + Vector((-0.3, -0.7, 1.2)), 30, 5.6)

def s_theoq2(lt, d):
    set_env('day'); no_sm()
    m = mouth('T1', T)
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.2, snow=1.0)
    pose('theo', YM + Vector((-0.7, -1.6, 0)), 66, brows=0.75, head=(0, 8), mouth=m, arms=(5, 5, 0, 0))
    facecam('theo', 38, 2.7, up=0.1, push=0.25 * ease(lt / d), lens=40)

def s_blink3(lt, d):
    set_env('day'); no_sm()
    tb = L('N15')[1] - 0.4
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.6, snow=1.0, eyes=(0, -0.4), blink=blinkf(T, tb, 0.26))
    pose('theo', YM + Vector((-0.7, -1.6, 0)), 66, brows=0.6, head=(0, 8), arms=(5, 5, 0, 0))
    h = head_pos('miap')
    c = h + lerp(Vector((0.5, -3.6, 0.1)), Vector((0.3, -2.7, 0.05)), eout(lt / d))
    set_cam(c, h + Vector((0, 0, -0.55)), 45, 4.0, focus=(h - c).length)

def s_hook(lt, d):
    # intro: the giant leans over the north roofs and taps a snowman on the head
    set_env('night')
    s = SM_TAP[-1]
    sp = smhead(s)
    hp = Vector((s[1] - 3, 31.0, 28.0 - 3.0 * (1 - eout(lt / 1.2))))
    giant(hp, (24, 0, -4), wide=0.35, brows=-0.3, look=sp, glow=0.7)
    keyface(6000, 1, hp + Vector((0, -44, 0)))
    tip, i, since = tap_path(lt, [sp], [0.55])
    if lt > 0.55: tip = sp + Vector((0, 0, 1.4 * eout((lt - 0.55) / 0.4) - 1.4 * ein((lt - 1.25) / 0.35) * (lt < 1.6)))
    puff('puff', sp, (lt - 0.55) / 0.6, 0.8)
    puff('puff2', sp, (lt - 1.6) / 0.6, 0.6)
    k = ease(lt / d)
    c = lerp((s[1] + 1.3, 2.2, 0.8), (s[1] + 0.9, 3.0, 1.0), k)
    set_cam(c, lerp((s[1] - 0.4, 14, 7.5), (s[1] - 0.2, 14, 9.0), k), 20, 8,
            focus=(sp - Vector(c)).length, shake=shake(lt, 0.04 * (0.55 < lt < 0.9)))
    aim(tip, -1, 7, 12, 5)
    fill(Vector(c) + Vector((0, -2, 3)), sp, 300)
    flakes(T)
    INFO['tap'] = [0.55, 1.6]

def s_tap(lt, d):
    set_env('night')
    pts = [smhead(s) for s in SM if -45 < s[1] < -6][-3:]
    tt = [0.1 + i * d * 0.33 for i in range(len(pts))]
    tip, i, since = tap_path(lt, pts, tt, 1.3)
    hx = lerp(pts[0].x, pts[-1].x, ease(lt / d))
    giant(Vector((hx - 3, 33.0, 21.0)), (24, 0, -4), wide=0.3, look=tip, glow=0.6)
    keyface(5000, 1, Vector((hx, -11, 21)))
    for k, (pp, t0) in enumerate(zip(pts, tt)):
        if 0 <= lt - t0 < 0.6: puff('puff' if k % 2 == 0 else 'puff2', pp, (lt - t0) / 0.6, 0.7)
    c = lerp((-3.0, 1.4, 1.3), (-4.5, 1.8, 1.5), ease(lt / d))
    set_cam(c, (-24, 10, 5.0), 24, 8)
    aim(tip, 1, 6, 12, 6)
    fill((-6, -2, 5), (-20, 8, 2), 600, 4)
    flakes(T)

def s_rowday(lt, d):
    set_env('day')
    row = [s for s in SM if 8 < s[1] < 40][:4]
    for i, s in enumerate(row):
        ph = lt * 1.4 + i * 0.37
        wv = -150 + 25 * math.sin(ph * 6.28)
        pose(f'kid{i}', (s[1] + 1.95, s[2] - 0.3, 0), -90 - 15 * (i % 2), arms=(0, 0, 0, wv if i % 2 == 0 else -10), smile=1,
             head=(12 * math.sin(ph * 2), -5), mouth=0.3)
    k = ease(lt / d)
    c = lerp((22.3, 4.6, 1.3), (29.5, 4.9, 1.4), k)
    set_cam(c, Vector(c) + Vector((6.0, 3.6, 0.0)), 26, 8)

def s_take(lt, d):
    set_env('night')
    kx, ky = 17.0, 8.6
    hp = Vector((kx + 2, 33.0, 21.0))
    giant(hp, (24, 0, 6), wide=0.6, brows=-0.5, look=(kx, ky, 2), glow=0.7)
    keyface(6000, -1, hp + Vector((0, -44, 0)))
    k = eout(lt / (d * 0.6)); up = ease((lt - d * 0.7) / (d * 0.3))
    tip = lerp((kx + 0.3, ky - 0.6, 8.0), (kx + 0.05, ky - 0.45, 2.3), k) + Vector((0, 0, 3.5 * up))
    pose('theo', (kx, ky, 3.5 * up), -90, brows=0.6 + 0.3 * k, head=(0, -25), eyes=(0, 0.5), arms=(40 + 60 * k, 40 + 60 * k, 0, 0),
         legs=(-25 * up, 25 * up), mouth=0.8 * k)
    c = lerp((kx - 2.4, 2.6, 0.8), (kx - 2.0, 3.2, 0.9), ease(lt / d))
    set_cam(c, (kx + 0.8, 16, 8), 20, 8, focus=(Vector((kx, ky, 1.5)) - Vector(c)).length)
    aim(tip, 1, 6, 12, 5)
    fill(Vector(c) + Vector((0, -1, 3)), (kx, ky, 1.5), 300)
    flakes(T)

def s_grin1(lt, d):
    set_env('night')
    giant(GN, (0, 4 * math.sin(lt * 2), 180), wide=0.85, brows=-0.7, look=GN + Vector((0, 40, -4)), glow=0.5)
    keyface(7000, -1)
    c = lerp(Vector((1.2, -6.0, 14.0)), Vector((0.7, -9.5, 15.0)), eout(lt / d))
    set_cam(c, GN + Vector((0, 0, -4.5)), 42, 8)
    flakes(T, box=14)

def s_toomany(lt, d):
    set_env('night')
    s = [x for x in SM if -15 < x[1] < -6][0]
    sx, sy = s[1], s[2]
    kp = Vector((sx + 2.0, sy - 0.1, 0))
    dart = 1.0 if lt < 0.35 * d else (-1.0 if lt < 0.7 * d else 0.0)
    pose('kid3', kp, -90, arms=(0, 0, -25, -25), snow=1.0, eyes=(dart, 0.1), brows=0.6)
    mid = Vector((sx + 0.8, sy, 1.4))
    c = lerp(mid + Vector((0.0, -5.0, 0.15)), mid + Vector((0.0, -3.9, 0.1)), ease(lt / d))
    set_cam(c, mid, 30, 5.6)
    fill(mid + Vector((1.5, -4, 3)), mid, 300)
    rimlight(mid + Vector((0, 4, 5)), mid, 400)
    flakes(T)

def s_eyepeek(lt, d):
    set_env('night')
    look = lerp((-12, 8, 2), (12, 8, 2), ease((lt - 0.3) / 0.6)) if lt < 1.0 else lerp((12, 8, 2), (-3, 8, 2), ease((lt - 1.1) / 0.5))
    giant(GN, (0, 0, 180), flat=0.6, brows=-1.0, look=look, glow=0.6, blink=0.35)
    keyface(7000, 1)
    c = GN + lerp(Vector((2.6, 44.0, -3.0)), Vector((2.0, 40.0, -3.5)), ease(lt / d))
    set_cam(c, GN + Vector((0, 0, -0.5)), 45, 8)
    flakes(T, box=10)

def s_mia(lt, d):
    set_env('day')
    pose('mia', YM, -90, arms=(75, 75, 50, 50), brows=-0.6, head=(15 * math.sin(lt * 1.5), 0))
    pose('theo', YS + Vector((0.9, -0.6, 0)), 160, arms=(60, 20 + 25 * math.sin(lt * 9), 0, 0), smile=1)
    pose('kid0', (YM.x - 9.5, 7.8, 0), -60, arms=(70, 70, 0, 0), smile=1, lean=20)
    pose('kid1', (YM.x + 9.0, 8.2, 0), -120, arms=(70, 70, 0, 0), smile=1, lean=20)
    a = lerp(-0.35, 0.25, ease(lt / d))
    c = Vector((YM.x + 4.6 * math.sin(a), YM.y - 4.6 * math.cos(a), 1.3))
    set_cam(c, YM + Vector((0, 0, 1.15)), 28, 8)

def s_babies(lt, d):
    set_env('day')
    m = mouth('M1', T)
    pose('mia', YM, -90, arms=(75, 75, 50, 50), brows=-0.7, mouth=m, head=(8, -4 + 6 * m))
    pose('theo', YS + Vector((0.9, -0.6, 0)), -60, brows=0.3, smile=0, head=(20, 0))
    h = head_pos('mia')
    set_cam(h + Vector((0.6, -3.5 + 0.45 * ease(lt / d), -0.3)), h + Vector((0, 0, -0.5)), 40, 2.8)

def s_lightsout(lt, d):
    wave = [('NG3', 0.35), ('NG2', 0.6), ('NG1', 0.85), ('NTree', 0.95), ('NG0', 1.1), ('Night', 1.2)]
    g = {k: (1.0 if lt < t0 else 0.0) for k, t0 in wave}
    k = ease((lt - 0.8) / 0.6)
    set_env('night', groups=g, mix=('dark', k))
    rise = eout((lt - 1.0) / (d - 1.0))
    hp = Vector((26, -46, lerp(-6, 22, rise)))
    giant(hp, (0, 0, 180 + 22), wide=0.4, brows=-0.3, look=(-30, 0, 2), glow=2.5 * rise)
    keyface(2500 * rise, -1, hp)
    set_cam((-38, 2.2, 2.4), lerp((14, -8, 9), (18, -14, 12), ease(lt / d)), 22, 8)
    flakes(T, box=30)

def s_count(lt, d):
    set_env('dark')
    m = mouth('G1', T, 1.3)
    giant(GN, (8, 0, 180), talk=0.7 * m, brows=-0.3, look=(0, 8, 2), glow=1.5)
    keyface(5000, 1)
    set_cam(lerp((3.0, -4.0, 13.0), (2.4, -7.0, 14.0), ease(lt / d)), GN + Vector((0, 0, -2)), 40, 8)
    flakes(T, box=16)

def s_taps(lt, d):
    set_env('dark')
    pts = [smhead(s) for s in SM_TAPS]
    pts = pts[:2] + [Vector((SM_TAPS[1][1] + 6.0, SM_TAPS[1][2], 2.95))]
    no_sm(); pose('theo', YT, -90, arms=(0, 0, -6, -6), snow=0.65, brows=0.8); pose('miap', YT + Vector((1.0, -0.1, 0)), 175, arms=(80, 80, -30, -30), brows=0.8)
    tt = [0.1 + i * 0.27 * d for i in range(len(pts))]
    tip, i, since = tap_path(lt, pts, tt, 1.0)
    t1 = tt[-1] + 0.25
    if lt > t1:   # moves on toward her house
        tip = (pts[-1] + Vector((0, 0, 1.0))).lerp(Vector((YT.x + 0.3, YT.y - 0.4, 3.0)), ease((lt - t1) / max(0.3, d - t1)))
    hp = Vector((-8, GN.y + 6, 23))
    giant(hp, (10, 0, 180), look=tip, glow=1.2)
    for k, (pp, t0) in enumerate(zip(pts, tt)):
        if 0 <= lt - t0 < 0.6: puff('puff' if k % 2 == 0 else 'puff2', pp, (lt - t0) / 0.6, 0.7)
    c = lerp((4.2, 10.8, 1.4), (3.6, 10.6, 1.6), ease(lt / d))
    set_cam(c, (-12, 6.8, 3.0), 26, 8)
    fill((4, 5, 5), (-4, 8, 1.5), 500, 4)
    aim(tip, -1, 7, 12, 6)
    flakes(T)

def bed_mia(lt, brows=0.8, look=(60, 10), m=0.0):
    bpy.context.view_layer.update()
    pw = O('bed_pillow').matrix_world.translation
    pose('miap', (pw.x, pw.y + 0.35, pw.z - 1.0), 90, legs=(-88, -88), arms=(25, 25, 0, 0), brows=brows,
         head=look, eyes=(0.4, 0.25), mouth=m)

def room_light():
    fill((0.0, 12.5, 6.4), (1.8, 16.5, 4.4), 700, 2.2, (0.55, 0.7, 1.0))
    rimlight((3.8, 19.5, 7.4), (1.5, 14.0, 4.4), 120, 1.5, (1.0, 0.75, 0.5))

def s_window(lt, d):
    set_env('dark')
    room_light()
    bed_mia(lt)
    k = eout(lt / (d * 0.65))
    tip = lerp((-4.5, 10.6, 8.5), (0.35, 11.82, 5.45), k) + Vector((0, 0.04 * math.sin(lt * 30) * (lt > d * 0.8), 0))
    giant(GN, (6, 0, 180), wide=0.3, brows=-0.5, look=(0, 12, 5), glow=1.0)
    set_cam(lerp((3.0, 7.6, 3.2), (2.5, 8.6, 3.6), ease(lt / d)), (0.1, 12.0, 5.6), 24, 8)
    aim(tip, -1, 7, 12, 5)
    fill((3.5, 6, 5), Vector(tip), 500, 2.5)
    flakes(T)

def s_oneshort(lt, d):
    set_env('dark')
    room_light()
    m = mouth('G2', T, 1.3)
    bed_mia(lt, brows=0.95, look=(55, 8))
    rotz = 180
    giant(Vector((0, 0, 0)), (0, 0, rotz), talk=m * 0.6, brows=-1.0, look=(1.0, 15.5, 5.9), glow=0.0)
    e = eye_world(-1)
    hp = Vector((0.1, 7.3, 5.4)) - e
    giant(hp, (0, 0, rotz), talk=m * 0.6, brows=-1.0, look=(1.0, 15.5, 5.9), glow=0.0)
    area('keylight', (2.0, 10.6, 8.0), Vector((0.1, 7.3, 5.4)), 160, 2.0, (0.7, 0.8, 1.0))
    set_cam(lerp((-1.4, 16.6, 6.0), (-1.0, 15.6, 5.8), eout(lt / d)), (0.6, 12.0, 5.3), 26, 8)
    flakes(T, show=False)

def s_run(lt, d):
    set_env('dark')
    O('mia_door').rotation_euler = (0, 0, math.radians(-100 * eout(lt / 0.25)))
    k = clamp((lt - 0.12) / (d - 0.1))
    p = lerp((0.0, 12.6, 0.0), (0.4, 8.6, 0.0), k)
    pose('miap', p, -90, walk=1.0, phase=lt * 2.6, brows=0.8, lean=12)
    giant(GN, (0, 0, 180), brows=-0.3, look=(0, 8, 2), glow=1.0)
    set_cam(lerp((3.4, 5.4, 1.0), (3.0, 5.8, 1.1), ease(lt / d)), (0.2, 10.5, 1.4), 22, 8)
    fill((3, 5, 4), (0.3, 10, 1), 400)
    rimlight((0, 15, 4), (0, 10, 1), 300)
    flakes(T)

def s_roll(lt, d):
    set_env('dark')
    no_sm()
    k = lt / d
    p = Vector((0.9, lerp(8.8, 7.9, k), 0.3))
    pose('miap', p, 180, tilt=90, spin=-360 * 1.6 * k, brows=0.8, snow=0.15 + 0.85 * ease(k), arms=(170, 170, 0, 0))
    set_cam((3.2, 5.6, 1.0), (1.0, 8.3, 0.4), 28, 8)
    fill((3.5, 5, 3), (1, 8.3, 0.4), 350)
    puff('puff', (0.6, 8.2, 0.3), (k * 2) % 1.0, 0.8)
    flakes(T)

def s_freeze(lt, d):
    set_env('dark')
    no_sm()
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.65, eyes=(0, 0), snow=1.0)
    c = lerp(Vector((YM.x - 0.5, 2.4, 1.5)), Vector((YM.x - 0.5, 3.4, 1.5)), eout(lt / 0.35))
    set_cam(c, YM + Vector((-0.2, 0, 1.25)), 26, 8)
    fill((-1, 3, 4), (-1.1, 7.6, 1.2), 350)
    rimlight((-1, 11, 5), (-1, 7.6, 1.5), 300)
    flakes(T)

def s_hundred(lt, d):
    set_env('dark')
    no_sm()
    m = mouth('G3', T, 1.3)
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.65, snow=1.0)
    hp = GN + Vector((0, 8, -2))
    giant(hp, (14, 0, 180), talk=0.6 * m, wide=0.3, brows=-0.2, look=YM + Vector((0, 0, 2)), glow=1.3)
    keyface(5000, 1, hp)
    top = head_pos('miap') + Vector((0, 0, 0.66))
    tip, i, since = tap_path(lt, [top], [0.45], 1.2)
    puff('puff', top, (lt - 0.45) / 0.6, 0.5)
    c = lerp((3.2, 4.8, 1.3), (2.9, 5.2, 1.4), ease(lt / d))
    set_cam(c, YM + Vector((0, 0, 1.7)), 26, 8)
    fill((2, 4, 4), YM + Vector((0, 0, 1.2)), 300)
    aim(tip, -1, 7, 12, 6)
    flakes(T)

def s_smile(lt, d):
    set_env('dark')
    cut = 99.0
    k = ease((lt - cut) / 0.35)
    giant(GN, (4, 3 - 3 * k, 180), wide=0.9 * (1 - k), flat=k, brows=0.4 * (1 - k) - 1.0 * k, look=(0, 8, 2), glow=1.0 + 0.8 * k,
          blink=0.4 * k)
    keyface(5000, 1)
    c = lerp(Vector((2.0, -6, 15)), Vector((1.4, -10, 16)), ease(lt / d))
    set_cam(c + Vector(shake(lt, 0.03 * k)), GN + Vector((0, 0, -2.5)), 45, 8)
    flakes(T, box=14)

def s_andone(lt, d):
    set_env('dark')
    m = mouth('G4', T, 1.3)
    tilt = 14 * ease(lt / 0.8)
    giant(GN, (6, tilt, 180), talk=0.7 * m, brows=0.8, look=lerp((0, 8, 2), (2.5, 8, 2), ease((lt - 0.6) / 0.4)), glow=1.2)
    keyface(5000, -1)
    set_cam(lerp((-1.2, -6, 15), (-0.8, -10, 16), ease(lt / d)), GN + Vector((0, 0, -1.5)), 42, 8)
    flakes(T, box=14)

def s_brother(lt, d):
    set_env('dark')
    k = ease((lt - 0.35) / 0.4)
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.55 + 0.25 * k, eyes=(-1.0 * k, 0), snow=1.0, head=(-12 * k, 0))
    pose('theo', YT, -90, arms=(0, 0, -25, -25), brows=0.6 + 0.2 * k, eyes=(1.0 * k, 0), snow=1.0, head=(14 * k, 0))
    mid = (YM + YT) / 2 + Vector((0, 0, 1.2))
    tgt = mid + Vector((-0.12 if YM.x < YT.x else 0.12, 0, -0.1))
    set_cam(lerp(tgt + Vector((0, -6.0, 0.3)), tgt + Vector((0, -5.3, 0.25)), ease(lt / d)), tgt, 24, 8)
    fill(mid + Vector((1, -4, 3)), mid, 350)
    rimlight((1.2, 11, 5), mid, 350)
    flakes(T)

def s_hiding(lt, d):
    set_env('dark')
    m = mouth('G2', T, 1.3)
    look = lerp((YM.x - 3, 8, 2), (YT.x + 3, 8, 2), 0.5 + 0.5 * math.sin(lt * 5))
    giant(GN, (0, 0, 180), talk=0.6 * m, brows=-1.0, look=look, glow=1.4, blink=0.3)
    keyface(6000, 1)
    c = GN + lerp(Vector((-2.6, 43.0, -3.5)), Vector((-2.0, 39.0, -4.0)), ease(lt / d))
    set_cam(c, GN + Vector((0, 0, -1.5)), 45, 8)
    flakes(T, box=10)

def s_between(lt, d):
    set_env('dark')
    no_sm()
    pose('miap', YM, -90, arms=(30, 30, 0, 0), brows=0.85, eyes=(0, 0.6))
    pose('theo', YT, -90, arms=(0, 0, -25, -25), brows=0.85, snow=0.55, eyes=(0, 0.6))
    hp = GN + Vector((0, 8, -2))
    u = 0.5 + 0.5 * math.sin(lt * 2.2 - 1.3)
    tip = Vector((lerp(YM.x, YT.x, u), 6.0, 2.4 + 0.15 * math.sin(lt * 3)))
    giant(hp, (12, 0, 180), wide=0.3, brows=-0.6, look=tip + Vector((0, 1.5, 0)), glow=1.4)
    keyface(5000, 1, hp)
    mid = (YM + YT) / 2
    set_cam(lerp((YT.x + 3.4, 5.2, 1.7), (YT.x + 3.0, 5.5, 1.7), ease(lt / d)), (YM.x + 0.3, 7.4, 1.6), 24, 8)
    fill((YT.x + 3, 4, 4), mid + Vector((0, 0, 1.2)), 300)
    aim(tip, -1, 7, 12, 6)
    flakes(T)

def carrot_tip():
    bpy.context.view_layer.update()
    return O('miap_carrot').matrix_world @ Vector((0, 0, -0.17))

def s_flake(lt, d):
    set_env('dark')
    k = ease((lt - 0.2) / (d * 0.8))
    pose('miap', YM, -90, arms=(0, 0, -25, -25), brows=0.75, snow=1.0, eyes=(0, -0.6 * k))
    tip = carrot_tip()
    land = ease((lt - 0.2) / (d * 0.75))
    fp = tip + Vector((0.05 * math.sin(lt * 4) * (1 - land), 0, 0.012 + 0.9 * (1 - land)))
    fl = O('bigflake'); fl.location = fp; fl.scale = (2.6, 2.6, 2.6); fl.rotation_euler = (0.3 * (1 - land), lt * 1.5 * (1 - land), 0.4)
    h = head_pos('miap')
    c = h + Vector((0.35, -2.9 + 0.3 * ease(lt / d), 0.15))
    tg = lerp(h + Vector((0, -0.2, 0.2)), tip, land * 0.35)
    set_cam(c, tg, 45, 4.0, focus=(tg - c).length)
    fill(h + Vector((0.8, -2.6, 1.2)), h, 260, 1.5)
    flakes(T, box=6, size=0.02, near=1.6)

def s_achoo(lt, d):
    set_env('dark')
    k = clamp((lt - 0.22) / 0.06)
    jerk = math.sin(clamp((lt - 0.1) / 0.3) * math.pi)
    pose('miap', YM, -90, arms=(0, 0, -25 * (1 - k), -25 * (1 - k)), brows=-0.4 if lt < 0.22 else 0.9, mouth=1.0 if 0.18 < lt < 0.5 else 0.2,
         snow=1.0 - k, head=(0, 25 * jerk), lean=12 * jerk)
    pose('theo', YT, -90, arms=(0, 0, -25, -25), brows=0.9, snow=1.0, eyes=(1.0, 0), head=(20, 0))
    puff('puff', YM + Vector((0, 0, 1.6)), (lt - 0.22) / 0.7, 2.0)
    puff('puff2', YM + Vector((0, 0, 0.8)), (lt - 0.25) / 0.7, 1.6)
    c = YM + Vector((0.8, -3.6, 1.6))
    set_cam(c, YM + Vector((0.6, 0, 1.5)), 30, 8, shake=shake(lt, 0.05 * (0.2 < lt < 0.5)))
    fill(YM + Vector((1, -3, 3)), YM + Vector((0, 0, 1.2)), 350)
    flakes(T)

def s_found(lt, d):
    set_env('dark')
    m = mouth('G4', T, 1.3)
    k = eout(lt / d)
    c = lerp(Vector((0.5, -6, 14)), Vector((0.3, -19, 19)), 0.1 + 0.9 * k)
    set_cam(c, GN + Vector((0, 0, -2.5)), 30, 8)
    giant(GN, (10 + 8 * k, 0, 180), talk=0.5 * m, wide=0.9, brows=-0.9, look=c, glow=2.0)
    keyface(6000, 1)
    flakes(T, box=12)

def s_black(lt, d):
    INFO['black'] = True

SHOTF = {k[2:]: v for k, v in globals().items() if k.startswith('s_')}

def shot_at(t):
    sh = TL['shots']; i = 0
    while i + 1 < len(sh) and sh[i + 1][1] <= t: i += 1
    s = sh[i][1]; e = sh[i + 1][1] if i + 1 < len(sh) else TL['total']
    return sh[i][0], t - s, e - s

def apply(t):
    global T
    T = t; INFO.clear()
    name, lt, d = shot_at(t)
    reset()
    SHOTF[name](lt, d)
    INFO['shot'] = name
    return INFO
