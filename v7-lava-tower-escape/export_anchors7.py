import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath='/home/user/render/scene_v7.blend')
sc=bpy.context.scene; cam=sc.camera
names=['Max_head','Zoe_head','Max','Zoe','Max_hand','Max_hand.001','Zoe_hand','Zoe_hand.001','Giant_head','Giant_hand','Giant_hand.001','spinhub','exit1','sign1','rule1','reach_tgt','lavaup']
names=[n for n in names if n in bpy.data.objects]
M=[];P=[];LENS=[];FD=[]
import sys; sys.path.insert(0,'/home/user/scripts'); import timemap
for f in range(1,timemap.NF+1):
    sc.frame_set(f)
    M.append(np.array(cam.matrix_world)); LENS.append(cam.data.lens); FD.append(cam.data.dof.focus_distance)
    P.append([list(bpy.data.objects[n].matrix_world.translation) for n in names])
np.savez('/home/user/render/anchors7.npz', M=np.array(M), lens=np.array(LENS), fd=np.array(FD), P=np.array(P), names=np.array(names))
print('names',len(names), cam.data.sensor_fit, cam.data.sensor_width)
