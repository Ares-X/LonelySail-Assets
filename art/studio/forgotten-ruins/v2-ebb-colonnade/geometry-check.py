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
from itertools import product
import sys
pe,te=read('source-geometry.glb');base=pe[te]
levels=[]
for x in np.linspace(-.33,.33,9):
 row=[]
 for z in np.linspace(-.28,.28,9):
  ys=intersect_xz(base,(x,z),1);row.append(round(float(ys.min()),7) if len(ys) else None)
 levels.append(row)
print('Extent:',pe.min(0).tolist(),pe.max(0).tolist(),'source tris',len(te),flush=True)
for x,r in zip(np.linspace(-.33,.33,9),levels): print(round(float(x),3),r,flush=True)
if 'source' in sys.argv: sys.exit()
T={'source':base}
for n,p in [('detail','model.glb'),('distance','model-lod.glb')]:
 a,b=read(p);T[n]=a[b]
check={
 'underside':(1,list(product(np.linspace(-.33,.33,9),np.linspace(-.28,.28,9))),min),
 'upper stones and open paths':(1,list(product(np.linspace(-.455,.455,32),np.linspace(-.36,.36,28))),max),
 'positive z pillar depth':(2,list(product(np.linspace(-.465,.465,27),np.linspace(-.192,.226,19))),max),
 'negative x stone depth':(0,list(product(np.linspace(-.192,.226,19),np.linspace(-.373,.373,25))),min),
}
r={}
seat={'datum':[0.,-.2072601318359375,0.],'lowestSourceY':float(pe[:,1].min()),'closedSolidCertification':False,
 'startLocalX':-.33,'endLocalX':.33,'startLocalZ':-.28,'endLocalZ':.28,
 'sourceFootHeights9x9':levels,'cutSubstrateRemainsNative':True}
for name,(axis,probes,pol) in check.items():
 data={}
 for tier,q in T.items():
  cache=_ray_axes
  h=[]
  for point in probes:
   a=intersect_xz(q,point,axis)
   h.append(pol(a) if len(a) else np.nan)
  data[tier]=np.asarray(h)
 u=data['source'];r[name]={'probeCount':len(probes),'sourceHits':int(np.isfinite(u).sum()),'tiers':{}}
 for k in ['detail','distance']:
  a=data[k];valid=np.isfinite(a)&np.isfinite(u);d=abs(a[valid]-u[valid])
  r[name]['tiers'][k]={'pairedHits':int(valid.sum()),'extraHits':int((~np.isfinite(u)&np.isfinite(a)).sum()),
   'p95':float(np.quantile(d,.95)),'max':float(d.max()),'excursionsBeyond.025':int((d>.025).sum())}
 print(name,r[name],flush=True)
Path('geometry-proof.json').write_text(json.dumps(dict(originalSource=seat,depth=r),indent=2)+'\n')
for tier,f,g in [('detail','model.glb','detail-geometry.glb'),('distance','model-lod.glb','distance-geometry.glb')]:
 aa,s=read(f);bb,u=read(g);assert np.array_equal(s,u)
 delta=np.linalg.norm(aa-bb,axis=1);changed=delta>1e-6
 cut=(abs(bb[:,0]+.4899292)<.00165)|(abs(bb[:,2]+.39489746)<.00165)|(abs(bb[:,2]-.39477539)<.00165)
 assert not np.any(changed&~cut)
 a,b=aa[s],bb[u];x,y=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
 zero=np.linalg.norm(x,axis=1)<1e-11
 flipped=(np.sum(x*y,axis=1)<-1e-19)&~zero
 assert not np.any(zero|flipped)
 r.setdefault('scopedPlaneEdits',{})[tier]=dict(displaced=int(changed.sum()),nonCropVerticesDisplaced=int((changed&~cut).sum()),largestDisplacement=float(delta.max()),faceWindingFlips=int(flipped.sum()),zeroArea=int(zero.sum()))
Path('geometry-proof.json').write_text(json.dumps(dict(originalSource=seat,depth=r),indent=2)+'\n')
