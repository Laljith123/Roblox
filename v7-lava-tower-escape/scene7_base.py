# v7 "30 Seconds To Escape": one-take Roblox-style short
import bpy, bmesh, math, random, json, sys
import numpy as np
from mathutils import Vector
from bpy_extras import anim_utils
sys.path.insert(0, '/home/user/scripts')
import timemap
FPS = 24
DUR = timemap.SEND
NF = timemap.NF
T = timemap.TS
TOUT = np.arange(NF) / FPS
TL = json.load(open('/home/user/audio7/timeline.json'))
# ---------------------------------------------------------------- helpers
def smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def track(keys, t):
    """keys: list of (time, value or tuple); smoothstep between keys, hold outside"""
    t = np.asarray(t, dtype=float)
    vals = [np.atleast_1d(np.array(v, dtype=float)) for _, v in keys]
    times = [k[0] for k in keys]
    out = np.zeros((len(t), len(vals[0])))
    out[:] = vals[0]
    for i in range(len(keys) - 1):
        t0, t1 = times[i], times[i + 1]
        m = (t >= t0)
        s = smooth((t - t0) / max(t1 - t0, 1e-6))[:, None]
        out[m] = (vals[i] + (vals[i + 1] - vals[i]) * s)[m]
    return out if out.shape[1] > 1 else out[:, 0]

def catmull(keys, t):
    """Centripetal-ish Catmull-Rom through key positions with time params (continuous velocity)."""
    times = np.array([k[0] for k in keys]); P = np.array([k[1] for k in keys], dtype=float)
    out = np.zeros((len(t), P.shape[1]))
    for j, tt in enumerate(t):
        i = np.searchsorted(times, tt) - 1
        i = min(max(i, 0), len(times) - 2)
        t0, t1 = times[i], times[i + 1]
        u = np.clip((tt - t0) / (t1 - t0), 0, 1)
        p0 = P[i - 1] if i > 0 else 2 * P[i] - P[i + 1]
        p3 = P[i + 2] if i + 2 < len(P) else 2 * P[i + 1] - P[i]
        tm0 = times[i - 1] if i > 0 else t0 - (t1 - t0)
        tm3 = times[i + 2] if i + 2 < len(times) else t1 + (t1 - t0)
        m1 = (P[i + 1] - p0) / (t1 - tm0) * (t1 - t0)
        m2 = (p3 - P[i]) / (tm3 - t0) * (t1 - t0)
        u2, u3 = u * u, u * u * u
        out[j] = (2*u3-3*u2+1)*P[i] + (u3-2*u2+u)*m1 + (-2*u3+3*u2)*P[i+1] + (u3-u2)*m2
    return out

def bake(idblock, path, index, values):
    """write per-frame values (len NF) into an fcurve, linear"""
    try:
        idblock.keyframe_insert(path, index=index, frame=1)
    except TypeError:
        idblock.keyframe_insert(path, frame=1); index = 0
    ad = idblock.animation_data
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    fc = cb.fcurves.find(path, index=index)
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(values))
    co = np.empty(2 * len(values)); co[0::2] = np.arange(1, len(values) + 1); co[1::2] = values
    fc.keyframe_points.foreach_set('co', co)
    fc.keyframe_points.foreach_set('interpolation', [1] * len(values))  # LINEAR
    fc.update()

def bake_vec(obj, path, arr):
    arr = np.asarray(arr)
    for k in range(arr.shape[1]):
        bake(obj, path, k, arr[:, k])

def mat(name, color, rough=0.6, emit=None, estr=0.0, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit is not None:
        p.inputs['Emission Color'].default_value = (*emit, 1)
        p.inputs['Emission Strength'].default_value = estr
    return m

_meshcache = {}
def box_mesh(sx, sy, sz):
    key = (round(sx, 3), round(sy, 3), round(sz, 3))
    if key in _meshcache: return _meshcache[key]
    me = bpy.data.meshes.new('box')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    bm.to_mesh(me); bm.free()
    _meshcache[key] = me
    return me

COL = bpy.data.collections.get('Collection') or bpy.context.scene.collection
def box(name, size, loc, material, parent=None, bevel=0.03, rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, box_mesh(*size))
    ob.location = loc; ob.rotation_euler = rot
    ob.data.materials.clear() if False else None
    ob.material_slots  # noqa
    if not ob.data.materials: ob.data.materials.append(material)
    ob.active_material = material
    ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = material
    if bevel:
        b = ob.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'NONE'
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); e.location = loc
    bpy.context.scene.collection.objects.link(e)
    if parent: e.parent = parent
    return e

# ---------------------------------------------------------------- reset scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF

