"""Recover silhouette-critical coordinates from stock masts, spars, rigging and sail edges."""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig_profiles import base,scan,ANGLES
source,out=map(Path,sys.argv[sys.argv.index('--')+1:])
x,f,m=base(source)
assert len(f)==931450
pts=[]
for t in ANGLES:
    owned,thin,p=scan(m,t,True)
    pts.append(p)
# Retain the actual WebGL-facing outer hull, sail and sparse ropes in pitched views.
for raw in ([0,0,2.4],[2.2,.71,1.6],[2.4,0,0],[0,0,-2.4],[-1.56,.64,-2.0],[2.2,.56,1.6]):
    forward=np.array(raw,dtype='f8');forward/=np.linalg.norm(forward)
    horizontal=np.cross(np.array([0.,1.,0.]),forward);horizontal/=np.linalg.norm(horizontal)
    up=np.cross(forward,horizontal)
    d=tuple(-forward)
    u=np.linspace(-.55,.55,433);v=np.linspace(-.49,.48,355)
    origins=1.85*forward+u[None,:,None]*horizontal+v[:,None,None]*up
    rays=np.full((len(v),len(u),3),np.nan,dtype='f4')
    hit=np.zeros(rays.shape[:2],dtype=bool)
    for i,row in enumerate(origins):
        for j,p0 in enumerate(row):
            q=m.ray_cast(p0,d,3.7)
            if q[0] is not None:rays[i,j]=q[0];hit[i,j]=True
    z=np.pad(hit,1)
    borders=hit & ~(z[:-2,1:-1]&z[2:,1:-1]&z[1:-1,:-2]&z[1:-1,2:])
    pts.append(rays[borders])
P=np.unique(np.round(np.concatenate(pts,axis=0),5),axis=0)
assert 14000<len(P)<145000,len(P)
np.save(out,P.astype('<f4'))
print(json.dumps({'views':ANGLES,'sourceOutlineAndThinPoints':len(P),'pitchedSceneViews':6,
  'projectionPitchM':1.06/440,'minimumSourceRigY':-.193},sort_keys=True))
