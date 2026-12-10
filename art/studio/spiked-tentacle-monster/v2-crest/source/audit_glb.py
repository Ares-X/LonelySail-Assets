"""Run with Blender Python; BVH checks the EXPORTED GLB positions, not the DCC source."""
import argparse,hashlib,json,struct,sys,math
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
assert objects[0]['extras']['targetNames']==['SpineCrest']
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
A=get(P['targets'][0]['POSITION']).astype(np.float64)
an=get(P['targets'][0]['NORMAL']).astype(np.float64)
E=j['animations'];assert len(E)==1 and E[0]['name']=='Crest'
c,=E[0]['channels'];assert c['target']['path']=='weights'
s=E[0]['samplers'][c['sampler']];assert s['interpolation']=='LINEAR'
T=get(s['input']).ravel();K=get(s['output']).ravel()
assert np.isfinite(X).all() and np.isfinite(A).all() and np.isfinite(an).all() and np.isfinite(K).all()
assert T[0]==0 and T[-1]==7 and np.all(np.diff(T)>0) and len(T)==211
assert K[0]==0 and K[-1]==0 and K.min()>=-.301 and K.max()<=1
LA=np.linalg.norm(A,axis=1)
xy=np.round(X,7)
_,weld,canon=np.unique(xy,axis=0,return_index=True,return_inverse=True)
seam_max=float(np.max(np.linalg.norm(A-A[weld][canon],axis=1)))
assert seam_max<1.e-6,seam_max
adj=[frozenset(canon[t])for t in F]
faces=F.tolist()
active=np.where(LA[F].max(axis=1)>1e-8)[0]
activeFaces=F[active].tolist()
def inter(v):
 v=v.tolist()
 t=BVHTree.FromPolygons(v,activeFaces,all_triangles=True,epsilon=0);all=BVHTree.FromPolygons(v,faces,all_triangles=True,epsilon=0)
 return {tuple(sorted((active[a],b)))for a,b in t.overlap(all)if adj[active[a]].isdisjoint(adj[b])}
original=inter(X)
edges=np.vstack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]))
edges=np.unique(np.sort(edges,axis=1),axis=0)
lengths=np.linalg.norm(X[edges[:,0]]-X[edges[:,1]],axis=1)
mask=(lengths>.00025)&(LA[edges].max(axis=1)>1e-8)
edge=edges[mask];length=lengths[mask]
crown=(X[:,0]>.27)&(X[:,1]>.118)&(X[:,2]>-.14)
core=(X[:,0]<.15)|(X[:,2]<-.14)
assert crown.sum()>20 and max(LA[core])==0
assert float(LA[crown].max())>.025
crown_edge=(length>.00040)&crown[edge].all(axis=1)
assert crown_edge.sum()>15
normal=lambda v:np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]])
baseNormals=normal(X);area=np.linalg.norm(baseNormals,axis=1)*.5
actualZero=int((area<=1e-13).sum())
assert actualZero==0,actualZero
tri=F[active]
baseNormals=baseNormals[active];norm0=np.linalg.norm(baseNormals,axis=1)
take=norm0>3e-8
angles=1.;crownratio=[1.,1.]
mr=[1.,1.];extra=[];flips=[]
poses=list(K)+list(np.linspace(-.3,1.,81))
for h,w in enumerate(poses):
 Y=X+w*A
 pair=inter(Y)-original
 if pair:extra.append((h,len(pair)))
 rat=np.linalg.norm(Y[edge[:,0]]-Y[edge[:,1]],axis=1)/length
 mr[0]=min(mr[0],float(rat.min()));mr[1]=max(mr[1],float(rat.max()))
 cr=rat[crown_edge];crownratio[0]=min(crownratio[0],float(cr.min()));crownratio[1]=max(crownratio[1],float(cr.max()))
 n=np.cross(Y[tri[:,1]]-Y[tri[:,0]],Y[tri[:,2]]-Y[tri[:,0]])
 proj=(n[take]*baseNormals[take]).sum(axis=1)/(np.linalg.norm(n[take],axis=1)*norm0[take])
 angles=min(angles,float(proj.min()))
 if (proj<0).any():flips.append((h,int((proj<0).sum())))
report={'SHA256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'triangles':len(F),'positions':len(X),
        'posesChecked':len(poses),'restPairsInAnimatedSurface':len(original),'newNonAdjacentPairsPoses':extra,'edgeRatioRange':mr,
        'crownEdgeRatioRange':crownratio,'faceFlipPoses':flips,'minimumNormalCosine':angles,'zeroAreaFaces':actualZero,
        'duplicateSeamVertices':len(X)-len(weld),'maxSeamOffsetDiffM':seam_max,'fixedCoreSamples':int(core.sum()),
        'peakCrownDeltaM':float(LA[crown].max()),'peakMeshDeltaM':float(LA.max()),'morphNames':objects[0]['extras']['targetNames'],'durationSeconds':7}
print(json.dumps(report,sort_keys=True));q.out.write_text(json.dumps(report,indent=2)+'\n')
assert not extra and not flips,(extra,flips)
assert .71<mr[0] and mr[1]<1.29 and .87<crownratio[0] and crownratio[1]<1.15,report
