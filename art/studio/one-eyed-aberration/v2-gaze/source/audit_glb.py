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
assert objects[0]['extras']['targetNames']==['CorneaYaw','CorneaPitch']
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
Normal=get(P['attributes']['NORMAL']).astype(np.float64)
F=get(P['indices']).reshape(-1,3)
A,B=[get(x['POSITION']).astype(np.float64) for x in P['targets']]
NA,NB=[get(x['NORMAL']).astype(np.float64) for x in P['targets']]
assert np.isfinite(X).all() and np.isfinite(Normal).all() and np.isfinite(NA).all() and np.isfinite(NB).all()
assert abs(np.linalg.norm(Normal,axis=1)-1).max()<1.e-6
E=j['animations'];assert len(E)==1 and E[0]['name']=='Survey'
c,=E[0]['channels'];assert c['target']['path']=='weights'
s=E[0]['samplers'][c['sampler']];assert s['interpolation']=='LINEAR'
T=get(s['input']).ravel();K=get(s['output']).reshape(-1,2)
assert T[0]==0 and T[-1]==9 and len(T)==163 and np.all(np.diff(T)>0)
assert np.all(K[0]==0) and np.all(K[-1]==0) and (np.linalg.norm(K,axis=1)<=1).all()
LA,LB=(np.linalg.norm(v,axis=1) for v in (A,B))
radius=np.linalg.norm((X-[-.00529734,.06810206,0])[:,:2],axis=1)
in_eye=(radius<.078001)&(X[:,2]>.462999)
assert (A[~in_eye]==0).all() and (B[~in_eye]==0).all()
assert (NA[~in_eye]==0).all() and (NB[~in_eye]==0).all()
front=(radius<.034)&(X[:,2]>.48)
assert front.sum()>4
assert (A[front,0]>.004).all() and (B[front,1]>.004).all()
sel=np.flatnonzero((LA+LB)>1e-8)
assert len(sel)>20
xy=np.round(X,7)
_,weld,canon=np.unique(xy,axis=0,return_index=True,return_inverse=True)
seam_max=max(float(np.max(np.linalg.norm(m-m[weld][canon],axis=1))) for m in (A,B))
assert seam_max==0,seam_max
adj=[frozenset(canon[t])for t in F]
active=np.where(np.max((LA+LB)[F],axis=1)>1e-8)[0]
activeFaces=F[active].tolist();faces=F.tolist()
def check_inter(v):
 v=v.tolist()
 t=BVHTree.FromPolygons(v,activeFaces,all_triangles=True,epsilon=0)
 all=BVHTree.FromPolygons(v,faces,all_triangles=True,epsilon=0)
 return {tuple(sorted((active[a],b)))for a,b in t.overlap(all)if adj[active[a]].isdisjoint(adj[b])}
base=check_inter(X)
edges=np.vstack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]))
edges=np.unique(np.sort(edges,axis=1),axis=0)
lengths=np.linalg.norm(X[edges[:,0]]-X[edges[:,1]],axis=1)
mask=(lengths>.00020)&((LA+LB)[edges].max(axis=1)>1e-8)
edge=edges[mask];length=lengths[mask]
tri=F[active]
def normals(d):
 return np.cross(d[tri[:,1]]-d[tri[:,0]],d[tri[:,2]]-d[tri[:,0]])
bn=normals(X); valid=np.linalg.norm(bn,axis=1)>4e-8
t=bn[valid];nl=np.linalg.norm(t,axis=1)
poses=list(K)+[r*np.array([math.cos(a),math.sin(a)])for r in (.5,.75,1)for a in np.linspace(0,2*math.pi,65)[:-1]]
# Sample the manual gaze unit disk at three magnitudes in addition to every delivered timeline key.
changes=[];mr=[1.,1.];ar=[1.,1.];flip=0;min_cos=1.
for h,(a,b) in enumerate(poses):
 Y=X+a*A+b*B
 add=check_inter(Y)-base
 if add:changes.append((h,len(add)))
 rat=np.linalg.norm(Y[edge[:,0]]-Y[edge[:,1]],axis=1)/length
 mr[0]=min(mr[0],float(rat.min()));mr[1]=max(mr[1],float(rat.max()))
 newN=normals(Y)[valid];d=np.linalg.norm(newN,axis=1)
 ag=d/nl;ar[0]=min(ar[0],float(ag.min()));ar[1]=max(ar[1],float(ag.max()))
 cosine=(newN*t).sum(axis=1)/(d*nl);flip+=int((cosine<0).sum());min_cos=min(min_cos,float(cosine.min()))
report={'SHA256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'triangles':len(F),'positions':len(X),
    'posesChecked':len(poses),'restPairsInAnimatedArea':len(base),'newNonAdjacentPairsPoses':changes,
    'edgeRatioRange':mr,'faceAreaRatioRange':ar,'minimumNormalCosine':min_cos,'faceFlips':flip,'movedVertices':len(sel),
    'duplicateSeamVertices':len(X)-len(weld),'maxSeamOffsetMeters':seam_max,'fixedOutsidePatch':int((~in_eye).sum()),
    'centerVertices':int(front.sum()),'peakMeshDeltasM':[float(LA.max()),float(LB.max())],
    'morphNames':objects[0]['extras']['targetNames'],'durationSeconds':9}
print(json.dumps(report,sort_keys=True));q.out.write_text(json.dumps(report,indent=2)+'\n')
assert not changes,changes
assert flip==0
assert .66<mr[0] and mr[1]<1.34 and .57<ar[0] and ar[1]<1.45,report
assert min(float(LA.max()),float(LB.max()))>.006
