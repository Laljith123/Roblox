# Per-frame scene state for Whistle Town. apply(t) sets everything for time t (seconds).
import bpy, math, json, random
from mathutils import Vector
import rig
from rig import O, set_env, set_cam, pose, giant, clock, hide_all_chars, show_char
from world import *

TL = None
def load(path):
    global TL; TL = json.load(open(path))

def L(k): return TL['lines'][k]
def env_at(k, t):
    a, b = L(k)
    if t < a or t > b: return 0.0
    e = TL['env'][k]; i = int((t - a) * 100)
    return e[min(i, len(e) - 1)]
def mouth(k, t, gain=1.4):
    return min(1.0, env_at(k, t) * gain)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)
def eout(x):
    x = clamp(x); return 1 - (1 - x) ** 3
def ein(x):
    x = clamp(x); return x ** 3
def lerp(a, b, x):
    if isinstance(a, (tuple, list)): return tuple(lerp(p, q, x) for p, q in zip(a, b))
    return a + (b - a) * x
def shake(t, amp, freq=11.0, seed=0):
    return tuple(amp * (math.sin(t * freq * (1.3 + 0.37 * i) + seed * 2.1 + i * 1.7) * 0.6 +
                        math.sin(t * freq * 2.7 * (1 + 0.21 * i) + i) * 0.4) for i in range(3))

BOULD = [(random.Random(i).uniform(-8, 8), random.Random(i + 50).uniform(-6, 6), random.Random(i + 99).uniform(40, 85),
          random.Random(i + 7).uniform(0, 0.6)) for i in range(10)]
def boulders(t0, t):
    for i, (dx, dy, z0, delay) in enumerate(BOULD):
        b = O(f'boulder{i}'); tt = t - t0 - delay
        if tt < 0 or t0 < 0: b.location = (0, 0, -300); continue
        z = z0 - 0.5 * 30 * tt * tt
        b.location = (-72 + dx + tt * 6, 42 + dy - tt * 3, max(-10, z))
        b.rotation_euler = (tt * 3, tt * 2, 0)

def key(pos, energy=150, size=2.0, target=None):
    k = O('keylight'); k.location = pos; k.data.energy = energy; k.data.size = size
    if target is not None:
        k.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()

def reset():
    hide_all_chars()
    giant(0, 0, 0, (0, 0, 0), (0, 0, 0))
    O('cloth').location = (0, 0, 3.0); O('cloth').scale = (1, 1, 1)
    O('suitcase').location = (0, 0, -50); O('lantern').location = (0, 0, -50)
    O('lant_light').data.energy = 0
    boulders(-1, 0)
    clock(9 * 3600 + 14 * 60 + 5 + T * 1.0)

T = 0.0
INFO = {}
def head_pos(name):
    bpy.context.view_layer.update()
    return O(name + '_neck').matrix_world @ Vector((0.0, 0.0, 0.36))
def mouth_pos(name):
    bpy.context.view_layer.update()
    return O(name + '_mouthp').matrix_world.translation.copy()

# ------------------------------------------------------------------ shots (lt local time, d duration)
def s_hook(lt, d):
    set_env('dayhaze', fog=0.0024, fcol=(0.45, 0.5, 0.58))
    p = clamp(lt / 0.45)
    pose('milo', (6, 0.3, 0.0), -90, pucker=ease(p), eyes=(0, 0.02), brows=0.3 * ease(p), head=(0, -6))
    g = ease((lt - 0.55) / 0.5)
    giant(eye_open=g, eye_glow=25 * g)
    up = ease((lt - 0.35) / 0.8)
    tgt = lerp((6, 0.3, 2.2), (6, 40, 17), up)
    set_cam((6.0, -3.6 + 0.6 * lt, 1.55), tgt, lerp(32, 26, up), 5.6 if up < 0.5 else 16)

def s_sign(lt, d):
    set_env('day')
    x = eout(lt / d)
    set_cam((SIGN[0] + 0.3, SIGN[1] - lerp(6.6, 4.9, x), 2.3), (SIGN[0], SIGN[1], 2.35), 30, 8)

def s_shh(lt, d):
    set_env('day')
    # kid facing the camera starts to whistle; mom behind grabs his shoulder, he stops
    kp = (-12.6, 1.2, 0); mp = (-11.75, 1.95, 0)
    g = ease((lt - 0.3) / 0.22)
    pose('kid', kp, -90, pucker=1.0 - ease((lt - 0.45) / 0.15), brows=0.9 * g, eyes=(0, 0.03 * g), head=(0, -6 + 4 * g))
    pose('mom', mp, -125, arms=(0, 0, 0, 0), head=(0, 14 * g), brows=-1.0 * g, mouth=0.12 * g)
    O('mom_armp-1').rotation_euler = (0, -math.radians(62 * g), 0)
    set_cam((-13.7 + 0.15 * lt, -2.5, 1.6), (-12.15, 1.5, 1.75), 30, 4)

