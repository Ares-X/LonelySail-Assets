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
assert objects[0]['extras']['targetNames']==['FlukePitch','PortTrim','StarboardTrim']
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
A,B,C=[get(x['POSITION']).astype(np.float64) for x in P['targets']]
N=get(P['attributes']['NORMAL']).astype(np.float64)
assert np.isfinite(X).all() and np.isfinite(N).all()
assert abs(np.linalg.norm(N,axis=1)-1).max()<1.e-6
for t in P['targets']:assert np.isfinite(get(t['NORMAL'])).all()
an=j['animations'];assert len(an)==1 and an[0]['name']=='GlideTrimDemo'
ch,=an[0]['channels'];assert ch['target']['path']=='weights'
s=an[0]['samplers'][ch['sampler']];assert s['interpolation']=='LINEAR'
T=get(s['input']).ravel();K=get(s['output']).reshape(-1,3)
assert T[0]==0 and T[-1]==10 and len(T)==201 and np.all(np.diff(T)>0)
assert np.all(K[0]==0) and np.all(K[-1]==0) and (abs(K)<=1).all()
D=np.array([np.linalg.norm(x,axis=1) for x in (A,B,C)])
assert ((D>1e-8).sum(axis=0)<=1).all()
assert (A[X[:,2]>=-.163]==0).all()
assert (B[X[:,0]>=-.069]==0).all()
assert (C[X[:,0]<=.069]==0).all()
head=X[:,2]>.26
body=(X[:,2]>.265)|(np.abs(X[:,0])<.069)&(X[:,2]>-.163)
assert (D[:,body]==0).all() and head.sum()>100
assert D[0].max()>.026 and min(D[1].max(),D[2].max())>.014
assert abs(D[1].max()-D[2].max())<.0015
welded=np.round(X,7)
_,weld,canon=np.unique(welded,axis=0,return_index=True,return_inverse=True)
seam=max(float(np.linalg.norm(x-x[weld][canon],axis=1).max())for x in(A,B,C))
assert seam==0,seam
adj=[frozenset(canon[t])for t in F]
active=np.where(D.max(axis=0)[F].max(axis=1)>1e-8)[0];af=F[active];FT=F.tolist()
AF=af.tolist()
def pairs(v):
 v=v.tolist()
 a=BVHTree.FromPolygons(v,AF,all_triangles=True,epsilon=0);b=BVHTree.FromPolygons(v,FT,all_triangles=True,epsilon=0)
 return {tuple(sorted((active[m],n)))for m,n in a.overlap(b)if adj[active[m]].isdisjoint(adj[n])}
orig=pairs(X)
edges=np.vstack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]));edges=np.unique(np.sort(edges,axis=1),axis=0)
lengths=np.linalg.norm(X[edges[:,0]]-X[edges[:,1]],axis=1)
keep=(lengths>.00016)&(D.max(axis=0)[edges].max(axis=1)>1e-8)
edges=edges[keep];lengths=lengths[keep]
def faceNormals(x,f):
 return np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
norm=faceNormals(X,af);baseNorm=np.linalg.norm(norm,axis=1);valid=baseNorm>8e-8
zero=int((np.linalg.norm(faceNormals(X,F),axis=1)<2e-13).sum())
budget=[1.,1.];angle=1.;errors=[];flips=[]
def trim(p,r):return np.array([.72*p,np.clip(.73*p-.57*r,-1,1),np.clip(.73*p+.57*r,-1,1)])
manual=[(a,b,c)for a in(-1,0,1)for b in(-1,0,1)for c in(-1,0,1)]
runtime=[trim(p,r) for p in np.linspace(-1,1,9)for r in np.linspace(-1,1,9)]
for i,(a,b,c) in enumerate([*K,*manual,*runtime]):
 Y=X+a*A+b*B+c*C
 extra=pairs(Y)-orig
 if extra:errors.append((i,len(extra)))
 edgeRatios=np.linalg.norm(Y[edges[:,0]]-Y[edges[:,1]],axis=1)/lengths
 budget=[min(budget[0],float(edgeRatios.min())),max(budget[1],float(edgeRatios.max()))]
 v=faceNormals(Y,af)[valid]
 n=(norm[valid]*v).sum(axis=1)/(np.linalg.norm(v,axis=1)*baseNorm[valid]);angle=min(angle,float(n.min()))
 if (n<0).any():flips.append((i,int((n<0).sum())))
report={'SHA256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'triangles':len(F),'positions':len(X),
 'posesChecked':len(K)+len(manual)+len(runtime),'restPairsInAnimatedRegion':len(orig),'newPairsPoses':errors,'faceFlipPoses':flips,
 'edgeRatioRange':budget,'minimumNormalCosine':angle,'zeroAreaFaces':zero,'fixedHeadSamples':int(head.sum()),
 'fixedBodySamples':int(body.sum()),'duplicateSeamVertices':len(X)-len(weld),'maxSeamOffsetM':seam,
 'peakMeshDeltasM':D.max(axis=1).tolist(),'morphNames':objects[0]['extras']['targetNames'],'durationSeconds':10}
print(json.dumps(report,sort_keys=True));q.out.write_text(json.dumps(report,indent=2)+'\n')
assert not errors and not flips and zero==0,(errors,flips,zero)
assert .72<budget[0] and budget[1]<1.28,budget