# ---------------------------------------------------------------- materials
M = dict(
    skin=mat('skin', (0.86, 0.78, 0.66), 0.55),
    black=mat('black', (0.01, 0.01, 0.012), 0.3),
    white=mat('white', (1, 1, 1), 0.3, (1, 1, 1), 1.5),
    mouth=mat('mouth', (0.06, 0.02, 0.02), 0.4),
    rex_shirt=mat('rex_shirt', (0.75, 0.12, 0.06), 0.65),
    rex_pants=mat('rex_pants', (0.10, 0.16, 0.35), 0.7),
    rex_hair=mat('rex_hair', (0.05, 0.04, 0.035), 0.6),
    rex_cap=mat('rex_cap', (0.95, 0.75, 0.10), 0.5),
    nova_shirt=mat('nova_shirt', (0.18, 0.62, 0.58), 0.65),
    nova_pants=mat('nova_pants', (0.16, 0.12, 0.10), 0.7),
    nova_hair=mat('nova_hair', (0.25, 0.14, 0.08), 0.6),
    nova_bow=mat('nova_bow', (0.95, 0.35, 0.55), 0.5),
    shoe=mat('shoe', (0.92, 0.92, 0.9), 0.5),
    rock=mat('rock', (0.055, 0.05, 0.05), 0.85),
    rock2=mat('rock2', (0.09, 0.075, 0.07), 0.8),
    rocktop=mat('rocktop', (0.24, 0.22, 0.21), 0.8),
    bridge=mat('bridge', (0.48, 0.38, 0.27), 0.75),
    bridge2=mat('bridge2', (0.40, 0.31, 0.22), 0.75),
    basalt=mat('basalt', (0.06, 0.07, 0.08), 0.6),
    teal=mat('teal', (0.1, 0.9, 0.85), 0.4, (0.1, 0.95, 0.85), 5.0),
    wood=mat('wood', (0.30, 0.18, 0.10), 0.8),
    board=mat('board', (0.07, 0.05, 0.04), 0.7),
    sign_red=mat('sign_red', (1, 0.1, 0.05), 0.4, (1.0, 0.12, 0.05), 14.0),
    sign2=mat('sign2', (1, 0.1, 0.05), 0.4, (1.0, 0.12, 0.05), 0.0),
    sign2_top=mat('sign2_top', (0.2, 0.9, 1), 0.4, (0.25, 0.9, 1.0), 0.0),
    ember=mat('ember', (1, 0.5, 0.1), 0.5, (1.0, 0.45, 0.08), 40.0),
    torch=mat('torch', (1, 0.6, 0.2), 0.5, (1.0, 0.55, 0.18), 25.0),
    flag=mat('flag', (0.5, 0.5, 0.5), 0.6, (0.1, 1.0, 0.3), 0.0),
    metal=mat('metal', (0.6, 0.6, 0.62), 0.35, None, 0, 0.9),
)

# lava: emission from animated 4D noise
lava = bpy.data.materials.new('lava'); lava.use_nodes = True
nt = lava.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial')
em = nt.nodes.new('ShaderNodeEmission')
tc = nt.nodes.new('ShaderNodeTexCoord')
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.12, 0.12, 0.12)
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6.0; nz.inputs['Roughness'].default_value = 0.6
cr = nt.nodes.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].position = 0.38; cr.color_ramp.elements[0].color = (0.05, 0.008, 0.002, 1)
cr.color_ramp.elements[1].position = 0.62; cr.color_ramp.elements[1].color = (1.0, 0.32, 0.04, 1)
e3 = cr.color_ramp.elements.new(0.75); e3.color = (1.0, 0.75, 0.25, 1)
mstr = nt.nodes.new('ShaderNodeMath'); mstr.operation = 'MULTIPLY_ADD'
mstr.inputs[1].default_value = 4.0; mstr.inputs[2].default_value = 0.15
nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
nt.links.new(cr.outputs['Color'], em.inputs['Color'])
nt.links.new(nz.outputs['Fac'], mstr.inputs[0])
nt.links.new(mstr.outputs[0], em.inputs['Strength'])
nt.links.new(em.outputs[0], o.inputs['Surface'])
nz.inputs['W'].default_value = 0.0
nz.inputs['W'].keyframe_insert('default_value', frame=1)
nz.inputs['W'].default_value = 6.0
nz.inputs['W'].keyframe_insert('default_value', frame=NF)