def s_cage(lt, d):
    set_env('day')
    x = ease((lt - 0.25) / 0.55)
    O('cloth').location = (0, 0, lerp(2.2, 0.0, x))
    sh = shake(lt, 0.01, 6)
    set_cam(Vector((-19.3, -2.1, 5.2)) + Vector(sh), (-20, -5.45, 5.7), 42, 5.6)

def s_aerial(lt, d):
    set_env('day')
    x = lt / d
    set_cam(lerp((75, -42, 46), (58, -36, 38), x), lerp((-20, 18, 8), (-30, 22, 14), x), 22, 16)

def s_thumbmove(lt, d):
    set_env('day')
    m = ease(lt / 0.8)
    giant(thumb_rot=(0, 4 * m, 0))
    boulders(0.1, lt)
    sk = shake(lt, 0.22 * (1 - clamp((lt - 0.4) / 1.2)) * clamp(lt / 0.15))
    set_cam(Vector((-20, -3, 1.8)) + Vector(sk), (-68, 40, 38), 22, 16)
    for i, (fx, fy) in enumerate(((-26.0, 2.0), (-28.2, 3.9), (-24.3, 4.1))):
        pose(f'folk{i}', (fx + 0.6 * m, fy - 0.5 * m, 0), 138 - i * 12, head=(0, -24 * m), arms=(35 * m, 35 * m, 0, 0))

def s_tiltup(lt, d):
    set_env('day')
    giant(thumb_rot=(0, 4, 0))
    x = ease(lt / d)
    set_cam((-47, 25, 1.9), lerp((-64, 38, 8), (-74, 44, 76), x), 16, 16)

def s_painting(lt, d):
    set_env('interior')
    O('ps_light').data.energy = 220
    x = eout(lt / d)
    px, py = 400, -400.2
    # push in towards the tiny sleeper on the far ridge (upper left of the painting)
    tgt = lerp((px, py, 3.8), (px + 0.69, py, 4.3), x)
    set_cam(lerp((px, py - 6.8, 3.8), (px + 0.69, py - 3.1, 4.3), x), tgt, lerp(30, 38, x), 8)

def s_church(lt, d):
    set_env('day')
    giant(thumb_rot=(0, 4, 0))
    x = lt / d
    set_cam(lerp((-6, -3.5, 1.6), (-9, -3.2, 1.7), x), (-44, 30, 22), 22, 16)
    for i in range(3, 6):
        wx = -27 + (i - 3) * 4.5 + (1 if i % 2 else -1) * 1.2 * lt
        pose(f'folk{i}', (wx, (-2.2 if i % 2 else 2.4), 0), 0 if i % 2 else 180, walk=0.8, phase=lt * 1.6 + i * 0.3)

def milo_walk(t, x0, speed):
    x = x0 - speed * t
    pose('milo', (x, 0.2, 0), 180, walk=1.0, phase=t * 1.7, arms=None)
    s = math.sin(t * 1.7 * 2 * math.pi)
    O('milo_armp-1').rotation_euler = (0, 0, 0)          # right arm holds the suitcase
    O('milo_armp1').rotation_euler = (0, -math.radians(s * 35), 0)
    O('suitcase').location = (x, 0.2 + 0.68, 0.18 + abs(math.cos(t * 1.7 * 2 * math.pi)) * 0.08)
    O('suitcase').rotation_euler = (0, 0, math.pi / 2)
    return x

def s_arrive(lt, d):
    set_env('day')
    giant(thumb_rot=(0, 4, 0))
    x = milo_walk(lt, 38, 1.6)
    set_cam((x - 5.2 + 0.6 * lt, -1.2, 1.9), (x, 0.2, 1.7), 30, 4)
    for i in range(2):
        pose(f'folk{i}', (x - 6 - i * 2.5, (-3.2 if i else 3.4), 0), (60 if i else -60), head=(-30 if i else 30, 0))

def s_eyeroll(lt, d):
    set_env('day')
    x = 38 - 1.6 * 2.03 - 0.4 * lt
    pose('milo', (x, 0.2, 0), 180, eyes=(0, 0.07 * ease(lt / 0.5)), brows=0.6 * ease(lt / 0.5),
         head=(8, -6 * ease(lt / 0.5)), smile=0.3)
    O('suitcase').location = (x, 0.88, 0.18); O('suitcase').rotation_euler = (0, 0, math.pi / 2)
    O('milo_armp-1').rotation_euler = (0, 0, 0)
    h = head_pos('milo')
    set_cam((x - 3.4, 0.55, 2.15), (h.x, h.y, h.z - 0.22), 38, 2.8)

