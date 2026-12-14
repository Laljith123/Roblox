# runs after scene7_base.py in the same namespace
# ---------------------------------------------------------------- new materials
M.update(
    max_shirt=mat('max_shirt', (0.10, 0.30, 0.85), 0.65),
    max_pants=mat('max_pants', (0.06, 0.06, 0.09), 0.7),
    max_cap=mat('max_cap', (0.90, 0.12, 0.08), 0.5),
    zoe_shirt=mat('zoe_shirt', (0.50, 0.20, 0.85), 0.65),
    zoe_pants=mat('zoe_pants', (0.85, 0.85, 0.88), 0.7),
    zoe_hair=mat('zoe_hair', (0.95, 0.40, 0.68), 0.6),
    g_hood=mat('g_hood', (0.12, 0.55, 0.22), 0.75),
    g_pants=mat('g_pants', (0.10, 0.10, 0.14), 0.75),
    g_hair=mat('g_hair', (0.07, 0.045, 0.03), 0.6),
    headset=mat('headset', (0.03, 0.03, 0.035), 0.35),
    slate=mat('slate', (0.035, 0.04, 0.05), 0.5),
    edge=mat('edge', (0.1, 0.9, 0.85), 0.4, (0.1, 0.95, 0.85), 8.0),
    path=mat('path', (0.20, 0.20, 0.22), 0.7),
    path2=mat('path2', (0.27, 0.26, 0.27), 0.7),
    pad=mat('pad', (0.2, 1.0, 0.3), 0.4, (0.15, 1.0, 0.25), 9.0),
    laser=mat('laser', (1, 0.1, 0.1), 0.3, (1.0, 0.08, 0.05), 30.0),
    portal=mat('portal', (0.3, 0.9, 1.0), 0.3, (0.3, 0.85, 1.0), 12.0),
    exit_g=mat('exit_g', (0.2, 1, 0.3), 0.4, (0.2, 1.0, 0.3), 14.0),
    floorw=mat('floorw', (0.36, 0.22, 0.12), 0.55),
    wallp=mat('wallp', (0.40, 0.30, 0.24), 0.8),
    window=mat('window', (0.6, 0.8, 1.0), 0.4, (0.55, 0.75, 1.0), 0.0),
    toy_r=mat('toy_r', (0.85, 0.12, 0.10), 0.5),
    toy_y=mat('toy_y', (0.95, 0.75, 0.10), 0.5),
    toy_b=mat('toy_b', (0.10, 0.35, 0.90), 0.5),
    screen=mat('screen', (0.2, 0.5, 1), 0.3, (0.25, 0.55, 1.0), 0.0),
)
M['nova_bow'] = mat('zoe_bow', (0.98, 0.85, 0.15), 0.5)

# ---------------------------------------------------------------- path geometry
A = 5.5            # path centre line half-size
RISE = 8.0 / 44.0  # z per path unit
S_END = 131.0
def path_xy(s):
    s = np.asarray(s, dtype=float)
    side = (np.floor(s / 11.0).astype(int)) % 4
    u = s % 11.0 - 5.5
    x = np.select([side == 0, side == 1, side == 2, side == 3], [np.full_like(u, A), -u, np.full_like(u, -A), u])
    y = np.select([side == 0, side == 1, side == 2, side == 3], [u, np.full_like(u, A), -u, np.full_like(u, -A)])
    nx = np.select([side == 0, side == 2], [1.0, -1.0], 0.0)
    ny = np.select([side == 1, side == 3], [1.0, -1.0], 0.0)
    return x, y, nx, ny, side, u
def path_z(s): return np.maximum(np.asarray(s, dtype=float) * RISE, 0.0)

GAP = (29.5, 31.5)
PAD_S = 48.5
LAND_S = 92.5
SPIN_S = 103.5

# tower
TOWER_TOP = 24.0
box('tower', (8.0, 8.0, 37.0), (0, 0, TOWER_TOP - 18.5), M['rock'], bevel=0.1)
box('towertop', (8.4, 8.4, 0.5), (0, 0, TOWER_TOP - 0.25), M['rocktop'], bevel=0.06)
rr = random.Random(7)
for k in range(220):   # rock texture cubes on tower faces
    face = rr.randrange(4); z = rr.uniform(-10, TOWER_TOP - 1)
    w_ = rr.uniform(0.6, 1.8); h_ = rr.uniform(0.5, 1.4); v = rr.uniform(-3.6, 3.6); d = rr.uniform(0.08, 0.22)
    m_ = M['rock2'] if rr.random() < 0.5 else M['basalt']
    if face == 0: box('tex', (d * 2, w_, h_), (4.0, v, z), m_, bevel=0.03)
    if face == 1: box('tex', (w_, d * 2, h_), (v, 4.0, z), m_, bevel=0.03)
    if face == 2: box('tex', (d * 2, w_, h_), (-4.0, v, z), m_, bevel=0.03)
    if face == 3: box('tex', (w_, d * 2, h_), (v, -4.0, z), m_, bevel=0.03)
# torches on tower faces just above the path
for s_ in np.arange(6.0, S_END - 4, 7.3):
    x, y, nx, ny, side, u = path_xy(s_)
    if abs(u) > 3.8: continue
    tz = float(path_z(s_)) + 3.0
    tx, ty = float(x - nx * 1.42), float(y - ny * 1.42)
    box('torchpost', (0.18, 0.18, 0.6), (tx, ty, tz - 0.35), M['wood'], bevel=0.02)
    box('torchfire', (0.26, 0.26, 0.26), (tx, ty, tz + 0.05), M['torch'], bevel=0.02)

