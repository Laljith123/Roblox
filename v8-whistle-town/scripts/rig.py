# Per-frame state helpers: environment presets, camera, characters, giant.
import bpy, math
import numpy as np
from mathutils import Vector, Euler, Matrix

def O(n): return bpy.data.objects[n]

ENV = {
    # sky horizon, zenith, sun, moon, fog density, fog colour, fog height, night, stars, world strength
    'day':   dict(hor=(0.62, 0.70, 0.80), zen=(0.18, 0.36, 0.70), sun=4.5, moon=0.0, fog=0.0035, fcol=(0.60, 0.68, 0.78), fh=120, night=0.0, stars=0.0, ws=1.0),
    'dayhaze': dict(hor=(0.66, 0.72, 0.80), zen=(0.26, 0.42, 0.72), sun=4.0, moon=0.0, fog=0.006, fcol=(0.66, 0.72, 0.80), fh=600, night=0.0, stars=0.0, ws=1.0),
    'night': dict(hor=(0.025, 0.04, 0.085), zen=(0.004, 0.008, 0.025), sun=0.0, moon=1.1, fog=0.004, fcol=(0.03, 0.045, 0.09), fh=150, night=1.0, stars=1.0, ws=1.0),
    'nightclear': dict(hor=(0.03, 0.05, 0.10), zen=(0.004, 0.008, 0.03), sun=0.0, moon=1.4, fog=0.0011, fcol=(0.035, 0.05, 0.10), fh=900, night=1.0, stars=1.0, ws=1.0),
    'interior': dict(hor=(0.2, 0.15, 0.1), zen=(0.1, 0.08, 0.06), sun=0.0, moon=0.0, fog=0.0, fcol=(0.1, 0.08, 0.06), fh=100, night=1.0, stars=0.0, ws=0.3),
}

def set_env(name, **over):
    e = dict(ENV[name]); e.update(over)
    w = bpy.context.scene.world.node_tree.nodes
    rmp = w['skyramp'].color_ramp
    rmp.elements[0].color = (*e['hor'], 1); rmp.elements[1].color = (*e['zen'], 1)
    w['stars'].outputs[0].default_value = e['stars']
    w['Background'].inputs['Strength'].default_value = e['ws']
    O('sun').data.energy = e['sun']; O('moon').data.energy = e['moon']
    fg = bpy.data.node_groups['Fog'].nodes
    fg['fog_density'].outputs[0].default_value = e['fog']
    fg['fog_color'].outputs[0].default_value = (*e['fcol'], 1)
    fg['fog_height'].outputs[0].default_value = e['fh']
    bpy.data.node_groups['Night'].nodes['night'].outputs[0].default_value = e['night']
    for i in range(6):
        O(f'lamp_light{i}').data.energy = 400.0 * e['night']
    O('ps_light').data.energy = 0.0
    O('keylight').data.energy = 0.0
    return e

def look_at(cam_pos, target, roll=0.0):
    cam_pos = Vector(cam_pos); d = Vector(target) - cam_pos
    q = d.to_track_quat('-Z', 'Y')
    m = q.to_matrix().to_4x4()
    if roll: m = m @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    return m.to_euler()

def set_cam(pos, target, lens=35, fstop=8.0, focus=None, roll=0.0, shake=(0, 0, 0)):
    c = O('Cam'); c.location = Vector(pos) + Vector(shake)
    c.rotation_euler = look_at(c.location, target, roll)
    c.data.lens = lens
    c.data.dof.aperture_fstop = fstop
    c.data.dof.focus_distance = focus if focus else (Vector(target) - Vector(pos)).length

# ---------------------------------------------------------------- characters
CHARS = ['milo', 'greta', 'mom', 'kid'] + [f'folk{i}' for i in range(6)]
def char_objs(name):
    out = []; stack = [O(name)]
    while stack:
        o = stack.pop(); out.append(o); stack.extend(o.children)
    return out
_cache = {}
def show_char(name, vis):
    if name not in _cache: _cache[name] = char_objs(name)
    for o in _cache[name]: o.hide_render = not vis
    if not vis: O(name).location = (0, 0, -500)