def s_justrock(lt, d):
    set_env('day')
    giant(thumb_rot=(0, 4, 0))
    mp = (-14.0, -1.0, 0)
    yaw = 144
    m = mouth('M1', T, 1.6)
    pose('milo', mp, yaw, mouth=m, smile=0.5, brows=0.5, head=(-25, -4), arms=(0, 0, 0, 0))
    pt = ease(lt / 0.25)
    O('milo_armp-1').rotation_euler = (0, -math.radians(95 * pt), 0)
    O('milo_armp1').rotation_euler = (0, -math.radians(-15 * pt), 0)
    a = math.radians(yaw + 50)
    cp = (mp[0] + 3.2 * math.cos(a), mp[1] + 3.2 * math.sin(a), 1.7)
    set_cam(cp, (mp[0] - 0.15, mp[1] + 0.05, 2.0), 30, 4)

def s_nighttower(lt, d):
    set_env('night')
    giant(thumb_rot=(0, 4, 0))
    x = lt / d
    p = lerp((24, -1.0, 0), (19.2, 3.8, 0), x)
    pose('milo', p, 135, walk=1.0, phase=lt * 1.8)
    set_cam(lerp((32, -6, 1.4), (31, -5, 2.0), x), lerp((18, 8, 12), (16, 10, 19), x), 20, 16)

def s_ladder(lt, d):
    set_env('night')
    x = lt / d
    z = lerp(9.0, 17.5, x)
    ph = lt * 2.0
    pose('milo', (TOWER[0] + 3.05, 7.85, z), 90, arms=(150 + 15 * math.sin(ph * 6.28), 150 - 15 * math.sin(ph * 6.28), 0, 0),
         legs=(-25 * math.sin(ph * 6.28) - 15, 25 * math.sin(ph * 6.28) - 15), head=(0, -25))
    set_cam((22.4, 1.6, z - 5.0), (TOWER[0] + 3.05, 7.9, z + 1.6), 24, 16)

def s_breath(lt, d):
    set_env('night')
    b = math.sin(clamp(lt / d) * math.pi)
    pose('milo', (16, 9.2, TOWER_DECK), -90, hips_z=0.04 * b, head=(0, -12 * b), mouth=0.35 * b,
         arms=(0, 0, 8 * b, 8 * b), brows=0.3)
    key((18.5, 6.0, TOWER_DECK + 4.0), 120, 2.0, (16, 9.2, TOWER_DECK + 2.0))
    set_cam((17.4 + 0.15 * lt, 4.6 + 0.3 * lt, TOWER_DECK + 2.0), (16, 9.2, TOWER_DECK + 2.6), 28, 5.6)

def s_whistle(lt, d):
    set_env('night')
    pk = ease(lt / 0.25)
    pose('milo', (16, 9.2, TOWER_DECK), -90, pucker=pk, head=(0, -4), brows=0.4, hips_z=0.02)
    h = head_pos('milo')
    z = lerp(3.2, 2.4, ease(lt / d))
    key((18.0, 6.5, TOWER_DECK + 4.0), 120, 2.0, h)
    set_cam((h.x + 0.5, h.y - z, h.z - 0.1), (h.x, h.y, h.z - 0.12), 40, 2.8)
    INFO['ring'] = mouth_pos('milo')

def s_wave(lt, d):
    set_env('night')
    pose('milo', (16, 9.2, TOWER_DECK), -90, pucker=1.0)
    set_cam((40, -48, 46 + 2 * lt), (8, 12, 4), 22, 16)
    INFO['ring'] = mouth_pos('milo')

def s_nothing(lt, d):
    set_env('night')
    set_cam((-12 + 0.3 * lt, -2.2, 1.5), (20, 6, 4.5), 26, 16)

FREEZE = 21 * 3600 + 43 * 60 + 17
def s_clockstop(lt, d):
    set_env('night')
    stop = 0.75
    tt = FREEZE + min(lt, stop) * 1.0
    clock(math.floor(tt) + (0.0 if lt > stop else 0.0))
    x = eout(lt / d)
    set_cam((TOWER[0] - 0.4, TOWER[1] - 3.6 - lerp(14.0, 10.5, x), CLOCK_Z - 0.8), (TOWER[0], TOWER[1] - 3.6, CLOCK_Z), 40, 8)

def s_tilt(lt, d):
    set_env('night')
    clock(FREEZE + 0.75)
    r = ein(lt / d) * 14
    sk = shake(lt, 0.25 * clamp(lt / 0.2), 13)
    set_cam(Vector((30, -3, 1.6)) + Vector(sk), (-10, 5, 6), 22, 16, roll=r)
    boulders(0.2, lt)
    giant(thumb_rot=(0, 4, 0))

