# v7 one-take camera; runs after scene7_main.py in the same namespace
from mathutils import Matrix, Euler, Vector

def spring(a, k=60.0):
    a = np.asarray(a, dtype=float); one = a.ndim == 1
    if one: a = a[:, None]
    out = np.zeros_like(a); x = a[0].copy(); v = np.zeros(a.shape[1]); c = 2 * math.sqrt(k)
    for f in range(len(a)):
        for _ in range(4):
            acc = k * (a[f] - x) - c * v; v += acc / (FPS * 4); x += v / (FPS * 4)
        out[f] = x
    return out[:, 0] if one else out

def H_(p): return p + np.array([0, 0, 1.7])
hm = H_(p_max); hz = H_(p_zoe)

# ---- follow target: mostly Max, Zoe when she is the action
wz = np.zeros(NF)
for (a, b) in ((12.4, 15.0), (16.9, 18.4), (20.6, 23.1), (28.0, 29.0)):
    wz = np.maximum(wz, smooth(ramp(T, a - 0.5, a)) * (1 - smooth(ramp(T, b, b + 0.6))))
wmid = smooth(ramp(T, 29.0, 30.0))
tgt = hm * (1 - wz[:, None]) + hz * wz[:, None]
tgt = tgt * (1 - wmid[:, None]) + ((hm + hz) / 2) * wmid[:, None]
# both kids in frame when they are close together
dist = np.linalg.norm(hm - hz, axis=1)
wclose = (1 - smooth(ramp(dist, 3.0, 6.0))) * (1 - wmid)
tgt = tgt * (1 - 0.5 * wclose[:, None]) + ((hm + hz) / 2) * (0.5 * wclose[:, None])
tgt = gsmooth(tgt, 2.0)

A_KEYS = [(3.0, 32), (5.5, 34), (8.2, -22), (10.2, 28), (12.2, -12), (13.6, -4), (15.2, 12), (18.0, 22), (19.6, 32),
          (21.6, -18), (23.4, 28), (25.3, 10), (27.6, 30), (29.0, 18), (31.0, 5), (33.0, 0)]
R_KEYS = [(3.0, 7.0), (12.0, 7.5), (13.2, 10.0), (14.8, 9.0), (15.6, 13.0), (17.6, 13.5), (18.9, 12.5), (19.8, 7.5), (25.0, 7.5),
          (25.8, 12.5), (27.6, 12.5), (28.4, 7.5), (33.0, 7.0)]
H_KEYS = [(3.0, 1.2), (8.0, 2.4), (10.0, 1.4), (12.0, 0.8), (13.4, 3.0), (15.6, 8.0), (17.6, 8.5), (18.9, 7.0), (19.8, 1.8),
          (21.0, 2.8), (23.0, 1.2), (25.8, 7.0), (27.6, 6.5), (28.4, 2.2), (33.0, 2.5)]
L_KEYS = [(3.0, 24), (8.0, 28), (12.0, 26), (15.6, 22), (17.6, 22), (18.9, 22), (19.8, 30), (25.8, 24), (27.6, 24), (28.4, 28), (33.0, 26)]
A_ = np.radians(track(A_KEYS, T) + 6 * np.sin(T * 0.9)); R_ = track(R_KEYS, T); Hh = track(H_KEYS, T)
th = np.arctan2(tgt[:, 1], tgt[:, 0]); th = np.unwrap(th)
rad = np.hypot(tgt[:, 0], tgt[:, 1]) + R_
fpos = np.c_[rad * np.cos(th + A_), rad * np.sin(th + A_), tgt[:, 2] + Hh]
faim = tgt + np.array([0, 0, -0.5])
flens = track(L_KEYS, T)

# ---- explicit keys for the hook and the twist: (t, pos, aim, lens)
HOOK = [(0.0, (1.6, -6.2, 27.2), (0, 0.6, 26.6), 22), (0.65, (5.5, -13.0, 30.5), (0, 0, 24.5), 20),
        (1.35, (17.5, -9.0, 22.0), (0, 0, 13.0), 17), (2.15, (15.5, 4.5, 9.0), (4.5, -2.0, 3.5), 19),
        (2.8, (12.5, -2.0, 3.0), (5.2, -4.0, 1.9), 23), (3.4, (12.2, -0.5, 2.0), (5.0, -3.3, 1.9), 24)]