def pose(name, loc, yaw=0.0, walk=0.0, phase=0.0, arms=None, head=(0, 0), mouth=0.0, pucker=0.0,
         smile=0.0, eyes=(0, 0), brows=0.0, lean=0.0, hips_z=0.0, legs=None):
    """yaw in degrees (0 = facing +x). walk 0..1 amplitude, phase in cycles.
    arms: (left_pitch, right_pitch, left_roll, right_roll) degrees; pitch>0 lifts arm forward.
    head: (yaw, pitch) degrees. mouth 0..1 open. pucker 0..1 (whistle). eyes: (dy, dz) offset."""
    show_char(name, True)
    r = O(name); r.location = loc; r.rotation_euler = (0, 0, math.radians(yaw))
    s = math.sin(phase * 2 * math.pi) * walk
    hip = O(name + '_hip'); hip.location = (0, 0, 0.9 + abs(math.cos(phase * 2 * math.pi)) * walk * 0.08 + hips_z)
    hip.rotation_euler = (0, math.radians(lean), 0)
    lg = legs if legs is not None else (-s * 40, s * 40)
    O(name + '_legp1').rotation_euler = (0, math.radians(lg[0]), 0)
    O(name + '_legp-1').rotation_euler = (0, math.radians(lg[1]), 0)
    a = arms if arms is not None else (s * 40, -s * 40, 0, 0)
    O(name + '_armp1').rotation_euler = (math.radians(-a[2]), -math.radians(a[0]), 0)
    O(name + '_armp-1').rotation_euler = (math.radians(a[3]), -math.radians(a[1]), 0)
    O(name + '_neck').rotation_euler = (0, math.radians(head[1]), math.radians(head[0]))
    mo = O(name + '_mouthp')
    if pucker > 0:
        mo.scale = (1, 1 - 0.65 * pucker, 1 + 1.9 * pucker + mouth * 1.5)
    else:
        mo.scale = (1, 1 + 0.25 * smile, 1 + 3.2 * mouth)
    mo.rotation_euler = (math.radians(smile * 8), 0, 0)
    for side in (1, -1):
        e = O(name + f'_eyep{side}'); e.location = (0.375, side * 0.15 + eyes[0], 0.42 + eyes[1])
        b = O(name + f'_browp{side}'); b.location = (0.38, side * 0.15 + eyes[0] * 0.5, 0.57 + brows * 0.06 + eyes[1] * 0.4)
        b.rotation_euler = (math.radians(side * brows * -12), 0, 0)

def hide_all_chars():
    for c in CHARS: show_char(c, False)

# ---------------------------------------------------------------- giant
def giant(eye_open=0.0, eye_glow=0.0, pucker=0.0, head_rot=(0, 0, 0), thumb_rot=(0, 0, 0)):
    for sx in (-1, 1):
        e = O(f'gi_eye{sx}'); e.scale = (1.3, 0.6, max(0.02, eye_open))
        e.hide_render = eye_open < 0.01
    O('gi_eye1').active_material.node_tree.nodes['EYEBSDF'].inputs['Emission Strength'].default_value = eye_glow
    for nm, dz in (('gi_lipu', 7), ('gi_lipl', -7)):
        lp = O(nm); lp.scale = (3.2 - 2.1 * pucker, 1.0 + 0.8 * pucker, 0.8 + 0.4 * pucker)
    O('gi_mouthhole').scale = (3.0 - 2.3 * pucker, 0.5, 0.6 + 0.6 * pucker)
    O('head_pivot').rotation_euler = tuple(math.radians(v) for v in head_rot)
    O('thumb_pivot').rotation_euler = tuple(math.radians(v) for v in thumb_rot)

def clock(t_sec):
    """clock time in seconds since midnight; hands ticking"""
    for i in range(4):
        O(f'clock_sec{i}').rotation_euler = (0, math.radians(-(t_sec % 60) * 6), 0)
        O(f'clock_min{i}').rotation_euler = (0, math.radians(-(t_sec / 60 % 60) * 6), 0)
        O(f'clock_hour{i}').rotation_euler = (0, math.radians(-(t_sec / 3600 % 12) * 30), 0)
