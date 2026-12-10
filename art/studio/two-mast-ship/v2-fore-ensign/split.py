"""Extract the one proven detached cloth island from immutable Meshopt-decoded source."""
import json,struct
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
import numpy as np
from scipy.spatial import cKDTree
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
d,b=g.glb('source-geometry.glb')
p,n,uv,t=(g.arr(d,b,i)for i in range(4));t=t.reshape(-1,3)
with np.load('components.npz') as w: comp=w['face'];area=w['area']
match=comp==151
F=np.unique(t[match]);B=np.unique(t[~match])
assert int(match.sum())==12544 and len(F)==6525 and (p[F,0]>.138).all()
assert len(np.intersect1d(F,B))==0
def write_mesh(fn,ix):
 points=np.unique(ix.ravel());P=p[points];N=n[points];U=uv[points]
 T=np.searchsorted(points,ix).astype('<u4').ravel()
 gl={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],
 'nodes':[{'name':fn,'mesh':0}],'meshes':[{'name':fn,'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2},'indices':3}]}],
 'accessors':[],'bufferViews':[],'buffers':[]}
 out=bytearray()
 for i,(a,k,ty) in enumerate(((P,5126,'VEC3'),(N,5126,'VEC3'),(U,5126,'VEC2'),(T,5125,'SCALAR'))):
  gl['bufferViews'].append(dict(buffer=0,byteOffset=len(out),byteLength=a.nbytes,target=34963 if i==3 else 34962))
  x=dict(bufferView=i,componentType=k,type=ty,count=len(a))
  if i==0:x.update(min=P.min(0).tolist(),max=P.max(0).tolist())
  gl['accessors'].append(x);out.extend(a.tobytes())
 gl['buffers']=[{'byteLength':len(out)}];s=json.dumps(gl,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
 Path(fn+'.glb').write_bytes(struct.pack('<4sII',b'glTF',2,28+len(s)+len(out))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(out),b'BIN\0')+out)
write_mesh('source-hull',t[~match & (area>1e-11)]);write_mesh('source-flag',t[match & (area>1e-11)])
flag=p[F];h=p[B];mast=h[(h[:,1]>.24)&(h[:,1]<.365)&(h[:,0]>.112)&(h[:,0]<.140)&(abs(h[:,2])<.013)]
pins=[]
for target in [.273,.310,.344]:
 S=flag[(abs(flag[:,1]-target)<.002)&(flag[:,0]<.150)]
 M=mast[abs(mast[:,1]-target)<.006]
 ds,ids=cKDTree(M).query(S)
 j=np.argmin(ds)
 pins.append(dict(mast=M[ids[j]].tolist(),luff=S[j].tolist(),distance=float(ds[j]),y=target))
source=dict(sourceHash='d16ce8b5f0eaea606bb09c30a70ba5fc57c2e97cdba577dc678893ed4254f588',
 independentIslandFaces=int(match.sum()),independentIslandWeldVertices=int(len(F)),sharedVerticesBetweenFlagAndBody=0,
 rawFootprintMin=p.min(0).tolist(),rawFootprintMax=p.max(0).tolist(),knownOriginalPinSpacing=pins,excludedZeroArea=int((area<=1e-11).sum()),
 axis='+X bow length, +Y up, +Z transverse',bodyAndSailRemainFused=True)
Path('split-proof.json').write_text(json.dumps(source,indent=2)+'\n')
print(source)