# path blocks
for turn in range(4):
    for side in range(4):
        sc0 = turn * 44 + side * 11
        if sc0 > S_END + 1: break
        # corner block at start of this side (s = sc0)
        x, y, *_ = path_xy(sc0 + 1e-6)
        zt = float(path_z(sc0))
        box('corner', (3.0, 3.0, 0.6), (float(x), float(y), zt - 0.3), M['path2'], bevel=0.05)
        for j, uu in enumerate(np.arange(-3.5, 3.6, 1.0)):
            s_ = sc0 + 5.5 + uu
            if s_ > S_END + 1: break
            if GAP[0] <= s_ <= GAP[1]: continue
            x, y, nx, ny, sd, u = path_xy(s_)
            zt = float(path_z(s_))
            size = (3.0, 0.98, 0.6) if nx != 0 else (0.98, 3.0, 0.6)
            box('step', size, (float(x), float(y), zt - 0.3), M['path'] if j % 2 else M['path2'], bevel=0.05)
# jump pad niche
px, py, pnx, pny, *_ = path_xy(PAD_S)
PAD = np.array([float(px + pnx * 2.3), float(py + pny * 2.3), float(path_z(PAD_S))])
box('padbase', (1.8, 1.6, 0.6), (PAD[0], PAD[1], PAD[2] - 0.3), M['path2'], bevel=0.05)
pad = box('pad', (1.4, 1.2, 0.12), (PAD[0], PAD[1], PAD[2] + 0.02), M['pad'], bevel=0.02)
# spinner hazard
sx, sy, snx, sny, *_ = path_xy(SPIN_S)
SPIN = np.array([float(sx), float(sy), float(path_z(SPIN_S)) + 0.7])
hub = empty('spinhub', tuple(SPIN))
box('spinbar', (3.0, 0.18, 0.18), (0, 0, 0), M['laser'], hub, bevel=0.0)
box('spincap', (0.4, 0.4, 0.3), (0, 0, 0), M['metal'], hub, bevel=0.04)
box('spinpole', (0.2, 0.2, 0.7), (float(sx), float(sy), SPIN[2] - 0.35), M['metal'], bevel=0.02)
bake(hub, 'rotation_euler', 2, T * 2 * math.pi * 1.2)

# base platform + start sign
box('base', (16.0, 16.0, 2.0), (0, 0, -1.0), M['rocktop'], bevel=0.08)
box('signpost', (0.25, 0.25, 3.0), (8.6, -8.6, 1.5), M['wood'], bevel=0.02)
box('signboard', (4.6, 0.2, 2.0), (8.6, -8.6, 3.6), M['board'], bevel=0.04, rot=(0, 0, math.radians(45)))
def text(name, body, loc, size, material, rot=(math.pi / 2, 0, 0)):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.extrude = 0.02
    ob = bpy.data.objects.new(name, cu); ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(material); bpy.context.scene.collection.objects.link(ob)
    return ob
text('sign1', '30 SECONDS\nTO ESCAPE', (8.6 + 0.12 * 0.707, -8.6 - 0.12 * 0.707, 3.6), 0.62, M['sign_red'], (math.pi / 2, 0, math.radians(45)))

# exit door on the tower top (faces -Y)
DOOR = np.array([0.0, 0.6, TOWER_TOP])
for sxd in (-1.45, 1.45):
    box('doorpost', (0.4, 0.5, 4.0), (sxd, DOOR[1], TOWER_TOP + 2.0), M['slate'], bevel=0.04)
box('doorlintel', (3.3, 0.5, 0.45), (0, DOOR[1], TOWER_TOP + 4.2), M['slate'], bevel=0.04)
box('doorstrip', (3.3, 0.06, 0.1), (0, DOOR[1] - 0.27, TOWER_TOP + 4.0), M['edge'], bevel=0.0)
box('portal', (2.5, 0.12, 3.8), (0, DOOR[1], TOWER_TOP + 1.9), M['portal'], bevel=0.0)
box('exitboard', (3.4, 0.2, 1.0), (0, DOOR[1], TOWER_TOP + 5.0), M['board'], bevel=0.04)
text('exit1', 'EXIT', (0, DOOR[1] - 0.12, TOWER_TOP + 5.0), 0.75, M['exit_g'])
box('ruleboard', (2.4, 0.15, 1.3), (2.9, -1.4, TOWER_TOP + 1.6), M['board'], bevel=0.04)
box('rulepost', (0.18, 0.18, 1.0), (2.9, -1.35, TOWER_TOP + 0.5), M['wood'], bevel=0.02)
text('rule1', '1 PLAYER\nONLY', (2.9, -1.5, TOWER_TOP + 1.6), 0.42, M['sign_red'])

# ---------------------------------------------------------------- the lava box ("game cube")
BW = 22.0; WT = 1.5; RIM = 30.0; WB = -12.0
for k_, (sz_, loc_) in enumerate([((2 * BW + 2 * WT, WT, RIM - WB), (0, BW + WT / 2, (RIM + WB) / 2)),
                                  ((2 * BW + 2 * WT, WT, RIM - WB), (0, -BW - WT / 2, (RIM + WB) / 2)),
                                  ((WT, 2 * BW, RIM - WB), (BW + WT / 2, 0, (RIM + WB) / 2)),
                                  ((WT, 2 * BW, RIM - WB), (-BW - WT / 2, 0, (RIM + WB) / 2))]):
    box('wall', sz_, loc_, M['slate'], bevel=0.1)