TWIST = [(32.3, (4.2, -9.0, 27.0), (0.0, -0.2, 25.6), 26), (33.2, (3.2, -10.5, 29.5), (0, 0.5, 26.0), 24),
         (34.3, (2.0, -17.0, 37.0), (0, 4.0, 29.0), 21), (35.4, (0.5, -40.0, 45.5), (0, 14.0, 31.0), 21),
         (36.7, (-7.0, -54.0, 48.0), (0, 16.0, 33.0), 23), (38.1, (-5.0, -20.0, 40.0), (-0.5, 22.7, 33.0), 28),
         (39.6, (-2.2, 3.0, 34.0), (-0.3, 24.0, 36.0), 24), (41.0, (-1.4, 7.0, 32.6), (-0.1, 28.0, 38.5), 20),
         (42.8, (-0.9, 9.0, 32.0), (0.0, 30.0, 40.0), 18), (DUR, (-0.6, 10.2, 31.8), (0.0, 30.0, 40.5), 17)]
def keyed(K):
    pos = catmull([(k[0], k[1]) for k in K], T); aim = catmull([(k[0], k[2]) for k in K], T)
    lens = track([(k[0], k[3]) for k in K], T); return pos, aim, lens
hp_, ha_, hl_ = keyed(HOOK); tp_, ta_, tl_ = keyed(TWIST)
wh = 1 - smooth(ramp(T, 2.9, 3.7)); wt = smooth(ramp(T, 31.9, 32.7))
campos = fpos * (1 - wh[:, None]) + hp_ * wh[:, None]; campos = campos * (1 - wt[:, None]) + tp_ * wt[:, None]
aim = faim * (1 - wh[:, None]) + ha_ * wh[:, None]; aim = aim * (1 - wt[:, None]) + ta_ * wt[:, None]
lens = flens * (1 - wh) + hl_ * wh; lens = lens * (1 - wt) + tl_ * wt
# light smoothing on the follow part only (keys are already smooth)
fol = (1 - wh) * (1 - wt)
campos = campos * (1 - fol[:, None]) + gsmooth(campos, 3.0) * fol[:, None]
aim = aim * (1 - fol[:, None]) + gsmooth(aim, 2.0) * fol[:, None]
# keep the camera out of the lava and inside the box during the climb
campos[:, 2] = np.maximum(campos[:, 2], LAVA + 1.2)
inbox = T < 33.0
campos[inbox, 0] = np.clip(campos[inbox, 0], -BW + 1.0, BW - 1.0); campos[inbox, 1] = np.clip(campos[inbox, 1], -BW + 1.0, BW - 1.0)
# dutch roll on jumps and the reveal
ROLL = [(0, 0), (0.6, -8), (1.4, 6), (2.4, -4), (3.2, 0), (8.8, 0), (9.3, -7), (10.0, 0), (13.4, 0), (14.0, 9), (14.8, 0),
        (22.2, 0), (22.7, -6), (23.6, 5), (24.4, 0), (32.4, 0), (33.0, -6), (34.0, 0), (39.8, 0), (40.6, 4), (42.0, 0)]
roll = np.radians(track(ROLL, T))

cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
sc.camera = cam
cam_d.sensor_fit = 'AUTO'; cam_d.sensor_width = 36; cam_d.clip_start = 0.05; cam_d.clip_end = 600
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.8; cam_d.dof.aperture_blades = 6
rot = np.zeros((NF, 3)); prev = None
for f in range(NF):
    d = Vector(aim[f]) - Vector(campos[f])
    q = d.to_track_quat('-Z', 'Y')
    q = q @ Euler((0, 0, roll[f])).to_quaternion()
    e = q.to_euler('XYZ', prev) if prev is not None else q.to_euler('XYZ')
    rot[f] = e; prev = e
bake_vec(cam, 'location', campos)
bake_vec(cam, 'rotation_euler', rot)
bake(cam_d, 'lens', 0, lens)
fd = spring(np.linalg.norm(aim - campos, axis=1), 80.0)
bake(cam_d, 'dof.focus_distance', 0, fd)
np.savez('/home/user/render/v7_cam.npz', pos=campos, aim=aim, lens=lens)
print('camera7 baked')
