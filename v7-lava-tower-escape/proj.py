import numpy as np
A=np.load('/home/user/render/' + __import__('os').environ.get('ANCH','anchors.npz') + ''); W,H=1080,1920
names=list(A['names']); IDX={n:i for i,n in enumerate(names)}
def project(f, pts):
    """f: 0-based frame; pts (n,3) world -> (x,y,depth) pixels at 1080x1920"""
    M=A['M'][f]; Minv=np.linalg.inv(M); pts=np.atleast_2d(pts)
    pc=(Minv[:3,:3]@pts.T).T+Minv[:3,3]
    z=-pc[:,2]; fpx=A['lens'][f]/36.0*max(W,H)
    x=W/2+pc[:,0]*fpx/np.maximum(z,1e-3); y=H/2-pc[:,1]*fpx/np.maximum(z,1e-3)
    return np.stack([x,y,z],1), fpx
def obj(f,name): return A['P'][f][IDX[name]]