for (sx_, sy_, lx_, ly_) in [(2 * BW + 3.2, 0.12, 0, BW + WT + 0.02), (2 * BW + 3.2, 0.12, 0, -BW - WT - 0.02),
                             (0.12, 2 * BW + 3.2, BW + WT + 0.02, 0), (0.12, 2 * BW + 3.2, -BW - WT - 0.02, 0)]:
    box('edgetop', (sx_, sy_, 0.14), (lx_, ly_, RIM - 0.07), M['edge'], bevel=0.0)
    box('edgebot', (sx_, sy_, 0.14), (lx_, ly_, WB + 1.6), M['edge'], bevel=0.0)
for (cx_, cy_) in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
    box('edgev', (0.14, 0.14, RIM - WB - 1.6), (cx_ * (BW + WT + 0.02), cy_ * (BW + WT + 0.02), (RIM + WB + 1.6) / 2), M['edge'], bevel=0.0)
rr = random.Random(11)
for k in range(260):   # rocky protrusions on inner walls
    face = rr.randrange(4); z = rr.uniform(-4, RIM - 1); v = rr.uniform(-BW + 1, BW - 1)
    d = rr.uniform(0.3, 1.6); w_ = rr.uniform(1.0, 4.0); h_ = rr.uniform(0.8, 3.0)
    m_ = rr.choice([M['rock'], M['rock2'], M['basalt']])
    if face == 0: box('wr', (d, w_, h_), (BW - d / 2 + 0.2, v, z), m_, bevel=0.05)
    if face == 1: box('wr', (d, w_, h_), (-BW + d / 2 - 0.2, v, z), m_, bevel=0.05)
    if face == 2: box('wr', (w_, d, h_), (v, BW - d / 2 + 0.2, z), m_, bevel=0.05)
    if face == 3: box('wr', (w_, d, h_), (v, -BW + d / 2 - 0.2, z), m_, bevel=0.05)
for k in range(28):     # wall torches for warm bokeh
    face = rr.randrange(4); z = rr.uniform(2, RIM - 3); v = rr.uniform(-BW + 3, BW - 3)
    p_ = {0: (BW - 0.3, v), 1: (-BW + 0.3, v), 2: (v, BW - 0.3), 3: (v, -BW + 0.3)}[face]
    box('wtorch', (0.35, 0.35, 0.35), (p_[0], p_[1], z), M['torch'], bevel=0.02)

# lava level
LU = np.clip((T - 3.2) / 31.2, 0, 1)
LAVA = -1.5 + 27.0 * LU ** 1.2
LAVA = np.minimum(LAVA, 25.5)
lv = bpy.data.objects.new('lava', bpy.data.meshes.new('lavam'))
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=BW + 0.5); bm.to_mesh(lv.data); bm.free()
lv.data.materials.append(lava); sc.collection.objects.link(lv)
bake(lv, 'location', 2, LAVA)
box('pitfloor', (2 * BW, 2 * BW, 1.0), (0, 0, WB + 0.5), M['basalt'], bevel=0)

# ---------------------------------------------------------------- the giant's room
FLOOR = WB - 0.5
box('roomfloor', (190, 260, 1.0), (0, 20, FLOOR - 0.5), M['floorw'], bevel=0)
box('backwall', (190, 2, 150), (0, 112, FLOOR + 75), M['wallp'], bevel=0)
box('sidewallL', (2, 260, 150), (-95, 20, FLOOR + 75), M['wallp'], bevel=0)
box('sidewallR', (2, 260, 150), (95, 20, FLOOR + 75), M['wallp'], bevel=0)
box('frontwall', (190, 2, 150), (0, -110, FLOOR + 75), M['wallp'], bevel=0)
box('ceiling', (190, 260, 2), (0, 20, FLOOR + 150), M['wallp'], bevel=0)
win = box('window', (40, 0.6, 30), (-48, 110.8, FLOOR + 60), M['window'], bevel=0)
box('winframe_h', (42, 1.4, 1.4), (-48, 110.6, FLOOR + 60), M['wood'], bevel=0)
box('winframe_v', (1.4, 1.4, 31), (-48, 110.6, FLOOR + 60), M['wood'], bevel=0)
for k_, (m_, p_, s_) in enumerate([(M['toy_r'], (-40, -20), 9), (M['toy_y'], (-36, -8), 7), (M['toy_b'], (38, 30), 10),
                                   (M['toy_y'], (45, -25), 8), (M['toy_r'], (52, 60), 12), (M['toy_b'], (-52, 55), 9)]):
    box('toy', (s_, s_, s_), (p_[0], p_[1], FLOOR + s_ / 2), m_, bevel=0.6, rot=(0, 0, math.radians(17 * k_)))
# gamer desk + monitor behind the giant (glows after the lights come on)
box('desk', (60, 22, 2), (0, 92, FLOOR + 38), M['wood'], bevel=0.3)
box('monitor', (34, 2, 20), (0, 98, FLOOR + 52), M['headset'], bevel=0.4)
mon = box('screen', (31, 0.4, 17), (0, 96.8, FLOOR + 52), M['screen'], bevel=0)
# room lights: off until the reveal
LAMP_ON = smooth((T - 33.45) / 0.35)
for mn_, st_ in (('window', 3.0), ('screen', 4.0)):
    so_ = M[mn_].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for t_, v_ in ((0, 0.0), (33.45, 0.0), (33.8, st_), (DUR, st_)):
        so_.default_value = v_; so_.keyframe_insert('default_value', frame=timemap.frame_of(t_) + 1)

