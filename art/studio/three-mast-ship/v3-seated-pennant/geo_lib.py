
import sys,json,struct,hashlib
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
def load(a):
 s=Path(a).read_bytes();n=struct.unpack_from('<I',s,12)[0];g=json.loads(s[20:20+n]);b=memoryview(s)[28+n:]
 def attr(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
  dt=np.dtype({5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
  k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
  return np.ndarray((a['count'],k),dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize))
 p=g['meshes'][0]['primitives'][0];v=attr(p['attributes']['POSITION']).astype('f8');f=attr(p['indices']).reshape(-1,3)
 return v,f,g,hashlib.sha256(s).hexdigest()
def topology(v,f):
 w=np.unique(np.round(v*1e6).astype('i8'),axis=0,return_inverse=True)[1]
 g=coo_matrix((np.ones(len(f)*3,dtype=bool),(w[f].ravel(),w[f[:,[1,2,0]]].ravel())),shape=(w.max()+1,)*2)
 return connected_components(g,directed=False)[1][w[f[:,0]]]
def dot(a,b):return np.sum(a*b,axis=-1)
def nearest_seg(P,S,T):
 d=T-S;t=np.clip(np.divide(dot(P-S,d),dot(d,d),out=np.zeros(len(d)),where=dot(d,d)>0),0,1)
 return S+t[:,None]*d
def tri_bary(P,t):
 a=t[:,0];u=t[:,1]-a;v=t[:,2]-a;w=P-a
 aa=dot(u,u);ab=dot(u,v);bb=dot(v,v);au=dot(u,w);bu=dot(v,w)
 d=aa*bb-ab*ab
 x=np.divide(au*bb-bu*ab,d,out=np.full(len(d),np.nan),where=d>1e-26)
 y=np.divide(bu*aa-au*ab,d,out=np.full(len(d),np.nan),where=d>1e-26)
 return a+x[:,None]*u+y[:,None]*v, (x>=0)&(y>=0)&(x+y<=1)
def tpoint(P,t):
 q,inn=tri_bary(P,t)
 opts=np.vstack([q[None],*[nearest_seg(P,t[:,k],t[:,(k+1)%3])[None] for k in range(3)]])
 dist=np.sum((opts-P)**2,axis=2)
 dist[0,~inn]=np.inf
 which=np.argmin(dist,axis=0)
 return opts[which,np.arange(len(t))]
def edgecross(A,B,t):
 start=t[:,0];u=t[:,1]-start;v=t[:,2]-start;n=np.cross(u,v)
 tau=np.divide(dot(n,start-A),dot(n,B-A),out=np.full(len(t),np.nan),where=np.abs(dot(n,B-A))>1e-24)
 P=A+tau[:,None]*(B-A);_, inside=tri_bary(P,t)
 return (tau>=0)&(tau<=1)&inside,P
def nline(A,B,C,D):
 u=B-A;v=D-C;w=A-C
 aa=dot(u,u);ab=dot(u,v);bb=dot(v,v);au=dot(u,w);bu=dot(v,w)
 d=aa*bb-ab*ab
 x=np.divide(ab*bu-bb*au,d,out=np.full(len(d),np.nan),where=d>1e-26)
 y=np.divide(aa*bu-ab*au,d,out=np.full(len(d),np.nan),where=d>1e-26)
 ok=(x>=0)&(x<=1)&(y>=0)&(y<=1)
 return A+x[:,None]*u,C+y[:,None]*v,ok
def exact(v,f,chosen):
 F=v[f];a=np.flatnonzero(chosen);b=np.flatnonzero(~chosen)
 af,bf=np.unique(f[a]),np.unique(f[b]);ds,j=cKDTree(v[bf]).query(v[af],k=1)
 iv=np.argmin(ds); upper=ds[iv]; best=upper; pa=v[af[iv]];pb=v[bf[j[iv]]]
 ai,bi=-1,-1
 bl,bh=F[b].min(1), F[b].max(1)
 al,ah=F[a].min((0,1)), F[a].max((0,1))
 def aabb(al,ah,bl,bh):return np.sqrt(np.sum(np.maximum(0,np.maximum(al-bh,bl-ah))**2,axis=1))
 bb=aabb(al,ah,bl,bh)<=upper
 b,bl,bh=b[bb],bl[bb],bh[bb]; pairs=0
 for i in a:
  t=F[i]; ii=b[aabb(t.min(0),t.max(0),bl,bh)<=best+1e-11]
  if not len(ii): continue
  U=F[ii]; T=np.broadcast_to(t,U.shape);pairs+=len(ii)
  def note(P,Q,ok=None):
   nonlocal best,pa,pb,ai,bi
   d=np.sqrt(dot(P-Q,P-Q))
   if ok is not None: d[~ok]=np.inf
   i0=np.argmin(d)
   if d[i0]<=best:
    best=d[i0]; ai=int(i);bi=int(ii[i0]);pa=P[i0];pb=Q[i0]
  for k in range(3):
   P=T[:,k];Q=U[:,k];note(P,tpoint(P,U));note(tpoint(Q,T),Q)
   inside,I=edgecross(P,T[:,(k+1)%3],U);note(I,I,inside)
   inside,I=edgecross(Q,U[:,(k+1)%3],T);note(I,I,inside)
   for m in range(3):
    P1,Q1,ok=nline(P,T[:,(k+1)%3],U[:,m],U[:,(m+1)%3]);note(P1,Q1,ok)
 return {'distanceM':float(best),'witnessPennant':pa.tolist(),'witnessShip':pb.tolist(),'face':ai,'restFace':bi,'vertexUpperBoundM':float(upper),'candidatePairs':pairs}

