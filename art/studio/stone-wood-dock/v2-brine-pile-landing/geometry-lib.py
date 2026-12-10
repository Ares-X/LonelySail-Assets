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