# ---------------------------------------------------------------- characters
mx = Char('Max', M['max_shirt'], M['max_pants'], M['rex_hair'], 'rex')
for ob in bpy.data.objects:
    if ob.name.split('.')[0] in ('Max_cap', 'Max_brim'): ob.material_slots[0].material = M['max_cap']
zo = Char('Zoe', M['zoe_shirt'], M['zoe_pants'], M['zoe_hair'], 'nova')
gi = Char('Giant', M['g_hood'], M['g_pants'], M['g_hair'], 'giant')

def gsmooth(a, sig):
    if sig <= 0: return a
    k = np.arange(-int(3 * sig), int(3 * sig) + 1); w = np.exp(-0.5 * (k / sig) ** 2); w /= w.sum()
    pad_ = np.concatenate([np.repeat(a[:1], len(k) // 2, 0), a, np.repeat(a[-1:], len(k) // 2, 0)])
    return np.stack([np.convolve(pad_[:, j], w, 'valid') for j in range(a.shape[1])], 1)

def ramp(t, t0, t1): return np.clip((t - t0) / max(t1 - t0, 1e-6), 0, 1)

def path_pos(s, off):
    x, y, nx, ny, *_ = path_xy(s)
    return np.c_[x + nx * off, y + ny * off, path_z(s)]

def jump_arc(z, t0, t1, h):
    m = (T >= t0) & (T <= t1); u = (T[m] - t0) / (t1 - t0)
    z[m] += 4 * h * u * (1 - u)
    return z

def run_s(t, t_start, s0, accel_to, rate):
    """hold s0 until t_start, ease in over 0.5 s, then constant rate"""
    s = np.where(t < t_start, s0, s0 + rate * (t - t_start - 0.25))
    e = (t >= t_start) & (t < t_start + 0.5)
    tt = t[e] - t_start; s[e] = s0 + rate * tt * tt / 1.0
    return s

# ---- Max
s_max = run_s(T, 3.3, 1.4, None, 5.0)
s_max = np.minimum(s_max, S_END)
T_MAX_TOP = float(T[np.argmax(s_max >= S_END)])
p_max = path_pos(s_max, -0.55)
# Zoe
s_zoe = run_s(T, 3.4, 1.0, None, 5.0)
T_ZOE_PADSTEP = float(T[np.argmax(s_zoe >= PAD_S - 0.5)])
s_zoe = np.where(T >= T_ZOE_PADSTEP, PAD_S - 0.5, s_zoe)
p_zoe = path_pos(s_zoe, 0.55)
# Zoe steps onto the pad, super jump up to the next turn, waits, then runs again
T_LAUNCH = T_ZOE_PADSTEP + 0.3; T_LAND = T_LAUNCH + 1.1; T_ZOE_GO = 20.4
padpos = PAD.copy()
landpos = path_pos(np.array([LAND_S]), 0.55)[0]
w1 = smooth(ramp(T, T_ZOE_PADSTEP, T_LAUNCH))[:, None]
p_zoe = p_zoe * (1 - w1) + padpos[None] * w1
u = ramp(T, T_LAUNCH, T_LAND)
fl = np.c_[padpos[0] + (landpos[0] - padpos[0]) * smooth(ramp(T, T_LAUNCH + 0.55, T_LAND)),
           padpos[1] + (landpos[1] - padpos[1]) * smooth(ramp(T, T_LAUNCH + 0.55, T_LAND)),
           padpos[2] + (landpos[2] - padpos[2]) * u + 4 * 5.0 * u * (1 - u) + 1.5 * np.sin(np.pi * u)]
inair = ((T >= T_LAUNCH) & (T < T_LAND))[:, None]
p_zoe = np.where(inair, fl, p_zoe)
s_zoe2 = np.minimum(LAND_S + np.where(T >= T_ZOE_GO, 5.0 * (T - T_ZOE_GO), 0), S_END)
after = (T >= T_LAND)[:, None]
p_zoe = np.where(after, path_pos(s_zoe2, 0.55), p_zoe)
T_ZOE_TOP = float(T[np.argmax(s_zoe2 >= S_END)])

# smooth corners (xy only), keep z
p_max[:, :2] = gsmooth(p_max[:, :2], 5)
p_zoe_xy = gsmooth(p_zoe[:, :2], 3)
p_zoe[:, :2] = np.where(inair, p_zoe[:, :2], p_zoe_xy)

# jumps over the gap and the spinner
def t_at(s_arr, sv): return float(T[np.argmax(s_arr >= sv)])
JUMPS = []
for nm, sarr, parr in (('max', s_max, p_max), ('zoe', None, p_zoe)):
    if nm == 'max':
        tg = t_at(s_max, GAP[0] - 1.3); JUMPS.append((nm, 'gap', tg, tg + 0.8)); parr[:, 2] = jump_arc(parr[:, 2], tg, tg + 0.8, 1.3)
        ts = t_at(s_max, SPIN_S - 1.5); JUMPS.append((nm, 'spin', ts, ts + 0.6)); parr[:, 2] = jump_arc(parr[:, 2], ts, ts + 0.6, 1.25)
    else:
        tg = t_at(s_zoe, GAP[0] - 1.3); JUMPS.append((nm, 'gap', tg, tg + 0.8)); parr[:, 2] = jump_arc(parr[:, 2], tg, tg + 0.8, 1.3)
        ts = t_at(s_zoe2, SPIN_S - 1.5); JUMPS.append((nm, 'spin', ts, ts + 0.6)); parr[:, 2] = jump_arc(parr[:, 2], ts, ts + 0.6, 1.25)
print('jumps', JUMPS, 'max top', T_MAX_TOP, 'zoe top', T_ZOE_TOP, 'pad', T_ZOE_PADSTEP, T_LAUNCH, T_LAND)

# tower top: walk to the door, then jump through together
T_JUMPIN = 32.55; T_GONE = 32.95; T_BACK = 35.3
def top_walk(p, t_top, dst, t_arrive):
    m = T >= t_top
    a = p[np.argmax(m)].copy()
    w = smooth(ramp(T, t_top, t_arrive))
    q = p.copy()
    q[m, 0] = a[0] + (dst[0] - a[0]) * w[m]; q[m, 1] = a[1] + (dst[1] - a[1]) * w[m]
    q[m, 2] = np.maximum(a[2] + (TOWER_TOP - a[2]) * smooth(ramp(T[m], t_top, t_top + 0.3)), 0)
    return q
p_max = top_walk(p_max, T_MAX_TOP, (0.6, -1.6), T_MAX_TOP + 1.0)
p_zoe = top_walk(p_zoe, T_ZOE_TOP, (-0.6, -1.6), T_ZOE_TOP + 1.0)
for p in (p_max, p_zoe):
    m = (T >= T_JUMPIN) & (T <= T_GONE); uu = (T[m] - T_JUMPIN) / (T_GONE - T_JUMPIN)
    p[m, 1] = -1.6 + (DOOR[1] + 0.2 + 1.6) * smooth(uu); p[m, 2] = TOWER_TOP + 4 * 0.9 * uu * (1 - uu)
# back on the rim of the box
RIM_MAX = np.array([0.8, BW + WT / 2, RIM]); RIM_ZOE = np.array([-0.9, BW + WT / 2, RIM])
p_max[T >= T_BACK] = RIM_MAX; p_zoe[T >= T_BACK] = RIM_ZOE
vis = np.ones(NF)
vis = np.where((T >= T_GONE - 0.12) & (T < T_BACK), 0, vis)
vis = np.where((T >= T_GONE - 0.12) & (T < T_GONE), 1 - ramp(T, T_GONE - 0.12, T_GONE), vis)
pop = ramp(T, T_BACK, T_BACK + 0.25)
vis = np.where(T >= T_BACK, np.minimum(1.0, pop * 1.15 - 0.15 * np.sin(np.pi * pop)), vis)
vis = np.where(T >= T_BACK, np.clip(np.sin(np.pi / 2 * pop) * (1 + 0.25 * np.sin(np.pi * pop)), 0, 1.25), vis)

def tangent_yaw(p, fixed):
    v = np.gradient(p[:, :2], axis=0) * FPS
    sp = np.linalg.norm(v, axis=1)
    yaw = np.zeros(NF); cur = 0.0
    for f in range(NF):
        if sp[f] > 0.8: cur = math.atan2(v[f, 1], v[f, 0])
        yaw[f] = cur
    yaw = np.unwrap(yaw)
    for (t0, t1, deg) in fixed:   # overrides with eased blend
        w = smooth(ramp(T, t0, t0 + 0.3)) * (1 - smooth(ramp(T, t1, t1 + 0.3)))
        tgt = math.radians(deg); tgt = tgt + 2 * math.pi * np.round((yaw - tgt) / (2 * math.pi))
        yaw = yaw * (1 - w) + tgt * w
    return gsmooth(yaw[:, None], 1.5)[:, 0]

# start facing along the path (+y on side 0); door facing +y; rim faces -y, then the giant (+y)
YAW_MAX = tangent_yaw(p_max, [(0, 3.4, 90), (T_MAX_TOP + 0.9, 30.75, 90), (30.75, 31.9, 5), (31.9, T_JUMPIN, 90),
                              (T_BACK - 0.3, 36.2, -90), (36.2, 41.0, 90), (41.0, 99, -90)])
YAW_ZOE = tangent_yaw(p_zoe, [(0, 3.5, 90), (T_LAUNCH, T_LAND, 160), (T_LAND, T_ZOE_GO - 0.2, 205),
                              (T_ZOE_TOP + 0.9, 31.55, 90), (31.55, 32.3, 20), (32.3, T_JUMPIN, 90),
                              (T_BACK - 0.3, 36.35, -90), (36.35, 41.15, 90), (41.15, 99, -90)])

def head_of(p): return lambda f: np.array([p[f, 0], p[f, 1], p[f, 2] + 2.1])
GIANT_HEAD = np.array([0.0, 41.0, 46.0])
MAX_LOOK = [(0, head_of(p_zoe)), (1.4, (0, 0, 22)), (3.0, None), (13.5, head_of(p_zoe)), (15.2, None),
            (19.3, tuple(SPIN)), (21.0, None), (T_MAX_TOP + 0.6, (0, DOOR[1], TOWER_TOP + 5)), (30.6, (2.9, -1.4, TOWER_TOP + 1.6)),
            (31.6, head_of(p_zoe)), (32.4, None), (T_BACK, (0, 8, 24)), (36.2, tuple(GIANT_HEAD)), (38.4, head_of(p_zoe)),
            (39.0, tuple(GIANT_HEAD)), (40.4, (0, 25, 40)), (41.1, (-0.6, 14.0, 32.6))]
ZOE_LOOK = [(0, head_of(p_max)), (1.6, (0, 0, 22)), (3.1, None), (12.0, tuple(PAD)), (13.0, None), (T_LAND + 0.1, head_of(p_max)),
            (T_ZOE_GO, None), (T_ZOE_TOP + 0.6, (0, DOOR[1], TOWER_TOP + 5)), (31.5, head_of(p_max)), (32.4, None),
            (T_BACK, (0, 8, 24)), (36.35, tuple(GIANT_HEAD)), (38.6, head_of(p_max)), (39.2, tuple(GIANT_HEAD)), (40.4, (0, 25, 40)), (41.25, (-0.6, 14.0, 32.6))]
def air_ex(nm):
    return [('air', a, b) for (n, k_, a, b) in JUMPS if n == nm]
MAX_EX = [('determined', 0.6, 3.2)] + air_ex('max') + [('armsup', 13.8, 14.7), ('surprise', 19.4, 20.4),
          ('surprise', 30.8, 31.7), ('air', T_JUMPIN, T_GONE), ('whoa', 36.3, 37.6), ('whoa', 40.0, 41.6), ('surprise', 42.0, 45)]
ZOE_EX = [('determined', 0.8, 3.3)] + air_ex('zoe') + [('air', T_LAUNCH, T_LAND), ('wave', 16.9, 18.4), ('wave', 20.7, 21.3),
          ('determined', 31.6, 32.5), ('air', T_JUMPIN, T_GONE), ('whoa', 36.4, 37.7), ('whoa', 40.1, 41.7), ('surprise', 42.0, 45)]

def perform7(ch, pos, yaw, look_keys, extras, spk, seed, scale_arr=None, size=1.0):
    spd = np.linalg.norm(np.gradient(pos[:, :2], axis=0) * FPS, axis=1)
    ph = np.cumsum(spd / FPS) / 1.25 * math.pi
    run = smooth((spd - 2.2) / 1.5)
    amp = np.radians(np.clip(spd / 1.6, 0, 1) * 30 + run * 24)
    bob = np.abs(np.sin(ph)) * (0.05 + 0.08 * run) * np.clip(spd / 1.0, 0, 1)
    breath = 0.012 * np.sin(T * 2 * math.pi / 3.2 + seed)
    lean = np.radians(4 + 14 * run) * np.clip(spd / 1.5, 0, 1)
    legL = -amp * np.sin(ph); legR = amp * np.sin(ph)
    armL = amp * 0.9 * np.sin(ph); armR = -amp * 0.9 * np.sin(ph)
    armLx = np.full(NF, 0.04); armRx = np.full(NF, -0.04)
    sway = 0.03 * np.sin(T * 1.3 + seed); armL += sway; armR -= sway
    hipz = np.full(NF, 0.9) + breath
    brow = np.zeros(NF); browtilt = np.zeros(NF)
    for ex in extras:
        kind, t0, t1 = ex[0], ex[1], ex[2]
        w = smooth((T - t0) / 0.12) * (1 - smooth((T - t1 + 0.12) / 0.12)) if kind == 'air' else \
            smooth((T - t0) / 0.25) * (1 - smooth((T - t1 + 0.25) / 0.25))
        if kind == 'air':
            legL = legL * (1 - w) + np.radians(-55) * w; legR = legR * (1 - w) + np.radians(25) * w
            armL = armL * (1 - w) + np.radians(-150) * w; armR = armR * (1 - w) + np.radians(-150) * w
            armLx = armLx * (1 - w) + 0.35 * w; armRx = armRx * (1 - w) - 0.35 * w
            lean = lean * (1 - w) + np.radians(8) * w
        if kind == 'armsup':
            armL = armL * (1 - w) + np.radians(-165 + 14 * np.sin(T * 16)) * w
            armR = armR * (1 - w) + np.radians(-165 - 14 * np.sin(T * 16 + 1)) * w
            armLx = armLx * (1 - w) + 0.25 * w; armRx = armRx * (1 - w) - 0.25 * w; browtilt += np.radians(14) * w
        if kind == 'wave':
            armR = armR * (1 - w) + np.radians(-150 + 25 * np.sin(T * 13)) * w; armRx = armRx * (1 - w) - 0.3 * w
        if kind == 'whoa':
            armL = armL * (1 - w) + np.radians(-60) * w; armR = armR * (1 - w) + np.radians(-60) * w
            armLx = armLx * (1 - w) + 0.6 * w; armRx = armRx * (1 - w) - 0.6 * w; brow += 0.06 * w
        if kind == 'surprise': brow += 0.07 * w
        if kind == 'determined': browtilt += np.radians(14) * w
    hy = np.zeros(NF); hp = np.zeros(NF)
    dy_ = np.zeros(NF); dp_ = np.zeros(NF)
    for i in range(len(look_keys)):
        t0, target = look_keys[i]; t1 = look_keys[i + 1][0] if i + 1 < len(look_keys) else 1e9
        if target is None: continue
        for f in np.where((T >= t0) & (T < t1))[0]:
            tg = target(f) if callable(target) else np.array(target)
            d = tg - np.array([pos[f, 0], pos[f, 1], pos[f, 2] + 2.1 * size])
            a = math.atan2(d[1], d[0]) - yaw[f]; a = (a + math.pi) % (2 * math.pi) - math.pi
            dy_[f] = np.clip(a, -1.0, 1.0)
            dp_[f] = np.clip(-math.atan2(d[2], math.hypot(d[0], d[1])), -0.6, 0.8)
    sm = np.zeros(2); vel_ = np.zeros(2)
    for f in range(NF):
        k = 70.0; c = 2 * math.sqrt(k)
        acc = k * (np.array([dy_[f], dp_[f]]) - sm) - c * vel_; vel_ += acc / FPS; sm += vel_ / FPS
        hy[f], hp[f] = sm
    tw = hy * 0.3; hy = hy * 0.7
    mouth = np.zeros(NF)
    for k_, L in TL.items():
        if L['spk'] != spk: continue
        env = np.array(L['env96'])
        for f in range(NF):
            tt = TOUT[f] - L['start']
            if 0 <= tt < L['dur']:
                i = int(tt * 96); seg = env[max(0, i - 2):i + 3]; mouth[f] = seg.max() if len(seg) else 0
    hp += 0.06 * np.sin(T * 10) * smooth(mouth * 3)
    eyez = np.ones(NF); r2 = random.Random(seed); tb = r2.uniform(0.8, 2.5)
    while tb < DUR:
        d = np.abs(T - tb); m = d < 0.09; eyez[m] = np.minimum(eyez[m], 0.1 + d[m] / 0.09 * 0.9); tb += r2.uniform(2.2, 4.8)
    bake_vec(ch.root, 'location', np.c_[pos[:, :2], pos[:, 2] + bob * size])
    bake(ch.root, 'rotation_euler', 2, yaw)
    if scale_arr is not None: bake_vec(ch.root, 'scale', np.c_[scale_arr, scale_arr, scale_arr] * size)
    elif size != 1.0: ch.root.scale = (size, size, size)
    bake(ch.hip, 'location', 2, hipz); bake(ch.hip, 'rotation_euler', 1, lean); bake(ch.hip, 'rotation_euler', 2, tw)
    bake(ch.legs[0], 'rotation_euler', 1, legL); bake(ch.legs[1], 'rotation_euler', 1, legR)
    bake(ch.arms[0], 'rotation_euler', 1, armL); bake(ch.arms[0], 'rotation_euler', 0, -armLx)
    bake(ch.arms[1], 'rotation_euler', 1, armR); bake(ch.arms[1], 'rotation_euler', 0, -armRx)
    bake(ch.neck, 'rotation_euler', 2, hy); bake(ch.neck, 'rotation_euler', 1, hp)
    mo = np.clip(mouth, 0, 1)
    bake(ch.mouth, 'scale', 2, 1 + 4.0 * mo); bake(ch.mouth, 'scale', 1, 1 - 0.25 * mo)
    for e in ch.eyes: bake(e, 'scale', 2, eyez)
    for j, b in enumerate(ch.brows):
        bake(b, 'location', 2, ch.hc[2] + 0.21 + brow); bake(b, 'rotation_euler', 0, browtilt * (1 if j == 0 else -1))

perform7(mx, p_max, YAW_MAX, MAX_LOOK, MAX_EX, 'M', 3, vis)
perform7(zo, p_zoe, YAW_ZOE, ZOE_LOOK, ZOE_EX, 'Z', 8, vis)
# pad squash when Zoe launches
padsq = 1 - 0.5 * np.exp(-np.clip(T - T_LAUNCH, 0, None) * 8) * (T >= T_LAUNCH)
bake(pad, 'scale', 2, padsq)

# ---------------------------------------------------------------- the giant
GS = 26.0
GROOT = np.array([0.0, 50.0, FLOOR])
gpos = np.tile(GROOT, (NF, 1)); gyaw = np.full(NF, math.radians(-90))
G_LOOK = [(0, (0, 0, 20)), (35.6, head_of(p_max)), (38.3, head_of(p_zoe)), (39.4, (0, 22.75, 31))]
perform7(gi, gpos, gyaw, G_LOOK, [('surprise', 36.2, 38.4), ('determined', 39.6, 45)], 'G', 21, None, GS)
# lean forward over the box as the lights come on, idle sway
glean = np.radians(3 + 8 * smooth(ramp(T, 34.6, 36.4)) + 3 * smooth(ramp(T, 39.6, 41.0)))
bake(gi.hip, 'rotation_euler', 1, glean + 0.01 * np.sin(T * 1.1))
# reaching arm: damped track toward a target that sweeps in over the kids
reach = empty('reach_tgt', (0, 25.5, 37.5))
wr_ = smooth(ramp(T, 39.8, 41.6))
bake_vec(reach, 'location', np.c_[-9.5 - 3.5 * (1 - wr_), 24.5 + 9.0 * (1 - wr_), 29.5 + 13.0 * (1 - wr_)])  # v7.1: left of his face, low by the kids
con = gi.arms[1].constraints.new('DAMPED_TRACK'); con.target = reach; con.track_axis = 'TRACK_NEGATIVE_Z'
for t_, v_ in ((0, 0.0), (39.7, 0.0), (40.9, 1.0), (DUR, 1.0)):
    con.influence = v_; con.keyframe_insert('influence', frame=timemap.frame_of(t_) + 1)

# ---------------------------------------------------------------- hook: flying lava cubes
LAVA_BLOBS = []
for k in range(26):
    r = random.Random(300 + k)
    t0 = r.uniform(-0.4, 2.6); dur = r.uniform(1.2, 2.0)
    ang = r.uniform(0, 2 * math.pi); rad = r.uniform(9, 19)
    x0, y0 = rad * math.cos(ang), rad * math.sin(ang)
    vx, vy = r.uniform(-3, 3), r.uniform(-3, 3); h = r.uniform(5, 12)
    sz = r.uniform(0.35, 0.8)
    b = box('blob', (sz, sz, sz), (x0, y0, -1.5), M['ember'], bevel=0.05)
    uu = (T - t0) / dur; act = (uu >= 0) & (uu <= 1)
    z = np.where(act, -1.5 + 4 * h * uu * (1 - uu), -3.0)
    bake_vec(b, 'location', np.c_[x0 + vx * np.clip(uu, 0, 1) * dur, y0 + vy * np.clip(uu, 0, 1) * dur, z])
    bake_vec(b, 'rotation_euler', np.c_[T * r.uniform(2, 6), T * r.uniform(2, 6), T])
    LAVA_BLOBS.append((t0, x0, y0))
# a lava cube pops up again every so often during the climb
for k in range(16):
    r = random.Random(700 + k)
    t0 = r.uniform(4, 32); dur = r.uniform(1.0, 1.6)
    ang = r.uniform(0, 2 * math.pi); rad = r.uniform(9, 19); x0, y0 = rad * math.cos(ang), rad * math.sin(ang)
    h = r.uniform(4, 8); sz = r.uniform(0.3, 0.6)
    b = box('blob', (sz, sz, sz), (x0, y0, 0), M['ember'], bevel=0.05)
    uu = (T - t0) / dur; act = (uu >= 0) & (uu <= 1)
    z = np.where(act, LAVA + 4 * h * uu * (1 - uu), LAVA - 2)
    bake_vec(b, 'location', np.c_[np.full(NF, x0), np.full(NF, y0), z])
    bake_vec(b, 'rotation_euler', np.c_[T * 4, T * 3, T])
# embers rising from the lava
for k in range(150):
    r = random.Random(900 + k)
    x0 = r.uniform(-20, 20); y0 = r.uniform(-20, 20)
    if abs(x0) < 7.5 and abs(y0) < 7.5: x0 = math.copysign(8 + abs(x0), x0)
    per = r.uniform(4, 7); off = r.uniform(0, per); tt = (T + off) % per
    z = LAVA + tt * 2.6
    s = r.uniform(0.04, 0.08)
    e = box('ember', (s, s, s), (x0, y0, 0), M['ember'], bevel=0)
    bake_vec(e, 'location', np.c_[x0 + 0.5 * np.sin(T * r.uniform(0.6, 1.4) + k), y0 + 0.5 * np.cos(T * r.uniform(0.6, 1.4) + k), z])
    sc_ = np.clip(1.2 - tt / per, 0, 1); bake_vec(e, 'scale', np.c_[sc_, sc_, sc_])

# ---------------------------------------------------------------- lights
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 2.6; sun.color = (0.70, 0.85, 1.0); sun.angle = math.radians(4)
so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(40), math.radians(-12), math.radians(150))
sc.collection.objects.link(so)
up = bpy.data.lights.new('lavaup', 'AREA'); up.energy = 9000; up.color = (1.0, 0.42, 0.12); up.shape = 'RECTANGLE'
up.size = 40; up.size_y = 40
uo = bpy.data.objects.new('lavaup', up); uo.rotation_euler = (math.pi, 0, 0); sc.collection.objects.link(uo)
bake_vec(uo, 'location', np.c_[np.zeros(NF), np.zeros(NF), LAVA + 1.2])
rim = bpy.data.lights.new('rim', 'AREA'); rim.energy = 2500; rim.color = (0.4, 0.8, 1.0); rim.size = 14
ro = bpy.data.objects.new('rim', rim); ro.location = (-8, 14, 40); ro.rotation_euler = (math.radians(-35), 0, math.radians(20))
sc.collection.objects.link(ro)
lamp = bpy.data.lights.new('roomlamp', 'AREA'); lamp.color = (1.0, 0.88, 0.72); lamp.size = 60
lo = bpy.data.objects.new('roomlamp', lamp); lo.location = (10, 20, 120); sc.collection.objects.link(lo)
bake(lamp, 'energy', 0, 2.5e5 * LAMP_ON + 1.0)
moon = bpy.data.lights.new('winlight', 'AREA'); moon.color = (0.6, 0.75, 1.0); moon.size = 40
mo_ = bpy.data.objects.new('winlight', moon); mo_.location = (-48, 105, FLOOR + 60); mo_.rotation_euler = (math.radians(90), 0, 0)
sc.collection.objects.link(mo_)
bake(moon, 'energy', 0, 8.0e4 * LAMP_ON + 1.0)
# world: dark game sky
wr.color_ramp.elements[0].color = (0.06, 0.03, 0.02, 1); wr.color_ramp.elements[1].color = (0.005, 0.02, 0.035, 1)

# room and giant stay hidden (dark void) until the lights come on
ROOM_NAMES = ('ceiling', 'roomfloor', 'backwall', 'sidewallL', 'sidewallR', 'frontwall', 'window', 'winframe_h', 'winframe_v', 'toy', 'desk', 'monitor', 'screen')
f_on = timemap.frame_of(33.45) + 1
for ob in list(bpy.data.objects):
    nm = ob.name.split('.')[0]
    if ob.type == 'MESH' and (nm in ROOM_NAMES or nm.startswith('Giant')):
        ob.hide_render = True; ob.keyframe_insert('hide_render', frame=1)
        ob.hide_render = True; ob.keyframe_insert('hide_render', frame=f_on - 1)
        ob.hide_render = False; ob.keyframe_insert('hide_render', frame=f_on)
# ---------------------------------------------------------------- export for camera / vfx / audio
np.savez('/home/user/render/v7_paths.npz', max=p_max, zoe=p_zoe, lava=LAVA, vis=vis, T=T)
json.dump({'jumps': JUMPS, 'pad': [T_ZOE_PADSTEP, T_LAUNCH, T_LAND], 'max_top': T_MAX_TOP, 'zoe_top': T_ZOE_TOP,
           'jumpin': T_JUMPIN, 'gone': T_GONE, 'back': T_BACK, 'lamp': 33.45, 'reach': 39.7,
           'spin': list(map(float, SPIN)), 'pad_pos': list(map(float, PAD)), 'blobs': LAVA_BLOBS},
          open('/home/user/audio7/events.json', 'w'), indent=1)
print('built v7 world + chars')
