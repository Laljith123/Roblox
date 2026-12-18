# Builds the Whistle Town Blender scene (Roblox-style characters in a stone giant's hand).
# Run: python3.11 build.py  (env BLEND=output path, TEX=texture folder)
import bpy, bmesh, math, random, os, sys, json
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from world import *
TEX = os.environ.get('TEX', '/home/user/work/tex')
BLEND = os.environ.get('BLEND', '/home/user/work/render/town.blend')
QUICK = os.environ.get('QUICK', '0') == '1'
rnd = random.Random(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
SCOL = sc.collection

# ------------------------------------------------------------------ fog group
fog = bpy.data.node_groups.new('Fog', 'ShaderNodeTree')
fog.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
fog.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
gn = fog.nodes; gl = fog.links
gi = gn.new('NodeGroupInput'); go = gn.new('NodeGroupOutput')
def val(name, v):
    n = gn.new('ShaderNodeValue'); n.name = name; n.label = name; n.outputs[0].default_value = v; return n
def math_(op, a=None, b=None, v1=None, v2=None):
    n = gn.new('ShaderNodeMath'); n.operation = op
    if v1 is not None: n.inputs[0].default_value = v1
    if v2 is not None: n.inputs[1].default_value = v2
    if a is not None: gl.new(a, n.inputs[0])
    if b is not None: gl.new(b, n.inputs[1])
    return n
cam = gn.new('ShaderNodeCameraData'); lp = gn.new('ShaderNodeLightPath'); geo = gn.new('ShaderNodeNewGeometry')
sxyz = gn.new('ShaderNodeSeparateXYZ'); gl.new(geo.outputs['Position'], sxyz.inputs[0])
dens = val('fog_density', 0.004); base = val('fog_base', 0.0); hgt = val('fog_height', 400.0)
dz = math_('SUBTRACT', sxyz.outputs['Z'], base.outputs[0])
dz = math_('MAXIMUM', dz.outputs[0], None, v2=0.0)
dz = math_('DIVIDE', dz.outputs[0], hgt.outputs[0])
hf = math_('MULTIPLY', dz.outputs[0], None, v2=-1.0)
hf = math_('EXPONENT', hf.outputs[0])
de = math_('MULTIPLY', dens.outputs[0], hf.outputs[0])
od = math_('MULTIPLY', cam.outputs['View Distance'], de.outputs[0])
od = math_('MULTIPLY', od.outputs[0], None, v2=-1.0)
tr = math_('EXPONENT', od.outputs[0])
fac = math_('SUBTRACT', None, tr.outputs[0], v1=1.0)
fac = math_('MULTIPLY', fac.outputs[0], lp.outputs['Is Camera Ray'])
fcol = gn.new('ShaderNodeRGB'); fcol.name = 'fog_color'; fcol.outputs[0].default_value = (0.5, 0.58, 0.68, 1)
em = gn.new('ShaderNodeEmission'); gl.new(fcol.outputs[0], em.inputs['Color'])
mix = gn.new('ShaderNodeMixShader')
gl.new(fac.outputs[0], mix.inputs[0]); gl.new(gi.outputs[0], mix.inputs[1]); gl.new(em.outputs[0], mix.inputs[2])
gl.new(mix.outputs[0], go.inputs[0])

def add_fog(m):
    nt = m.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    if not out.inputs['Surface'].links: return
    src = out.inputs['Surface'].links[0].from_socket
    g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = fog
    nt.links.new(src, g.inputs[0]); nt.links.new(g.outputs[0], out.inputs['Surface'])

# shared "night" value used by windows / lamps (driven by a driver-free trick: one node group)
nightg = bpy.data.node_groups.new('Night', 'ShaderNodeTree')
nightg.interface.new_socket('Value', in_out='OUTPUT', socket_type='NodeSocketFloat')
nv = nightg.nodes.new('ShaderNodeValue'); nv.name = 'night'; nv.outputs[0].default_value = 0.0
no = nightg.nodes.new('NodeGroupOutput'); nightg.links.new(nv.outputs[0], no.inputs[0])

MATS = {}
def mat(name, color, rough=0.6, emit=None, estr=0.0, metal=0.0, night_emit=None, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit is not None:
        p.inputs['Emission Color'].default_value = (*emit, 1)
        p.inputs['Emission Strength'].default_value = estr
    if night_emit is not None:  # emission = night * strength
        ncol, nstr = night_emit
        p.inputs['Emission Color'].default_value = (*ncol, 1)
        g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = nightg
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = nstr
        nt.links.new(g.outputs[0], mm.inputs[0]); nt.links.new(mm.outputs[0], p.inputs['Emission Strength'])
    add_fog(m); MATS[name] = m
    return m

def node_mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; build(nt, nt.nodes['Principled BSDF'])
    add_fog(m); MATS[name] = m; return m

def stone_build(c1, c2, moss, mossamt=0.55, scale=0.05):
    def b(nt, p):
        N = nt.nodes; L = nt.links
        tc = N.new('ShaderNodeTexCoord')
        n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale * 6; n1.inputs['Detail'].default_value = 8
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = scale * 40; n2.inputs['Detail'].default_value = 6
        vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = scale * 20
        for n in (n1, n2, vo): L.new(tc.outputs['Object'], n.inputs['Vector'])
        geo = N.new('ShaderNodeNewGeometry'); sz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sz.inputs[0])
        # moss where surface faces up, broken by noise
        mup = N.new('ShaderNodeMath'); mup.operation = 'MULTIPLY_ADD'
        L.new(sz.outputs['Z'], mup.inputs[0]); mup.inputs[1].default_value = 1.0
        L.new(n1.outputs['Fac'], mup.inputs[2])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 1.0 - mossamt + 0.25; mr.inputs['From Max'].default_value = 1.0 - mossamt + 0.55
        L.new(mup.outputs[0], mr.inputs['Value'])
        sr = N.new('ShaderNodeValToRGB'); sr.color_ramp.elements[0].color = (*c1, 1); sr.color_ramp.elements[1].color = (*c2, 1)
        L.new(n2.outputs['Fac'], sr.inputs['Fac'])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L.new(mr.outputs['Result'], mx.inputs['Factor']); L.new(sr.outputs['Color'], mx.inputs[6])
        mx.inputs[7].default_value = (*moss, 1)
        # dark cracks
        cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.0; cr.inputs['From Max'].default_value = 0.06
        cr.inputs['To Min'].default_value = 0.35; L.new(vo.outputs['Distance'], cr.inputs['Value'])
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        L.new(mx.outputs[2], mul.inputs[6]); L.new(cr.outputs['Result'], mul.inputs[7])
        L.new(mul.outputs[2], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.92
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
        add = N.new('ShaderNodeMath'); add.operation = 'ADD'
        L.new(n2.outputs['Fac'], add.inputs[0]); L.new(cr.outputs['Result'], add.inputs[1])
        L.new(add.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], p.inputs['Normal'])
    return b

M = {}
M['stone_giant'] = node_mat('stone_giant', stone_build((0.20, 0.19, 0.17), (0.38, 0.36, 0.32), (0.10, 0.16, 0.05), 0.55, 0.04))
M['stone_wall'] = node_mat('stone_wall', stone_build((0.32, 0.30, 0.27), (0.52, 0.49, 0.44), (0.14, 0.2, 0.07), 0.15, 0.6))
def grass_b(nt, p):
    N = nt.nodes; L = nt.links; tc = N.new('ShaderNodeTexCoord')
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 0.15; n.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], n.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (0.07, 0.13, 0.035, 1); r.color_ramp.elements[1].color = (0.20, 0.28, 0.07, 1)
    L.new(n.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.95
M['grass'] = node_mat('grass', grass_b)
def cobble_b(nt, p):
    N = nt.nodes; L = nt.links; tc = N.new('ShaderNodeTexCoord')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.6; vo.feature = 'DISTANCE_TO_EDGE'
    vc = N.new('ShaderNodeTexVoronoi'); vc.inputs['Scale'].default_value = 1.6
    for n in (vo, vc): L.new(tc.outputs['Object'], n.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Max'].default_value = 0.09; L.new(vo.outputs['Distance'], mr.inputs['Value'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.25, 0.23, 0.21, 1); cr.color_ramp.elements[1].color = (0.45, 0.42, 0.38, 1)
    L.new(vc.outputs['Color'], cr.inputs['Fac'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (0.05, 0.045, 0.04, 1)
    L.new(mr.outputs['Result'], mx.inputs['Factor']); L.new(cr.outputs['Color'], mx.inputs[7]); L.new(mx.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.7
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; L.new(mr.outputs['Result'], bp.inputs['Height']); L.new(bp.outputs['Normal'], p.inputs['Normal'])
M['cobble'] = node_mat('cobble', cobble_b)
def roof_b(col):
    def b(nt, p):
        N = nt.nodes; L = nt.links; tc = N.new('ShaderNodeTexCoord')
        w = N.new('ShaderNodeTexWave'); w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 1.4; w.inputs['Distortion'].default_value = 0.5
        L.new(tc.outputs['Object'], w.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.6; L.new(w.outputs['Fac'], mr.inputs['Value'])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        mx.inputs[6].default_value = (*col, 1); L.new(mr.outputs['Result'], mx.inputs[7]); L.new(mx.outputs[2], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.75
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; L.new(w.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], p.inputs['Normal'])
    return b
ROOFS = [node_mat(f'roof{i}', roof_b(c)) for i, c in enumerate([(0.35, 0.09, 0.05), (0.18, 0.16, 0.16), (0.30, 0.17, 0.08), (0.12, 0.17, 0.22)])]
WALLS = [mat(f'wall{i}', c, 0.85) for i, c in enumerate([(0.85, 0.78, 0.62), (0.80, 0.62, 0.30), (0.62, 0.72, 0.78), (0.86, 0.86, 0.82), (0.72, 0.42, 0.32), (0.70, 0.78, 0.60)])]
M['timber'] = mat('timber', (0.12, 0.07, 0.04), 0.8)
M['wood'] = mat('wood', (0.35, 0.21, 0.11), 0.75)
M['frame'] = mat('frame', (0.92, 0.92, 0.88), 0.6)
M['window'] = mat('window', (0.05, 0.08, 0.12), 0.08, night_emit=((1.0, 0.62, 0.28), 6.0))
M['door'] = mat('door', (0.30, 0.12, 0.08), 0.7)
M['lampglass'] = mat('lampglass', (1, 0.8, 0.5), 0.3, night_emit=((1.0, 0.7, 0.35), 25.0))
M['iron'] = mat('iron', (0.04, 0.04, 0.045), 0.5, metal=0.6)
M['pine'] = mat('pine', (0.04, 0.10, 0.06), 0.9)
M['pine2'] = mat('pine2', (0.06, 0.13, 0.07), 0.9)
M['trunk'] = mat('trunk', (0.15, 0.09, 0.05), 0.9)
M['gold'] = mat('gold', (0.75, 0.55, 0.2), 0.35, metal=1.0)
M['rose'] = mat('rose', (0.5, 0.2, 0.6), 0.2, night_emit=((1.0, 0.55, 0.8), 2.2))
M['snow'] = mat('snow', (0.85, 0.88, 0.95), 0.5)
M['mountain'] = node_mat('mountain', stone_build((0.18, 0.2, 0.22), (0.3, 0.32, 0.34), (0.8, 0.84, 0.9), 0.35, 0.002))
M['flower'] = mat('flower', (0.85, 0.15, 0.2), 0.6)
M['cloth'] = mat('cloth', (0.72, 0.62, 0.48), 0.9)
M['eye'] = mat('eye', (1.0, 0.6, 0.1), 0.4, emit=(1.0, 0.55, 0.08), estr=0.0)
M['eye'].node_tree.nodes['Principled BSDF'].name = 'EYEBSDF'
M['pupil'] = mat('pupil', (0.01, 0.005, 0.0), 0.3)
M['mouthdark'] = mat('mouthdark', (0.01, 0.008, 0.006), 0.9)
def imgmat(name, path, rough=0.7, emit=0.0):
    def b(nt, p):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path)
        nt.links.new(t.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
        if emit:
            nt.links.new(t.outputs['Color'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = emit
    return node_mat(name, b)
M['sign'] = imgmat('signimg', f'{TEX}/sign.png', 0.8)
M['painting'] = imgmat('paintimg', f'{TEX}/painting.png', 0.5)
M['clockface'] = imgmat('clockimg', f'{TEX}/clock.png', 0.5)
# clock face glows softly at night
cf = M['clockface'].node_tree; g = cf.nodes.new('ShaderNodeGroup'); g.node_tree = nightg
mm = cf.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 1.2
cf.links.new(g.outputs[0], mm.inputs[0]); cf.links.new(mm.outputs[0], cf.nodes['Principled BSDF'].inputs['Emission Strength'])
cf.links.new(cf.nodes['Image Texture'].outputs['Color'], cf.nodes['Principled BSDF'].inputs['Emission Color'])
# soft cloud material: light grey, fades out at grazing edges
def cloud_b(nt, p):
    N = nt.nodes; L = nt.links; out = N['Material Output']
    p.inputs['Base Color'].default_value = (0.8, 0.82, 0.86, 1); p.inputs['Roughness'].default_value = 1.0
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.55
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(lw.outputs['Facing'], inv.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.5; L.new(inv.outputs[0], pw.inputs[0])
    tr = N.new('ShaderNodeBsdfTransparent'); ms = N.new('ShaderNodeMixShader')
    L.new(pw.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(p.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs['Surface'])
M['cloud'] = node_mat('cloud', cloud_b)

# ------------------------------------------------------------------ primitives
_mc = {}
def box_mesh(sx, sy, sz):
    k = (round(sx, 3), round(sy, 3), round(sz, 3))
    if k in _mc: return _mc[k]
    me = bpy.data.meshes.new('box'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    bm.to_mesh(me); bm.free(); _mc[k] = me; return me

def link(ob, parent=None):
    SCOL.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def box(name, size, loc, m, parent=None, bevel=0.0, rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, box_mesh(*size)); ob.location = loc; ob.rotation_euler = rot
    ob.data.materials.clear() if False else None
    if not ob.data.materials: ob.data.materials.append(m)
    ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = m
    if bevel:
        b = ob.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'NONE'
    return link(ob, parent)

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); e.location = loc; return link(e, parent)

def mesh_from_bm(name, bm, m, parent=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for pl in me.polygons: pl.use_smooth = True
    me.materials.append(m); ob = bpy.data.objects.new(name, me); return link(ob, parent)

def prism_roof(name, w, d, h, loc, m, overhang=0.6, parent=None):
    """gable roof, ridge along x"""
    bm = bmesh.new(); W = w / 2 + overhang; D = d / 2 + overhang
    vs = [bm.verts.new(v) for v in [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-W, 0, h), (W, 0, h)]]
    for f in [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_from_bm(name, bm, m, parent); ob.location = loc
    s = ob.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.35
    return ob

def pyramid(name, w, h, loc, m, parent=None):
    bm = bmesh.new(); W = w / 2
    vs = [bm.verts.new(v) for v in [(-W, -W, 0), (W, -W, 0), (W, W, 0), (-W, W, 0), (0, 0, h)]]
    for f in [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]: bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_from_bm(name, bm, m, parent); ob.location = loc; return ob

def cyl(name, r, h, loc, m, verts=16, parent=None, rot=(0, 0, 0), r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = mesh_from_bm(name, bm, m, parent, smooth=True); ob.location = loc; ob.rotation_euler = rot; return ob

def ball(name, r, loc, m, parent=None, scale=(1, 1, 1), seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    ob = mesh_from_bm(name, bm, m, parent, smooth=True); ob.location = loc; ob.scale = scale; return ob

# ------------------------------------------------------------------ world (sky) + lights
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True
WN = w.node_tree.nodes; WL = w.node_tree.links
bg = WN['Background']
tc = WN.new('ShaderNodeTexCoord'); sep = WN.new('ShaderNodeSeparateXYZ'); WL.new(tc.outputs['Generated'], sep.inputs[0])
ramp = WN.new('ShaderNodeValToRGB'); ramp.name = 'skyramp'
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[1].position = 0.45
WL.new(sep.outputs['Z'], ramp.inputs['Fac'])
vor = WN.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 260; WL.new(tc.outputs['Generated'], vor.inputs['Vector'])
st = WN.new('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.93; st.inputs['From Max'].default_value = 1.0
st.inputs['To Max'].default_value = 3.0
WL.new(vor.outputs['Color'], st.inputs['Value'])  # color -> first channel
sv = WN.new('ShaderNodeValue'); sv.name = 'stars'; sv.outputs[0].default_value = 0.0
stm = WN.new('ShaderNodeMath'); stm.operation = 'MULTIPLY'; WL.new(st.outputs['Result'], stm.inputs[0]); WL.new(sv.outputs[0], stm.inputs[1])
up = WN.new('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = 0.05; WL.new(sep.outputs['Z'], up.inputs[0])
stm2 = WN.new('ShaderNodeMath'); stm2.operation = 'MULTIPLY'; WL.new(stm.outputs[0], stm2.inputs[0]); WL.new(up.outputs[0], stm2.inputs[1])
addc = WN.new('ShaderNodeMix'); addc.data_type = 'RGBA'; addc.blend_type = 'ADD'
WL.new(stm2.outputs[0], addc.inputs['Factor']); WL.new(ramp.outputs['Color'], addc.inputs[6]); addc.inputs[7].default_value = (0.8, 0.85, 1, 1)
WL.new(addc.outputs[2], bg.inputs['Color'])

def light(name, kind, loc, energy, color, size=0.5, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'SUN': ld.angle = math.radians(size)
    else: ld.shadow_soft_size = size
    ob = bpy.data.objects.new(name, ld); ob.location = loc; ob.rotation_euler = rot; return link(ob)
sun = light('sun', 'SUN', (0, 0, 100), 4.0, (1.0, 0.93, 0.82), 2.0, (math.radians(50), 0, math.radians(-35)))
moon = light('moon', 'SUN', (0, 0, 100), 0.0, (0.55, 0.68, 1.0), 1.0, (math.radians(55), 0, math.radians(150)))
key = light('keylight', 'AREA', (0, 0, 5), 0.0, (1, 0.85, 0.7), 2.0)
key.data.shape = 'DISK'; key.data.size = 3.0

# ------------------------------------------------------------------ ground + street
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=86)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=0)
ground = mesh_from_bm('ground', bm, M['grass']); ground.location = (0, 0, 0)
st_ = box('street', (150, STREET_HALF * 2, 0.2), (0, 0, 0.0), M['cobble'])
plaza = box('plaza', (20, 16, 0.22), (TOWER[0], 3.0, 0.0), M['cobble'])

# ------------------------------------------------------------------ houses
HOUSES = []
def house(x, side, w, d, h, wall, roof, seed):
    r = random.Random(seed)
    y0 = side * (STREET_HALF + 1.5 + d / 2)
    root = empty(f'house{seed}', (x, y0, 0))
    face = -side  # facade faces the street (normal direction in y)
    box(f'h{seed}_walls', (w, d, h), (0, 0, h / 2), wall, root)
    box(f'h{seed}_base', (w + 0.3, d + 0.3, 1.2), (0, 0, 0.6), M['stone_wall'], root)
    roof_ob = prism_roof(f'h{seed}_roof', w, d, d * 0.55, (0, 0, h), roof, 0.7, root)
    if r.random() < 0.7:
        box(f'h{seed}_chim', (1.0, 1.0, 3.0), (w * 0.25, d * 0.18, h + d * 0.4), M['stone_wall'], root)
    fy = face * (d / 2 + 0.06)
    # timber strips on upper floor
    for k in range(int(w // 2.2) + 1):
        xx = -w / 2 + 0.2 + k * (w - 0.4) / max(int(w // 2.2), 1)
        box(f'h{seed}_tb{k}', (0.22, 0.12, h / 2), (xx, fy, h * 0.75), M['timber'], root)
    box(f'h{seed}_tbh', (w, 0.14, 0.25), (0, fy, h / 2), M['timber'], root)
    box(f'h{seed}_tbt', (w, 0.14, 0.25), (0, fy, h - 0.1), M['timber'], root)
    # windows: 2 floors
    nwin = max(2, int(w // 3))
    for fl, zc in ((0, h * 0.28), (1, h * 0.72)):
        for k in range(nwin):
            xx = -w / 2 + (k + 0.5) * w / nwin
            if fl == 0 and k == nwin // 2: continue
            box(f'h{seed}_wf{fl}{k}', (1.5, 0.12, 1.8), (xx, fy + face * 0.03, zc), M['frame'], root)
            box(f'h{seed}_w{fl}{k}', (1.2, 0.14, 1.5), (xx, fy + face * 0.06, zc), M['window'], root)
            box(f'h{seed}_wx{fl}{k}', (0.08, 0.16, 1.5), (xx, fy + face * 0.08, zc), M['frame'], root)
            if fl == 1 and r.random() < 0.5:
                box(f'h{seed}_fb{k}', (1.5, 0.45, 0.35), (xx, fy + face * 0.3, zc - 1.05), M['wood'], root)
                box(f'h{seed}_fl{k}', (1.3, 0.35, 0.25), (xx, fy + face * 0.3, zc - 0.8), M['flower'], root)
    # door
    dx = -w / 2 + (nwin // 2 + 0.5) * w / nwin
    box(f'h{seed}_door', (1.4, 0.16, 2.6), (dx, fy + face * 0.05, 1.3 + 0.6), M['door'], root)
    box(f'h{seed}_doorf', (1.7, 0.12, 2.85), (dx, fy + face * 0.02, 1.4 + 0.6), M['frame'], root)
    HOUSES.append(dict(x=x, y=y0, w=w, d=d, h=h, side=side, root=root.name))
    return root

seed = 0
for side in (1, -1):
    x = -66.0
    while x < 66:
        w = rnd.uniform(8, 11); d = rnd.uniform(8, 10); h = rnd.uniform(6.5, 9.0)
        cx = x + w / 2
        skip = False
        if side == 1 and (abs(cx - TOWER[0]) < 9 or abs(cx - CHURCH[0]) < 14): skip = True
        if not skip:
            house(cx, side, w, d, h, rnd.choice(WALLS), rnd.choice(ROOFS), seed); seed += 1
        x += w + rnd.uniform(0.4, 2.0)
# second row behind (gives depth)
for side in (1, -1):
    for k in range(10):
        cx = -60 + k * 13 + rnd.uniform(-2, 2)
        if side == 1 and (abs(cx - TOWER[0]) < 10 or abs(cx - CHURCH[0]) < 16): continue
        r0 = house(cx, side, rnd.uniform(8, 10), 8, rnd.uniform(7, 10), rnd.choice(WALLS), rnd.choice(ROOFS), seed); seed += 1
        r0.location.y += side * 13

# ------------------------------------------------------------------ clock tower
tx, ty = TOWER
TW = empty('tower', (tx, ty, 0))
box('tower_body', (7, 7, TOWER_DECK), (0, 0, TOWER_DECK / 2), M['stone_wall'], TW)
for i, (zz, ss) in enumerate(((2, 7.6), (12, 7.3))):
    box(f'tower_band{i}', (ss, ss, 0.6), (0, 0, zz), M['stone_wall'], TW)
box('tower_deck', (9.5, 9.5, 0.5), (0, 0, TOWER_DECK), M['wood'], TW)
for i in range(4):
    a = i * math.pi / 2
    for k in range(9):
        off = -4.5 + k * 1.125
        px, py = (off, 4.6) if i % 2 == 0 else (4.6, off)
        if i >= 2: px, py = -px, -py
        cyl(f'tower_post{i}_{k}', 0.07, 1.2, (px, py, TOWER_DECK + 0.85), M['iron'], 6, TW)
    rx, ry = ((0, 4.6) if i % 2 == 0 else (4.6, 0)); rx, ry = (rx, ry) if i < 2 else (-rx, -ry)
    box(f'tower_rail{i}', (9.3 if i % 2 == 0 else 0.1, 0.1 if i % 2 == 0 else 9.3, 0.1), (rx, ry, TOWER_DECK + 1.45), M['iron'], TW)
for i, (px_, py_) in enumerate(((-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2))):
    box(f'tower_pillar{i}', (0.6, 0.6, 4.6), (px_, py_, TOWER_DECK + 2.55), M['stone_wall'], TW)
box('tower_lantern', (5.2, 5.2, 0.6), (0, 0, TOWER_DECK + 5.0), M['stone_wall'], TW)
cyl('tower_bell', 0.9, 1.4, (0, 0, TOWER_DECK + 3.4), M['gold'], 16, TW, r2=0.45)
pyramid('tower_spire', 6.4, 9, (0, 0, TOWER_DECK + 5.25), ROOFS[0], TW)
# bell-arch openings (dark)

# clock faces + hands on 4 sides
CLOCK = []
for i in range(4):
    a = i * math.pi / 2
    fx, fy = math.sin(a) * 3.56, -math.cos(a) * 3.56
    face = cyl(f'clock_face{i}', 2.6, 0.12, (fx, fy, CLOCK_Z), M['clockface'], 48, TW, rot=(math.pi / 2, 0, a))
    rim = cyl(f'clock_rim{i}', 2.85, 0.1, (fx * 0.995, fy * 0.995, CLOCK_Z), M['gold'], 48, TW, rot=(math.pi / 2, 0, a))
    piv = empty(f'clock_piv{i}', (math.sin(a) * 3.66, -math.cos(a) * 3.66, CLOCK_Z), TW); piv.rotation_euler = (0, 0, a)
    hh = empty(f'clock_hour{i}', (0, 0, 0), piv); box(f'clock_hourb{i}', (0.22, 0.06, 1.4), (0, -0.03, 0.6), M['iron'], hh)
    mh = empty(f'clock_min{i}', (0, 0, 0), piv); box(f'clock_minb{i}', (0.14, 0.06, 2.1), (0, -0.07, 0.9), M['iron'], mh)
    sh = empty(f'clock_sec{i}', (0, 0, 0), piv); box(f'clock_secb{i}', (0.06, 0.04, 2.3), (0, -0.11, 0.9), M['flower'], sh)
    cyl(f'clock_cap{i}', 0.18, 0.2, (0, -0.12, 0), M['gold'], 12, piv, rot=(math.pi / 2, 0, 0))
# ladder on the south face
LAD = empty('ladder', (tx + 3.05, ty - 3.65, 0))
for side in (-0.45, 0.45):
    box(f'lad_rail{side}', (0.1, 0.1, TOWER_DECK), (side, 0, TOWER_DECK / 2), M['iron'], LAD)
for k in range(int(TOWER_DECK / 0.45)):
    box(f'lad_rung{k}', (0.9, 0.07, 0.07), (0, 0, 0.4 + k * 0.45), M['iron'], LAD)
# door
box('tower_door', (2.0, 0.2, 3.2), (tx - 1.2, ty - 3.55, 1.6), M['door'])

# ------------------------------------------------------------------ church
cx_, cy_ = CHURCH
CH = empty('church', (cx_, cy_, 0))
box('church_nave', (20, 11, 10), (0, 0, 5), WALLS[3], CH)
prism_roof('church_roof', 20, 11, 6.5, (0, 0, 10), ROOFS[1], 0.5, CH)
box('church_steeple', (5, 5, 21), (12, 0, 10.5), WALLS[3], CH)
pyramid('church_spire', 5.6, 12, (12, 0, 21), ROOFS[3], CH)
cyl('church_rose', 1.6, 0.2, (12, -2.55, 15), M['rose'], 24, CH, rot=(math.pi / 2, 0, 0))
box('church_door', (2.4, 0.2, 4.0), (12, -2.55, 2.0), M['door'], CH)
for k in range(4):
    box(f'church_win{k}', (1.3, 0.2, 3.6), (-7 + k * 4.5, -5.55, 5.5), M['rose'], CH)
box('church_cross_v', (0.25, 0.25, 2.4), (12, 0, 34), M['gold'], CH)
box('church_cross_h', (0.25, 1.4, 0.25), (12, 0, 34.4), M['gold'], CH, rot=(0, 0, math.pi / 2))

# ------------------------------------------------------------------ lamps + sign
for i, (lx, ly) in enumerate(LAMPS):
    L0 = empty(f'lamp{i}', (lx, ly, 0))
    cyl(f'lamp_pole{i}', 0.09, 4.4, (0, 0, 2.2), M['iron'], 8, L0)
    box(f'lamp_glass{i}', (0.5, 0.5, 0.7), (0, 0, 4.6), M['lampglass'], L0)
    pyramid(f'lamp_cap{i}', 0.8, 0.4, (0, 0, 4.95), M['iron'], L0)
    ld = bpy.data.lights.new(f'lamp_light{i}', 'POINT'); ld.energy = 0; ld.color = (1.0, 0.7, 0.4); ld.shadow_soft_size = 0.3
    lo = bpy.data.objects.new(f'lamp_light{i}', ld); lo.location = (0, 0, 4.4); link(lo, L0)
SG = empty('sign', (SIGN[0], SIGN[1], 0))
cyl('sign_post', 0.12, 2.6, (0, 0, 1.3), M['wood'], 8, SG)
sgb = box('sign_board', (3.0, 0.12, 1.5), (0, -0.14, 2.4), M['sign'], SG)
# UV for the sign board front: use generated planar mapping instead -> use a plane
bpy.data.objects.remove(sgb)
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
uvl = bm.loops.layers.uv.new()
for f in bm.faces:
    for l in f.loops: l[uvl].uv = ((l.vert.co.x + 1) / 2, (l.vert.co.y + 1) / 2)
sp = mesh_from_bm('sign_face', bm, M['sign'], SG); sp.scale = (1.5, 0.75, 1); sp.rotation_euler = (math.pi / 2, 0, 0); sp.location = (0, -0.22, 2.4)
box('sign_back', (3.05, 0.12, 1.55), (0, -0.14, 2.4), M['wood'], SG)

# ------------------------------------------------------------------ pine trees (linked meshes)
def pine_mesh(name):
    bm = bmesh.new()
    for k, (r, z, hh) in enumerate(((2.2, 2.0, 3.6), (1.7, 3.8, 3.2), (1.1, 5.4, 2.8))):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=9, radius1=r, radius2=0.05, depth=hh)
        for v in res['verts']: v.co.z += z
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.25, radius2=0.25, depth=1.4)
    for v in res['verts']: v.co.z += 0.7
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(M['pine']); return me
PM = pine_mesh('pine'); PM2 = pine_mesh('pine2'); PM2.materials[0] = M['pine2']
def pine(name, loc, s, me=None):
    ob = bpy.data.objects.new(name, me or (PM if rnd.random() < 0.5 else PM2)); ob.location = loc
    ob.scale = (s, s, s * rnd.uniform(0.9, 1.3)); ob.rotation_euler = (0, 0, rnd.uniform(0, 6.28)); return link(ob)
k = 0
for i in range(220):
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(36, 84)
    x, y = math.cos(a) * r, math.sin(a) * r * 0.9
    if abs(y) < 22 and abs(x) < 70: continue
    if math.hypot(x - CHURCH[0], y - CHURCH[1]) < 16: continue
    pine(f'pine_t{k}', (x, y, 0), rnd.uniform(0.9, 1.6)); k += 1

# ------------------------------------------------------------------ the giant: hand, arm, head (metaballs -> mesh)
def metaball_object(name, elems, res=2.5, thresh=0.6):
    mb = bpy.data.metaballs.new(name); mb.resolution = res; mb.render_resolution = res; mb.threshold = thresh
    for e in elems:
        el = mb.elements.new(type=e.get('type', 'BALL'))
        el.co = e['co']; el.radius = e['r']
        if 'size' in e: el.size_x, el.size_y, el.size_z = e['size']
        if 'rot' in e: el.rotation = e['rot']
        el.use_negative = e.get('neg', False); el.stiffness = e.get('stiff', 2.0)
    ob = bpy.data.objects.new(name, mb); SCOL.objects.link(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
    out = bpy.data.objects.new(name, me); SCOL.objects.link(out)
    for p in me.polygons: p.use_smooth = True
    return out

def chain(points, radii, step=6.0):
    """balls along a polyline (Catmull-free linear with radius lerp)"""
    els = []
    for i in range(len(points) - 1):
        a = Vector(points[i]); b = Vector(points[i + 1]); n = max(2, int((b - a).length / step))
        for k in range(n):
            t = k / n; els.append(dict(co=a.lerp(b, t), r=radii[i] + (radii[i + 1] - radii[i]) * t))
    els.append(dict(co=Vector(points[-1]), r=radii[-1]))
    return els

R = 4.0 if QUICK else 2.6
ROUGH = []
hand_els = [dict(type='ELLIPSOID', co=(0, 0, -34), r=60, size=(1.55, 1.6, 0.55), stiff=2)]
for i, fx in enumerate(FINGER_X):
    L = [1.0, 1.06, 1.0, 0.9][i]
    pts = [(fx * 1.05, -86, -26), (fx * 1.1, -112 * L, 6), (fx * 1.1, -122 * L, 52 * L), (fx * 1.0, -104 * L, 92 * L), (fx * 0.95, -80 * L, 110 * L)]
    rr = [30, 27, 24, 21, 17]
    hand_els += chain(pts, rr)
    for j in (1, 2, 3):  # knuckle bulges
        hand_els.append(dict(co=Vector(pts[j]) + Vector((0, -6, 0)), r=rr[j] * 1.08))
# wrist / forearm to the north, going down to the body
hand_els += chain([(0, 70, -40), (0, 130, -70), (0, 220, -150), (0, 300, -260)], [55, 52, 60, 70], 10)
hand = metaball_object('hand', hand_els, R)
ROUGH.append(hand)
hand.data.materials.append(M['stone_giant'])
# thumb is separate so it can move ("the mountain moves")
TH = empty('thumb_pivot', THUMB_PIVOT)
tb = Vector(THUMB_BASE)
th_pts = [(0, 0, -14), (-4, -6, 22), (-2, -10, 56), (10, -16, 88), (24, -22, 104)]
th_els = chain(th_pts, [32, 28, 30, 24, 18])
th_els.append(dict(co=Vector(th_pts[2]) + Vector((-6, -4, 0)), r=31))  # the "knee" (knuckle)
thumb = metaball_object('thumb', th_els, R)
ROUGH.append(thumb)
thumb.data.materials.append(M['stone_giant']); thumb.parent = TH
# head: deformed sphere (gaunt stone face), built in numpy
F = Vector(FACE)
HEADP = empty('head_pivot', F)
def sphere_bm(sub):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0); return bm
bm = sphere_bm(5 if QUICK else 6)
V = np.array([v.co[:] for v in bm.verts]); D = V / np.linalg.norm(V, axis=1)[:, None]
x, y, z = D[:, 0], D[:, 1], D[:, 2]
front = np.clip(-y, 0, 1)
def gauss_dir(cx, cy, cz, w):
    c = np.array([cx, cy, cz]); c = c / np.linalg.norm(c)
    ang = np.arccos(np.clip(D @ c, -1, 1)); return np.exp(-(ang / w) ** 2)
r = np.ones(len(D))
for sx in (-1, 1):
    r -= 0.20 * gauss_dir(sx * 0.34, -0.9, 0.2, 0.17)      # deep eye sockets
    r += 0.07 * gauss_dir(sx * 0.47, -0.78, -0.08, 0.2)     # cheekbones
    r -= 0.10 * gauss_dir(sx * 0.36, -0.84, -0.40, 0.2)     # sunken cheeks
r += 0.09 * np.exp(-((z - 0.36) / 0.07) ** 2) * front ** 2 * (np.abs(x) < 0.6)   # brow ridge
nose = np.exp(-(x / 0.08) ** 2) * np.clip((0.3 - z) / 0.5, 0, 1) * np.clip((z + 0.22) / 0.1, 0, 1) * front ** 3
r += 0.20 * nose
r -= 0.06 * np.exp(-((z + 0.52) / 0.05) ** 2) * np.exp(-(x / 0.3) ** 2) * front   # mouth line
r += 0.06 * gauss_dir(0, -0.75, -0.75, 0.18)            # chin
P = D * r[:, None]
P[:, 0] *= 0.74 * (1 - 0.22 * np.clip(-z, 0, 1))         # narrower, gaunt jaw
P[:, 1] *= 0.80; P[:, 2] *= 1.18
def vnoise(Q, seed=0):
    rng_ = np.random.default_rng(seed); tab = rng_.random(1 << 16)
    i = np.floor(Q).astype(np.int64); f = Q - i; f = f * f * (3 - 2 * f)
    def h(a, b, c): return tab[((a * 73856093) ^ (b * 19349663) ^ (c * 83492791)) & 0xFFFF]
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w_ = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w_ * h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out
def fbm(Q, oct=5, seed=0):
    s_, a, tot = 0, 1.0, 0
    for o in range(oct):
        s_ = s_ + a * (vnoise(Q * (2 ** o), seed + o) - 0.5); tot += a; a *= 0.5
    return s_ / tot
rock = fbm(P * 4.0, 6, 5) + 0.6 * np.abs(fbm(P * 9.0, 3, 9))
P = P * (1 + 0.07 * rock)[:, None]
HS = 150.0
for v, p in zip(bm.verts, P): v.co = Vector(p * HS)
head = mesh_from_bm('head', bm, M['stone_giant'], HEADP, smooth=True)
# shoulders / body (metaball, under the clouds)
body_els = chain([(0, 60, -160), (0, 80, -330)], [110, 190], 25)
for sx in (-1, 1):
    body_els += chain([(sx * 150, 60, -330), (sx * 330, 40, -440)], [150, 160], 30)
body = metaball_object('body', [dict(co=F + Vector(e['co']), r=e['r']) for e in body_els], 8.0)
body.data.materials.append(M['stone_giant'])
EYES = []
for sx in (-1, 1):
    ec = Vector((sx * 0.34, -0.9, 0.2)).normalized()
    pos = Vector((ec.x * 0.74 * 0.86, ec.y * 0.80 * 0.86, ec.z * 1.18 * 0.86)) * HS   # proud of the rock so both eyes show
    e = ball(f'gi_eye{sx}', 16, (0, 0, 0), M['eye'], seg=32); e.parent = HEADP; e.location = pos
    e.scale = (1.3, 0.6, 1.0)
    EYES.append(e.name)
# lips (scaled for pucker)
mz = -0.52 * 1.18 * HS * 0.98
for nm, dz_ in (('gi_lipu', 7), ('gi_lipl', -7)):
    lp = ball(nm, 10, (0, 0, 0), M['stone_giant'], scale=(3.2, 1.0, 0.8), seg=24)
    lp.parent = HEADP; lp.location = (0, -0.8 * HS * 0.95, mz + dz_)
mc = ball('gi_mouthhole', 8, (0, 0, 0), M['mouthdark'], scale=(3.0, 0.5, 0.6), seg=16); mc.parent = HEADP; mc.location = (0, -0.8 * HS * 0.96, mz)
def roughen(ob, amp, freq, seed):
    me = ob.data; n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
    nr = np.empty(n * 3); me.vertices.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
    d = fbm(co * freq, 5, seed) + 0.5 * np.abs(fbm(co * freq * 3, 3, seed + 20))
    co = co + nr * (d * amp)[:, None]
    me.vertices.foreach_set('co', co.ravel()); me.update()
roughen(ROUGH[0], 9.0, 0.03, 1); roughen(ROUGH[1], 8.0, 0.035, 2); roughen(body, 25.0, 0.01, 3)
# trees on the hand, thumb and head (giant-scale pines)
def scatter(ob, n, smin, smax, zmin=-1e9, nz=0.55, prefix='pt'):
    me = ob.data; mw = ob.matrix_world
    cand = [v for v in me.vertices if v.normal.z > nz and (mw @ v.co).z > zmin]
    rr = random.Random(n)
    out = []
    for i in range(min(n, len(cand))):
        v = rr.choice(cand); p = mw @ v.co
        if math.hypot(p.x, p.y) < 80 and p.z < 6: continue
        if prefix == 'pth' and (p.y < -78 or p.z > 20): continue
        t = pine(f'{prefix}{i}', p - Vector((0, 0, 0.5)), rr.uniform(smin, smax))
        t['mw0'] = [list(r) for r in Matrix.LocRotScale(t.location, t.rotation_euler, t.scale)]
        out.append(t)
    return out
bpy.context.view_layer.update()
for t in scatter(hand, 500, 1.8, 3.2, -5, prefix='pth'): pass
bpy.context.view_layer.update()
for t in scatter(thumb, 160, 2.0, 3.5, prefix='ptt'):
    t.parent = TH; t.matrix_parent_inverse = TH.matrix_world.inverted(); t.matrix_basis = Matrix(t['mw0'])
for t in scatter(head, 160, 4, 7, zmin=HEADP.matrix_world.translation.z + 85, prefix='pthd'):   # crown only, never over the eyes
    t.parent = HEADP; t.matrix_parent_inverse = HEADP.matrix_world.inverted(); t.matrix_basis = Matrix(t['mw0'])

# ------------------------------------------------------------------ distant mountains + clouds
for i in range(26):
    a = i / 26 * 2 * math.pi + rnd.uniform(-0.1, 0.1); r = rnd.uniform(1100, 1600)
    h = rnd.uniform(350, 700)
    c = cyl(f'mtn{i}', rnd.uniform(300, 480), h, (math.cos(a) * r, math.sin(a) * r, h / 2 - 300), M['mountain'], 7, r2=rnd.uniform(5, 40))
    c.rotation_euler = (0, 0, rnd.uniform(0, 6))
CLOUDS = []
# sea of cloud under the giant's hand (fills the void below the valley)
M['cloudsea'] = mat('cloudsea', (0.74, 0.79, 0.88), rough=1.0)
NG = 90 if QUICK else 180
gx = np.linspace(-1700, 1700, NG); GX, GY = np.meshgrid(gx, gx)
Q = np.stack([GX.ravel() * 0.004, GY.ravel() * 0.004, np.zeros(GX.size)], 1)
hz = -58 + 30 * fbm(Q, 5, 11) + 14 * np.abs(fbm(Q * 3, 3, 12))
bm = bmesh.new()
vs = [bm.verts.new((float(x), float(y), float(z))) for x, y, z in zip(GX.ravel(), GY.ravel(), hz)]
for i in range(NG - 1):
    for j in range(NG - 1):
        a = i * NG + j; bm.faces.new((vs[a], vs[a + 1], vs[a + NG + 1], vs[a + NG]))
cs = mesh_from_bm('cloudsea', bm, M['cloudsea'], smooth=True)
# ------------------------------------------------------------------ painting set (far away interior)
PS = empty('paint_set', (400, -400, 0))
box('ps_wall', (12, 0.4, 8), (0, 0.2, 4), WALLS[4], PS)
box('ps_frame', (3.4, 0.25, 4.3), (0, -0.05, 3.8), M['gold'], PS, bevel=0.05)
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
uvl = bm.loops.layers.uv.new()
for f in bm.faces:
    for l in f.loops: l[uvl].uv = ((l.vert.co.x + 1) / 2, (l.vert.co.y + 1) / 2)
pp = mesh_from_bm('ps_paint', bm, M['painting'], PS); pp.scale = (1.5, 2.0, 1); pp.rotation_euler = (math.pi / 2, 0, 0); pp.location = (0, -0.2, 3.8)
for k in range(5):
    c = cyl(f'ps_clock{k}', 0.45, 0.12, (-4.6 + k * 0.5 * (1 if k % 2 else -1) + (k * 1.6 if k > 2 else 0), -0.1, 6.3 - (k % 2) * 1.2), M['clockface'], 24, PS, rot=(math.pi / 2, 0, 0))
box('ps_shelf', (4, 0.6, 0.15), (3.8, -0.3, 2.4), M['wood'], PS)
pl = bpy.data.lights.new('ps_light', 'POINT'); pl.energy = 0; pl.color = (1, 0.75, 0.45); pl.shadow_soft_size = 0.5
plo = bpy.data.objects.new('ps_light', pl); plo.location = (1.5, -3.0, 5.2); link(plo, PS)

# ------------------------------------------------------------------ props: birdcage on a south-side house, suitcase, lantern
CG = empty('cage', (-20.0, -5.45, 5.9))
for k in range(14):
    a = k / 14 * 2 * math.pi
    cyl(f'cage_bar{k}', 0.025, 1.0, (math.cos(a) * 0.4, math.sin(a) * 0.4, -0.5), M['gold'], 6, CG)
cyl('cage_bot', 0.45, 0.08, (0, 0, -1.0), M['gold'], 16, CG)
ball('cage_top', 0.42, (0, 0, 0), M['gold'], CG, scale=(1, 1, 0.5))
cyl('cage_hook', 0.03, 1.2, (0, 0, 0.6), M['iron'], 6, CG)
bird = ball('cage_bird', 0.16, (0, 0, -0.75), M['flower'], CG, scale=(1.2, 0.8, 0.9))
box('cage_arm', (0.08, 1.2, 0.08), (0, -0.55, 1.2), M['iron'], CG)
CLOTH = empty('cloth', (0, 0, 0), CG)
cl = cyl('cage_cloth', 0.52, 1.2, (0, 0, -0.5), M['cloth'], 20, CLOTH)
ball('cage_clothtop', 0.53, (0, 0, 0.1), M['cloth'], CLOTH, scale=(1, 1, 0.6))
SC = empty('suitcase', (0, 0, -50))
box('suit_body', (0.8, 0.35, 0.6), (0, 0, 0.4), M['door'], SC, bevel=0.05)
box('suit_handle', (0.3, 0.06, 0.1), (0, 0, 0.75), M['iron'], SC)
LT = empty('lantern', (0, 0, -50))
box('lant_glass', (0.3, 0.3, 0.38), (0, 0, 0), M['lampglass'], LT)
pyramid('lant_cap', 0.4, 0.2, (0, 0, 0.19), M['iron'], LT)
cyl('lant_ring', 0.08, 0.2, (0, 0, 0.38), M['iron'], 8, LT)
ll = bpy.data.lights.new('lant_light', 'POINT'); ll.energy = 0; ll.color = (1, 0.65, 0.3); ll.shadow_soft_size = 0.1
llo = bpy.data.objects.new('lant_light', ll); link(llo, LT)
# falling boulders (positions set per frame)
for i in range(10):
    ball(f'boulder{i}', 1.0, (0, 0, -300), M['stone_giant'], scale=(rnd.uniform(2, 4),) * 3, seg=10)

# ------------------------------------------------------------------ characters (Roblox style)
CH_M = {}
def cm(name, col, rough=0.7):
    if name not in CH_M: CH_M[name] = mat('c_' + name, col, rough)
    return CH_M[name]
SKIN = cm('skin', (0.98, 0.70, 0.48), 0.55); BLACK = cm('black', (0.01, 0.01, 0.012), 0.3)
GLINT = mat('glint', (1, 1, 1), 0.3, emit=(1, 1, 1), estr=1.5); MOUTH = cm('mouth', (0.12, 0.03, 0.03), 0.5)
SHOE = cm('shoe', (0.16, 0.10, 0.07))
# ---- painted-on toy faces, matching the reference short's style:
# small black oval eyes, thin dark brows, a thin smile line; talking opens a dark mouth with teeth and
# tongue; a scared look swaps the ovals for big white eyes with small pupils.
HEAD_R = 0.36
EYEW = mat('eyewhite', (0.92, 0.92, 0.90), 0.35); BROW = cm('brow', (0.06, 0.035, 0.025), 0.6)
TEETH = mat('teeth', (0.95, 0.94, 0.9), 0.35); TONGUE = cm('tongue', (0.75, 0.22, 0.25), 0.5)
def face_x(y, off=0.0):
    return math.sqrt(max(HEAD_R ** 2 - y * y, 0.0)) + off
def face_parts(name, neck, hc):
    for side in (1, -1):
        y = side * 0.13
        e = empty(name + f'_eyep{side}', (face_x(y), y, hc + 0.05), neck); e.rotation_euler = (0, 0, math.atan2(y, face_x(y)))
        ball(name + f'_eyeo{side}', 1.0, (0.004, 0, 0), BLACK, e, scale=(0.006, 0.085, 0.095), seg=24)    # outline of the white eye
        ball(name + f'_eyew{side}', 1.0, (0.008, 0, 0), EYEW, e, scale=(0.006, 0.075, 0.085), seg=24)
        ball(name + f'_eye{side}', 1.0, (0.012, 0, 0), BLACK, e, scale=(0.006, 0.034, 0.058), seg=20)     # oval / pupil
        by = side * 0.13
        b = empty(name + f'_browp{side}', (face_x(by, 0.004), by, hc + 0.17), neck); b.rotation_euler = (0, 0, math.atan2(by, face_x(by)))
        box(name + f'_brow{side}', (0.012, 0.11, 0.024), (0, 0, 0), BROW, b, bevel=0.008)
    # resting smile: a thin dark curve
    cu = bpy.data.curves.new(name + '_smilec', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.011; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); n = 9; sp.points.add(n - 1)
    for i in range(n):
        y = -0.085 + 0.17 * i / (n - 1)
        z = hc - 0.13 + 0.028 * (y / 0.085) ** 2
        sp.points[i].co = (face_x(y, 0.006), y, z, 1)
    so = bpy.data.objects.new(name + '_smile', cu); so.data.materials.append(BLACK); link(so, neck)
    # open mouth (scaled by how open it is)
    mo = empty(name + '_mouthp', (face_x(0, 0.0), 0, hc - 0.135), neck)
    ball(name + '_mouth', 1.0, (0.006, 0, 0), MOUTH, mo, scale=(0.006, 0.10, 0.07), seg=24)
    box(name + '_teeth', (0.006, 0.13, 0.024), (0.011, 0, 0.045), TEETH, mo)
    ball(name + '_tongue', 1.0, (0.01, 0, -0.036), TONGUE, mo, scale=(0.004, 0.06, 0.026), seg=16)
def make_char(name, shirt, pants, hair, style, scale=1.0):
    root = empty(name)
    hip = empty(name + '_hip', (0, 0, 0.9), root)
    torso = box(name + '_torso', (0.48, 0.92, 0.9), (0, 0, 0.45), shirt, hip, bevel=0.04)
    legs, arms = [], []
    for side in (1, -1):
        lp = empty(name + f'_legp{side}', (0, side * 0.23, 0.9), root)
        box(name + f'_leg{side}', (0.44, 0.44, 0.86), (0, 0, -0.43), pants, lp, bevel=0.035)
        box(name + f'_shoe{side}', (0.5, 0.46, 0.16), (0.03, 0, -0.80), SHOE, lp, bevel=0.03)
        legs.append(lp)
        ap = empty(name + f'_armp{side}', (0, side * 0.68, 0.82), hip)
        box(name + f'_arm{side}', (0.42, 0.42, 0.86), (0, 0, -0.38), shirt, ap, bevel=0.035)
        box(name + f'_hand{side}', (0.40, 0.40, 0.2), (0, 0, -0.74), SKIN, ap, bevel=0.03)
        arms.append(ap)
    neck = empty(name + '_neck', (0, 0, 0.92), hip)
    hc = 0.36
    # classic round toy head: a rounded upright cylinder with a painted-on face (reference style)
    hd = cyl(name + '_head', HEAD_R, 0.68, (0, 0, hc), SKIN, verts=40, parent=neck)
    bv = hd.modifiers.new('bev', 'BEVEL'); bv.width = 0.09; bv.segments = 4; bv.limit_method = 'ANGLE'
    face_parts(name, neck, hc)
    if style == 'milo':  # beanie + scarf
        box(name + '_hairb', (0.22, 0.80, 0.5), (-0.30, 0, hc + 0.10), hair, neck, bevel=0.04)
        box(name + '_beanie', (0.80, 0.80, 0.30), (-0.01, 0, hc + 0.39), cm('beanie', (0.95, 0.45, 0.08)), neck, bevel=0.06)
        box(name + '_bfold', (0.84, 0.84, 0.12), (-0.01, 0, hc + 0.27), cm('beanie2', (0.80, 0.33, 0.05)), neck, bevel=0.03)
        ball(name + '_pom', 0.14, (-0.05, 0, hc + 0.6), cm('pom', (0.95, 0.92, 0.85)), neck)
        box(name + '_scarf', (0.56, 0.96, 0.18), (0, 0, 0.84), cm('scarf', (0.85, 0.12, 0.12)), hip, bevel=0.04)
        box(name + '_scarft', (0.08, 0.22, 0.5), (0.26, -0.24, 0.6), cm('scarf', (0.85, 0.12, 0.12)), hip, bevel=0.02)
    elif style == 'greta':  # grey bun, glasses, long skirt, shawl
        box(name + '_hair', (0.80, 0.80, 0.16), (-0.02, 0, hc + 0.33), hair, neck, bevel=0.04)
        box(name + '_hairb', (0.22, 0.82, 0.6), (-0.33, 0, hc + 0.05), hair, neck, bevel=0.04)
        ball(name + '_bun', 0.2, (-0.25, 0, hc + 0.48), hair, neck)
        for side in (1, -1):   # round wire glasses, so her eyes show through
            y0 = side * 0.13; cu = bpy.data.curves.new(name + f'_lensc{side}', 'CURVE'); cu.dimensions = '3D'
            cu.bevel_depth = 0.009; cu.bevel_resolution = 2
            sp = cu.splines.new('POLY'); sp.points.add(23); sp.use_cyclic_u = True
            for i in range(24):
                a_ = 2 * math.pi * i / 24; y = y0 + 0.09 * math.cos(a_)
                sp.points[i].co = (face_x(y, 0.03), y, hc + 0.05 + 0.08 * math.sin(a_), 1)
            lo = bpy.data.objects.new(name + f'_lens{side}', cu); lo.data.materials.append(M['gold']); link(lo, neck)
        box(name + '_bridge', (0.015, 0.09, 0.016), (HEAD_R + 0.03, 0, hc + 0.07), M['gold'], neck)
        box(name + '_skirt', (0.62, 1.0, 0.85), (0, 0, -0.38), pants, hip, bevel=0.05)
        box(name + '_shawl', (0.58, 1.02, 0.4), (0, 0, 0.72), cm('shawl', (0.45, 0.2, 0.45)), hip, bevel=0.05)
    elif style == 'mom':
        box(name + '_hair', (0.80, 0.80, 0.18), (-0.02, 0, hc + 0.33), hair, neck, bevel=0.04)
        box(name + '_fringe', (0.12, 0.80, 0.12), (0.33, 0, hc + 0.29), hair, neck, bevel=0.03)
        box(name + '_hairb', (0.22, 0.82, 0.95), (-0.33, 0, hc - 0.05), hair, neck, bevel=0.04)
        for side in (1, -1):
            box(name + f'_hairs{side}', (0.55, 0.1, 0.55), (-0.06, side * 0.40, hc + 0.06), hair, neck, bevel=0.03)
    elif style == 'kid':
        box(name + '_hair', (0.78, 0.78, 0.2), (-0.02, 0, hc + 0.32), hair, neck, bevel=0.04)
        box(name + '_cap', (0.80, 0.80, 0.16), (-0.02, 0, hc + 0.44), cm('kidcap', (0.15, 0.45, 0.85)), neck, bevel=0.04)
        box(name + '_brim', (0.32, 0.70, 0.06), (0.50, 0, hc + 0.38), cm('kidcap', (0.15, 0.45, 0.85)), neck, bevel=0.02)
    else:  # folk: hat
        box(name + '_hair', (0.78, 0.78, 0.18), (-0.02, 0, hc + 0.32), hair, neck, bevel=0.04)
        if style == 'folkhat':
            box(name + '_hatb', (1.0, 1.0, 0.06), (0, 0, hc + 0.42), cm('felt', (0.2, 0.15, 0.1)), neck)
            box(name + '_hatt', (0.66, 0.66, 0.35), (0, 0, hc + 0.6), cm('felt', (0.2, 0.15, 0.1)), neck, bevel=0.04)
    root.scale = (scale,) * 3
    return root
make_char('milo', cm('jacket', (0.12, 0.42, 0.28)), cm('jeans', (0.14, 0.2, 0.38)), cm('mhair', (0.25, 0.14, 0.07)), 'milo')
make_char('greta', cm('gdress', (0.28, 0.18, 0.30)), cm('gskirt', (0.22, 0.12, 0.25)), cm('ghair', (0.78, 0.78, 0.8)), 'greta')
make_char('mom', cm('sweater', (0.85, 0.62, 0.15)), cm('mpants', (0.3, 0.22, 0.18)), cm('momhair', (0.3, 0.12, 0.06)), 'mom')
make_char('kid', cm('kshirt', (0.85, 0.25, 0.3)), cm('kpants', (0.15, 0.15, 0.3)), cm('khair', (0.1, 0.06, 0.03)), 'kid', 0.72)
FOLK_COL = [((0.5, 0.2, 0.15), 'folkhat'), ((0.2, 0.3, 0.55), 'folk'), ((0.55, 0.5, 0.2), 'folkhat'), ((0.3, 0.45, 0.3), 'folk'), ((0.6, 0.3, 0.5), 'folk'), ((0.35, 0.35, 0.38), 'folkhat')]
for i, (c, sty) in enumerate(FOLK_COL):
    make_char(f'folk{i}', cm(f'fs{i}', c), cm(f'fp{i}', (0.15, 0.13, 0.12)), cm(f'fh{i}', (rnd.uniform(0.05, 0.4), 0.08, 0.04)), sty)

# ------------------------------------------------------------------ camera + render settings
camd = bpy.data.cameras.new('Cam'); camd.lens = 35; camd.sensor_fit = 'AUTO'; camd.clip_start = 0.05; camd.clip_end = 6000
camd.dof.use_dof = True; camd.dof.aperture_fstop = 4.0
camo = bpy.data.objects.new('Cam', camd); link(camo); sc.camera = camo
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = 360; r.resolution_y = 640; r.resolution_percentage = 100
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 92
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 16; cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 8
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 4.0
cy.use_adaptive_sampling = True
r.use_persistent_data = True
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:
    print('look', e)
sc.render.film_transparent = False
meta = dict(houses=HOUSES, eyes=EYES)
json.dump(meta, open(os.path.splitext(BLEND)[0] + '_meta.json', 'w'))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
print('saved', BLEND, len(bpy.data.objects), 'objects')
