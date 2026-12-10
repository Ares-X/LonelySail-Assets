"""Run with Blender Python; BVH checks the EXPORTED GLB positions, not the DCC source."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
p=argparse.ArgumentParser()
p.add_argument('asset',type=Path);p.add_argument('out',type=Path)
q=p.parse_args(sys.argv[sys.argv.index('--')+1:])
data=q.asset.read_bytes();L=int.from_bytes(data[12:16],'little')
j=json.loads(data[20:20+L]);raw=data[L+28:]
assert j['scenes'] and not j.get('extensionsRequired')
objects=j['meshes'];assert len(objects)==1 and len(objects[0]['primitives'])==1
assert objects[0]['extras']['targetNames']==['UpperCurl','LowerHook']
P=objects[0]['primitives'][0]
def get(i):
 a=j['accessors'][i];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
 dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
 def arr(idx,n,k,d,offset=0):
  v=j['bufferViews'][idx];return np.ndarray((n,k),dtype=d,buffer=raw,offset=v.get('byteOffset',0)+offset,strides=(v.get('byteStride',k*d.itemsize),d.itemsize))
 r=arr(a['bufferView'],a['count'],c,dt,a.get('byteOffset',0)).copy() if 'bufferView' in a else np.zeros((a['count'],c),dt)
 if s:=a.get('sparse'):
  ix=s['indices'];v=s['values'];dtype=np.dtype({5121:'u1',5123:'<u2',5125:'<u4'}[ix['componentType']]);ids=arr(ix['bufferView'],s['count'],1,dtype,ix.get('byteOffset',0)).ravel()
  r[ids]=arr(v['bufferView'],s['count'],c,dt,v.get('byteOffset',0))
 return r
X=get(P['attributes']['POSITION']).astype(np.float64)
F=get(P['indices']).reshape(-1,3)
A,B=[get(x['POSITION']).astype(np.float64) for x in P['targets']]
E=j['animations'];assert len(E)==1 and E[0]['name']=='Drift'
c,=E[0]['channels'];assert c['target']['path']=='weights'
s=E[0]['samplers'][c['sampler']];assert s['interpolation']=='LINEAR'
T=get(s['input']).ravel();K=get(s['output']).reshape(-1,2)
assert all(np.isfinite(X.ravel())) and all(np.isfinite(K.ravel()))
assert T[0]==0 and T[-1]==8 and np.all(np.diff(T)>0)
assert np.all(K[0]==K[-1]) and (np.abs(K)<=1).all()
assert np.max(np.abs(A))>.015 and np.max(np.abs(B))>.015
LA,LB=(np.linalg.norm(q,axis=1) for q in (A,B))
assert not ((LA>1e-6)&(LB>1e-6)).any()
xy=np.round(X,7)
_,weld,canon=np.unique(xy,axis=0,return_index=True,return_inverse=True)
seam_max=max(float(np.max(np.linalg.norm(m-m[weld][canon],axis=1))) for m in (A,B))
assert seam_max<1.e-6,seam_max
adj=[frozenset(canon[t]) for t in F]
active=np.where(np.max((LA+LB)[F],axis=1)>1e-8)[0]
activeFaces=F[active].tolist();faces=F.tolist()
def inter(v):
 v=v.tolist()
 t=BVHTree.FromPolygons(v,activeFaces,all_triangles=True,epsilon=0);all=BVHTree.FromPolygons(v,faces,all_triangles=True,epsilon=0)
 return {tuple(sorted((active[a],b))) for a,b in t.overlap(all) if adj[active[a]].isdisjoint(adj[b])}
base=inter(X)
edges=np.vstack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]))
edges=np.unique(np.sort(edges,axis=1),axis=0)
lengths=np.linalg.norm(X[edges[:,0]]-X[edges[:,1]],axis=1)
mask=(lengths>.00025)&((LA+LB)[edges].max(axis=1)>1e-8)
edge=edges[mask];length=lengths[mask]
head=(X[:,1]>.045)&(X[:,1]<.25)&(np.abs(X[:,0])<.15)&(X[:,2]>.18)
assert head.sum()>25
assert max(np.max(LA[head]),np.max(LB[head]))<1.e-7
peaks=[0.,0.];mr=[1.,1.];extra=[]
poses=list(K)+[(a,b)for a in (-1,0,1)for b in (-1,0,1)]
for h,(a,b) in enumerate(poses):
 Y=X+a*A+b*B;pair=inter(Y)-base
 if pair:extra.append((h,len(pair)))
 rat=np.linalg.norm(Y[edge[:,0]]-Y[edge[:,1]],axis=1)/length
 mr[0]=min(mr[0],float(rat.min()));mr[1]=max(mr[1],float(rat.max()))
 peaks[0]=max(peaks[0],abs(a)*LA.max());peaks[1]=max(peaks[1],abs(b)*LB.max())
report={'SHA256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'triangles':len(F),'positions':len(X),
        'posesChecked':len(poses),'restPairs':len(base),'newNonAdjacentPairsPoses':extra,'edgeRatioRange':mr,
        'duplicateSeamVertices':len(X)-len(weld),'maxSeamOffsetDiffM':seam_max,'fixedHeadSamples':int(head.sum()),
        'peakMeshDeltasM':peaks,'morphNames':objects[0]['extras']['targetNames'],'durationSeconds':8}
print(json.dumps(report,sort_keys=True));q.out.write_text(json.dumps(report,indent=2)+'\n')
assert not extra,extra
assert .70<mr[0] and mr[1]<1.30 and min(peaks)>.03
