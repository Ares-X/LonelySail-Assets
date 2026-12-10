import json,struct,hashlib,io
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
SRC='d884664fca06516c16621aa20d56f9c80a059aa66e892ffee65c8e00035b72a0'
b=Path('game/model.glb').read_bytes(); assert hashlib.sha256(b).hexdigest()==SRC
l=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+l]);data=b[l+28:]
def blob(v):
 a=d['bufferViews'][v];x=a.get('byteOffset',0);return data[x:x+a['byteLength']]
def acc(i,n,dtype):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];q=np.dtype(dtype)
 return np.ndarray((a['count'],n),dtype=q,buffer=blob(a['bufferView']),offset=a.get('byteOffset',0),strides=(v.get('byteStride',q.itemsize*n),q.itemsize)).copy()
pos=acc(0,3,'<f4');n=acc(1,3,'<f4');u=acc(2,2,'<f4');tri=acc(3,1,'<u2').reshape(-1,3)
for name,im in zip(['source-normal.jpg','source-color.jpg','source-orm.png'],d['images']):Path(name).write_bytes(blob(im['bufferView']))
for mod in [500000,40000,12000]:
 v,row=np.unique(np.round(pos*mod).astype(int),axis=0,return_inverse=True)
 a=row[tri].ravel();b=row[tri[:,[1,2,0]]].ravel()
 N,cc=connected_components(coo_matrix((np.ones_like(a), (a,b)),shape=(len(v),len(v))),directed=False)
 c=cc[row[tri[:,0]]];h=np.bincount(c);print('mod',mod,'vertices',len(v),'components',N,'triangle counts',sorted(h,reverse=True)[:15],flush=True)
 if mod==40000:
  for sel in np.argsort(h)[-10:][::-1]:
   coords=pos[np.unique(tri[c==sel])];print(int(h[sel]),coords.min(0).round(3),coords.max(0).round(3))
t=pos[tri];cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1);A=cross/np.maximum(area[:,None],1e-16)
c=t.mean(1)
good=c[:,0]>.02
U,S,_=np.linalg.svd((A[good]*area[good,None]).T,full_matrices=False)
print('frame region normal modes',U.T.round(4).tolist(), S.tolist())
for q in [0,.10,.22,.40]:
 part=pos[pos[:,0]>q];_,s,V=np.linalg.svd(part-part.mean(0),full_matrices=False)
 print('pos region x>',q,len(part),part.mean(0).round(4),s.tolist(),V.round(4).tolist())
np.savez('measured-source.npz',pos=pos,normal=n,uv=u,tri=tri)
