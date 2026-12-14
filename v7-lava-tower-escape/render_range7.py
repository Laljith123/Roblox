import bpy, sys, time, os
a = sys.argv[sys.argv.index('--')+1:]
f0, f1, thr = int(a[0]), int(a[1]), int(a[2])
bpy.ops.wm.open_mainfile(filepath=os.environ.get('BLEND','/home/user/render/scene.blend'))
sc=bpy.context.scene
sc.render.resolution_x=int(os.environ.get('RW','720')); sc.render.resolution_y=int(os.environ.get('RH','1280')); sc.render.resolution_percentage=100; sc.cycles.samples=int(os.environ.get('SPP','8')); sc.cycles.denoising_quality='BALANCED'
sc.render.threads_mode='FIXED'; sc.render.threads=thr
os.makedirs('/home/user/render/frames7', exist_ok=True)
rng = range(f0, f1+1) if len(a) < 4 else range(f1, f0-1, -1)
for f in rng:
    out=f'/home/user/render/frames7/f{f:04d}.png'
    if os.path.exists(out): continue
    sc.frame_set(f); sc.render.filepath=out; t=time.time()
    bpy.ops.render.render(write_still=True)
    print('DONE', f, round(time.time()-t,1), flush=True)
