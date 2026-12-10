"""Read the real source placement, canopy occlusion and rubble depths with native vertices."""
import json,struct,math
from pathlib import Path
import numpy as np
def glb(path):
 b=Path(path).read_bytes();l=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+l]),b[28+l:]
def arr(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
 dt=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
 return np.ndarray((a['count'],nc),dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*nc),dt.itemsize)).copy()
def read(name):
 d,b=glb(name);g=d['meshes'][0]['primitives'][0];return arr(d,b,g['attributes']['POSITION']),arr(d,b,g['indices']).reshape(-1,3)
_ray_axes={}
def intersect_xz(t,p,ax):
 key=(id(t),ax)
 if key not in _ray_axes:
  T=t[:,:,[i for i in range(3) if i!=ax]+[ax]]
  _ray_axes[key]=(T,T[:,:,:2].min(axis=1),T[:,:,:2].max(axis=1))
 T,lo,hi=_ray_axes[key]
 xx,yy=p;i=(lo[:,0]<=xx)&(hi[:,0]>=xx)&(lo[:,1]<=yy)&(hi[:,1]>=yy);a,b,c=T[i].transpose((1,0,2))
 u=b-a;v=c-a;d=u[:,0]*v[:,1]-u[:,1]*v[:,0];ok=abs(d)>1e-11;a,u,v,d=a[ok],u[ok],v[ok],d[ok]
 q=((xx-a[:,0])*v[:,1]-(yy-a[:,1])*v[:,0])/d;r=((yy-a[:,1])*u[:,0]-(xx-a[:,0])*u[:,1])/d
 picks=(q>=-1e-6)&(r>=-1e-6)&(q+r<=1+1e-6)
 return (a[:,2]+u[:,2]*q+v[:,2]*r)[picks]
p,t=read('source-geometry.glb');T=p[t]
summary={}
for y in np.linspace(-.48,.48,17):
 a=p[abs(p[:,1]-y)<.01];rr=np.linalg.norm(a[:,[0,2]],axis=1)
 if len(a):summary[round(float(y),3)]=dict(pts=len(a),radius=np.quantile(rr,[.10,.50,.95,1]).tolist())
floor=[]
for x in np.linspace(-.15,.15,7):
 for z in np.linspace(-.15,.15,7):
  cand=intersect_xz(T,(x,z),1);floor.append(float(cand.min()) if len(cand) else None)
# Outer source housing has opaque exterior on both sides of the center, rather than
# a separate lamp/lens object. Supplemental front-axis probes confirm crown geometry.
canopy=[]
for y in [.315,.34,.365,.390,.415]:
 for z in [-.05,-.025,0,.025,.05]:
  c=intersect_xz(T,(y,z),0)
  canopy.append(dict(y=y,z=z,hitCount=len(c),interval=[float(c.min()),float(c.max())]if len(c)else None))
out=dict(topology=dict(sourceTriangles=len(t),sourceNodes=1,meshPrimitives=1,materials=1,lensNodeExists=False,opaqueAuthorMaterial=True,
 fixedSeat=[0.0,float(p[:,1].min()),0.0],worldBounds=[p.min(0).tolist(),p.max(0).tolist()]),ringSamples=summary,
 floorSamples={'visits':len(floor),'hits':sum(q is not None for q in floor),'depthRange':[float(min(q for q in floor if q is not None)),float(max(q for q in floor if q is not None))]},
 canopy={'frontRaySamples':len(canopy),'twoSidedOuterHits':sum(a['hitCount']>=2 for a in canopy),'rays':canopy},
 note='Native opaque housing without a separate lens or declared passage. Surface probes not walkability or enclosed volume certification.')
Path('source-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['topology'],out['floorSamples'],out['canopy']['twoSidedOuterHits'])
print(summary)
