import sys, time, os
t0 = time.time()
exec(open('/home/user/scripts/scene7_base.py').read())
exec(open('/home/user/scripts/scene7_main.py').read())
if os.environ.get('NOCAM') != '1':
    exec(open('/home/user/scripts/camera7.py').read())
sc = bpy.context.scene
for mname in ('ember', 'torch', 'teal', 'sign_red', 'white', 'edge', 'pad', 'laser', 'portal', 'exit_g', 'window', 'screen'):
    M[mname].cycles.emission_sampling = 'NONE'
lava.cycles.emission_sampling = 'NONE'
statics = [o for o in sc.objects if o.type == 'MESH' and o.parent is None and o.animation_data is None and o.name != 'lava']
bpy.ops.object.select_all(action='DESELECT')
for o in statics: o.select_set(True)
bpy.context.view_layer.objects.active = statics[0]
bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
print('joined', len(statics))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = 16; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 0
sc.cycles.volume_bounces = 0; sc.cycles.transparent_max_bounces = 2
sc.cycles.blur_glossy = 1.0; sc.cycles.sample_clamp_indirect = 5.0
sc.render.use_persistent_data = True
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = 50
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = '/home/user/render/frames7/f'
bpy.ops.wm.save_as_mainfile(filepath=os.environ.get('BLEND', '/home/user/render/scene_v7.blend'))
print('saved', time.time() - t0)