# ---------------------------------------------------------------- world
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']
grad_tc = w.node_tree.nodes.new('ShaderNodeTexCoord')
sep = w.node_tree.nodes.new('ShaderNodeSeparateXYZ')
wr = w.node_tree.nodes.new('ShaderNodeValToRGB')
wr.color_ramp.elements[0].position = 0.0; wr.color_ramp.elements[0].color = (0.10, 0.05, 0.03, 1)
wr.color_ramp.elements[1].position = 0.55; wr.color_ramp.elements[1].color = (0.008, 0.035, 0.05, 1)
w.node_tree.links.new(grad_tc.outputs['Generated'], sep.inputs[0])
w.node_tree.links.new(sep.outputs['Z'], wr.inputs['Fac'])
w.node_tree.links.new(wr.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 1.0

class Char:
    def __init__(s, name, shirt, pants, hair, style):
        s.name = name
        s.root = empty(name)
        s.hip = empty(name + '_hip', (0, 0, 0.9), s.root)
        box(name + '_torso', (0.48, 0.92, 0.9), (0, 0, 0.45), shirt, s.hip, bevel=0.04)
        s.legs, s.arms = [], []
        for side in (1, -1):
            lp = empty(name + '_legp', (0, side * 0.23, 0.9), s.root)
            box(name + '_leg', (0.44, 0.44, 0.86), (0, 0, -0.43), pants, lp, bevel=0.035)
            box(name + '_shoe', (0.5, 0.46, 0.16), (0.03, 0, -0.80), M['shoe'], lp, bevel=0.03)
            s.legs.append(lp)
            ap = empty(name + '_armp', (0, side * 0.68, 1.72 - 0.9), s.hip)
            box(name + '_arm', (0.42, 0.42, 0.86), (0, 0, -0.38), shirt if style == 'rex' else shirt, ap, bevel=0.035)
            box(name + '_hand', (0.40, 0.40, 0.2), (0, 0, -0.74), M['skin'], ap, bevel=0.03)
            s.arms.append(ap)
        s.neck = empty(name + '_neck', (0, 0, 0.92), s.hip)
        hc = (0, 0, 0.36)
        box(name + '_head', (0.74, 0.74, 0.70), hc, M['skin'], s.neck, bevel=0.06)
        fx = 0.375
        s.eyes = []
        for side in (1, -1):
            e = empty(name + '_eyep', (fx, side * 0.15, hc[2] + 0.06), s.neck)
            box(name + '_eye', (0.03, 0.13, 0.17), (0, 0, 0), M['black'], e, bevel=0.0)
            box(name + '_glint', (0.02, 0.045, 0.05), (0.012, -0.025, 0.04), M['white'], e, bevel=0.0)
            s.eyes.append(e)
        s.brows = []
        for side in (1, -1):
            b = empty(name + '_browp', (fx + 0.005, side * 0.15, hc[2] + 0.21), s.neck)
            box(name + '_brow', (0.03, 0.19, 0.045), (0, 0, 0), hair, b, bevel=0.0)
            s.brows.append(b)
        s.mouth = empty(name + '_mouthp', (fx, 0, hc[2] - 0.17), s.neck)
        box(name + '_mouth', (0.03, 0.17, 0.035), (0, 0, 0), M['mouth'], s.mouth, bevel=0.0)
        if style == 'rex':
            box(name + '_hair', (0.78, 0.78, 0.18), (-0.02, 0, hc[2] + 0.31), hair, s.neck, bevel=0.04)
            box(name + '_hairb', (0.2, 0.78, 0.45), (-0.30, 0, hc[2] + 0.12), hair, s.neck, bevel=0.04)
            box(name + '_cap', (0.80, 0.80, 0.16), (-0.02, 0, hc[2] + 0.44), M['rex_cap'], s.neck, bevel=0.04)
            box(name + '_brim', (0.32, 0.70, 0.06), (0.50, 0, hc[2] + 0.38), M['rex_cap'], s.neck, bevel=0.02)
        elif style == 'p3':
            box(name + '_hood', (0.80, 0.90, 0.86), (-0.07, 0, hc[2] + 0.06), hair, s.neck, bevel=0.07)
            box(name + '_hoodtop', (0.50, 0.90, 0.12), (0.12, 0, hc[2] + 0.42), hair, s.neck, bevel=0.04)
        elif style == 'giant':
            box(name + '_hair', (0.80, 0.80, 0.20), (-0.02, 0, hc[2] + 0.32), hair, s.neck, bevel=0.05)
            box(name + '_fringe', (0.14, 0.80, 0.12), (0.36, 0, hc[2] + 0.28), hair, s.neck, bevel=0.03)
            box(name + '_band', (0.16, 0.86, 0.10), (-0.02, 0, hc[2] + 0.45), M['headset'], s.neck, bevel=0.03)
            for side in (1, -1):
                box(name + '_cup', (0.30, 0.12, 0.34), (-0.02, side * 0.42, hc[2] + 0.02), M['headset'], s.neck, bevel=0.04)
                box(name + '_cupglow', (0.18, 0.02, 0.18), (-0.02, side * 0.485, hc[2] + 0.02), M['teal'], s.neck, bevel=0.0)
            box(name + '_mic', (0.30, 0.05, 0.05), (0.18, 0.44, hc[2] - 0.16), M['headset'], s.neck, bevel=0.0)
        else:
            box(name + '_hair', (0.80, 0.80, 0.18), (-0.02, 0, hc[2] + 0.33), hair, s.neck, bevel=0.04)
            box(name + '_fringe', (0.12, 0.80, 0.14), (0.36, 0, hc[2] + 0.27), hair, s.neck, bevel=0.03)
            box(name + '_hairb', (0.22, 0.82, 0.95), (-0.33, 0, hc[2] - 0.05), hair, s.neck, bevel=0.04)
            for side in (1, -1):
                box(name + '_hairs', (0.55, 0.1, 0.55), (-0.06, side * 0.40, hc[2] + 0.06), hair, s.neck, bevel=0.03)
            box(name + '_bow', (0.16, 0.36, 0.16), (-0.1, 0.30, hc[2] + 0.45), M['nova_bow'], s.neck, bevel=0.03)
        s.hc = hc
