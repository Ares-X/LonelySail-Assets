"""Inspect resolved stock spars and sails from exact geometric orthographic rays."""
import math
import numpy as np
from mathutils.bvhtree import BVHTree
from data import extract,accessor

ANGLES=(0.,180.,35.,145.,-38.,220.)
Y_VALUES=np.linspace(-.193,.460,307)
H_VALUES=np.linspace(-.53,.53,441)

def base(path):
    g,d=extract(path);p=g['meshes'][0]['primitives'][0]
    X=accessor(g,d,p['attributes']['POSITION']).astype('f8');F=accessor(g,d,p['indices']).reshape(-1,3)
    assert len(g['meshes'])==1 and len(g['meshes'][0]['primitives'])==1
    return X,F,BVHTree.FromPolygons(X.tolist(),F.tolist(),all_triangles=True,epsilon=0)

def view_rays(angle):
    a=math.radians(angle);ax=math.cos(a);az=math.sin(a)
    t=(-ax,0,-az)
    rays=np.empty((len(Y_VALUES),len(H_VALUES),3),dtype='f8')
    rays[:,:,0]=(1.85*ax-az*H_VALUES)[None,:]
    rays[:,:,2]=(1.85*az+ax*H_VALUES)[None,:]
    rays[:,:,1]=Y_VALUES[:,None]
    return rays,t

def scan(bvh,angle,Witness=False):
    rays,d=view_rays(angle)
    H,W=rays.shape[:2]
    if Witness:
        P=np.empty((H,W,3),dtype='f4')
    hits=np.zeros((H,W),dtype=bool)
    for i,row in enumerate(rays):
        for j,o in enumerate(row):
            f=bvh.ray_cast(o,d,3.7)
            if f[0] is not None:
                hits[i,j]=True
                if Witness:P[i,j]=f[0]
    thin=np.zeros_like(hits)
    boundary=np.zeros_like(hits)
    for i,row in enumerate(hits):
        e=np.diff(np.r_[False,row,False].astype('i1'))
        for l,r in zip(np.flatnonzero(e==1),np.flatnonzero(e==-1)):
            boundary[i,l]=True;boundary[i,r-1]=True
            if r-l<=5:thin[i,l:r]=True
    shifted=np.zeros_like(hits);shifted[:-1]=hits[1:]
    boundary|=(hits&~shifted)
    shifted[1:]=hits[:-1];shifted[0]=False
    boundary|=(hits&~shifted)
    if Witness:
        points=P[thin|boundary]
        return hits,thin,points
    return hits,thin
