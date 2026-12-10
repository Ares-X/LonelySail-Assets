"""Verify the actual source's gray placeholder samples are physical planks, not a gap."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from itertools import product
import numpy as np, json, io
from PIL import Image
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
def atlas(src,d,b,k):
 if src:return np.asarray(Image.open(Path(k)).convert('RGB'))
 t=d['images'][k]['bufferView'];q=d['bufferViews'][t];off=q.get('byteOffset',0)
 return np.asarray(Image.open(io.BytesIO(b[off:off+q['byteLength']])).convert('RGB'))
def inspect(f,source,v):
 d,b=g.glb(f);q=d['meshes'][0]['primitives'][0];t=g.arr(d,b,q['indices']).reshape(-1,3)
 A=g.arr(d,b,q['attributes']['POSITION'])[t];U=g.arr(d,b,q['attributes']['TEXCOORD_0'])[t]
 C=atlas(source,d,b,'source-base.jpg' if source else 0);M=atlas(source,d,b,'source-orm.jpg' if source else 2)
 a,b,c=A.transpose((1,0,2));B,D=b-a,c-a
 den=B[:,0]*D[:,2]-B[:,2]*D[:,0];ok=abs(den)>1e-10;rev=np.zeros_like(den);rev[ok]=1/den[ok]
 r=[]
 for x,z in v:
  xx,zz=x-a[:,0],z-a[:,2]
  u=(xx*D[:,2]-zz*D[:,0])*rev;w=(zz*B[:,0]-xx*B[:,2])*rev
  keep=(u>=-1e-7)&(w>=-1e-7)&(u+w<=1.0000001)&ok
  y=a[:,1]+u*B[:,1]+w*D[:,1];I=np.flatnonzero(keep);j=I[np.argmax(y[I])];assert .032<y[j]<.057
  uv=np.clip(U[j,0]+u[j]*(U[j,1]-U[j,0])+w[j]*(U[j,2]-U[j,0]),0,1)
  def at(A):
   h,b,_=A.shape;i,j=np.round(uv*[b-1,h-1]).astype(int);return A[j,i].tolist()
  r.append(dict(x=x,z=z,visibleTopY=float(y[j]),albedoRGB=at(C),rough=at(M)[1],metal=at(M)[2]))
 return r
Q=list(product([-.40,-.31,-.21,-.10],[.06,.135,.21]))
F=list(product([-.40,-.31,-.21,-.10],[-.145,-.182,-.213]))
R=dict(originalExpectedGrayDeck=inspect('source-geometry.glb',True,Q),originalNeighborWood=inspect('source-geometry.glb',True,F),repairedDeck=inspect('model.glb',False,Q))
R['medianMetalLookup']={k:float(np.median([r['metal']for r in v]))for k,v in R.items()}
assert R['medianMetalLookup']['originalExpectedGrayDeck']>105
assert R['medianMetalLookup']['originalNeighborWood']<10
assert R['medianMetalLookup']['repairedDeck']<2
Path('placeholder-proof.json').write_text(json.dumps(R,indent=2)+'\n')
print(R['medianMetalLookup'])