def s_greta(lt, d):
    set_env('night')
    clock(FREEZE + 0.75)
    gp = (-4.0, -5.4, 0)
    m = mouth('G1', T, 1.5)
    pose('greta', gp, 90, mouth=m, brows=-1.0, head=(0, -4), arms=(0, 0, 0, 0))
    O('greta_armp1').rotation_euler = (0, -math.radians(70), 0)    # lantern up in her left hand
    hand = O('greta_armp1').matrix_world @ Vector((0, 0, -0.95))
    O('lantern').location = hand; O('lant_light').data.energy = 60
    h = head_pos('greta')
    key((h.x + 2.0, h.y + 2.5, h.z + 1.5), 40, 1.5, h)
    sk = shake(lt, 0.02, 9)
    set_cam(Vector((h.x + 0.9, h.y + 3.0, h.z + 0.15)) + Vector(sk), (h.x, h.y, h.z - 0.1), 34, 2.8)

def s_thumbbend(lt, d):
    set_env('night')
    clock(FREEZE + 0.75)
    m = ease(lt / d)
    giant(thumb_rot=(0, lerp(4, 22, m), 0))
    sk = shake(lt, 0.3, 12)
    set_cam(Vector((-14, -3, 1.7)) + Vector(sk), (-62, 36, 38), 20, 16)
    boulders(0.0, lt)

def s_rise(lt, d):
    set_env('night', fog=0.0016, fh=600)
    clock(FREEZE + 0.75)
    giant(thumb_rot=(0, 22, 0))
    pose('milo', (16, 9.2, TOWER_DECK), -90, head=(0, -20), brows=0.8, mouth=0.4)
    x = ein(lt / d) * 0.75 + ease(lt / d) * 0.25
    p0 = Vector((16.3, 4.8, TOWER_DECK + 2.1)); c1 = Vector((16.3, -14, 30)); c2 = Vector((5, -60, 300)); p1 = Vector((-150, -195, 215))
    # pull back away from the belfry first, then curve up and over the fingers, never through them
    cp = (1 - x) ** 3 * p0 + 3 * x * (1 - x) ** 2 * c1 + 3 * x * x * (1 - x) * c2 + x ** 3 * p1
    tg = Vector((16, 8.95, TOWER_DECK + 2.1)).lerp(Vector((0, 70, 40)), ease(lt / d * 1.15))
    set_cam(cp, tg, lerp(28, 18, ease(lt / d)), 16)

def s_reveal(lt, d):
    set_env('nightclear')
    giant(thumb_rot=(0, 22, 0))
    x = lt / d
    set_cam(lerp((-150, -195, 215), (-185, -245, 255), x), (0, 85, 70), 18, 16)

def s_awake(lt, d):
    set_env('nightclear')
    giant(thumb_rot=(0, 22, 0))
    o = ease((lt - 0.35) / 0.35)
    giant(eye_open=o, eye_glow=14 * o, thumb_rot=(0, 22, 0))
    x = lt / d
    set_cam(lerp((0, 150, 318), (0, 175, 322), x), (0, 470, 334), 32, 16)

def s_gpucker(lt, d):
    set_env('nightclear')
    a, b = L('W2')
    p = ease((T - L('N15')[0] - 0.4) / 0.7)
    sk = shake(T, 0.9 * clamp((T - a) / 0.3), 10) if T > a else (0, 0, 0)
    giant(eye_open=1, eye_glow=14, pucker=p, thumb_rot=(0, 22, 0))
    x = ease(lt / d)
    set_cam(Vector(lerp((0, 120, 268), (0, 150, 270), x)) + Vector(sk), (0, 440, 286), 30, 16)
    INFO['ring'] = O('gi_mouthhole').matrix_world.translation.copy()

def s_lightsout(lt, d):
    off = ease((lt - 0.3) / 0.25)
    e = set_env('night', night=1 - off, moon=1.1 * (1 - 0.7 * off))
    giant(thumb_rot=(0, 22, 0))
    clock(FREEZE + 0.75)
    sk = shake(lt, 0.18 * (1 - off * 0.5), 12)
    set_cam(Vector((34, -4, 2.0)) + Vector(sk), (-10, 6, 6), 22, 16)

def s_black(lt, d):
    set_env('night', night=0.0, moon=0.0, stars=0.0, ws=0.0)
    set_cam((0, 0, -200), (0, 0, -400), 30, 16)
    INFO['black'] = True

SHOTF = {n[2:]: f for n, f in globals().items() if n.startswith('s_')}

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
