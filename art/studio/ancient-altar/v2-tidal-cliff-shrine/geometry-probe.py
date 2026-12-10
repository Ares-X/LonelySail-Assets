# Fast independent first-hit calculation in the X/Y plane, using the actual shipped positions.
from pathlib import Path
from itertools import product
import sys,json,struct,numpy as np
base=Path.cwd()
def streams(path):
 b=Path(path).read_bytes();l=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+l]);payload=b[28+l:]
 pr=d['meshes'][0]['primitives'][0]
 def read(i,n):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
  ty=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
  off=v.get('byteOffset',0)+a.get('byteOffset',0)
  return np.ndarray((a['count'],n),ty,buffer=payload,offset=off,strides=(v.get('byteStride',n*ty.itemsize),ty.itemsize))
 p=read(pr['attributes']['POSITION'],3);i=read(pr['indices'],1).reshape((-1,3))
 return p[i]
class Relief:
 def __init__(self,tris):
  tris=tris[:,:,[2,1,0]];self.t=tris
  self.lo=tris[:,:,:2].min(axis=1);self.hi=tris[:,:,:2].max(axis=1)
 def scan(self,pts):
  item=[]
  for x,y in pts:
   t=self.t[(self.lo[:,0]<=x)&(self.hi[:,0]>=x)&(self.lo[:,1]<=y)&(self.hi[:,1]>=y)]
   if not len(t):item.append(np.nan);continue
   a,b,c=t.transpose(1,0,2).astype(float)
   ab=b-a;ac=c-a
   det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];keep=abs(det)>1e-12
   a,ab,ac,det=a[keep],ab[keep],ac[keep],det[keep]
   u=((x-a[:,0])*ac[:,1]-(y-a[:,1])*ac[:,0])/det;v=((y-a[:,1])*ab[:,0]-(x-a[:,0])*ab[:,1])/det
   z=a[:,2]+u*ab[:,2]+v*ac[:,2];ok=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
   item.append(np.max(z[ok]) if np.any(ok) else np.nan)
  return np.array(item)
def compare(a,b,pts):
 v=np.abs(a-b);fin=np.isfinite(v)
 return {'rays':len(pts),'hitsInBoth':int(fin.sum()),'nearOrFarUnpairedMiss':int((np.isfinite(a)&~np.isfinite(b)).sum()),'rms':float(np.sqrt(np.mean(v[fin]**2))),'median':float(np.median(v[fin])),'p95':float(np.quantile(v[fin],.95)),'max':float(v[fin].max()),'throughSurfaceSlips':[[*map(float,xy),float(i),float(j)]for xy,i,j in zip(pts,a,b)if np.isfinite(i+j) and abs(i-j)>.05]}
pts=list(product(np.linspace(-.29,.29,25),np.linspace(-.251,.202,28)))
a=Relief(streams(base/'source-geometry.glb')).scan(pts)
report={}
for arg in sys.argv[1:] or ['.']:
 d=Path(arg);b=Relief(streams(d/'model.glb')).scan(pts);c=Relief(streams(d/'model-lod.glb')).scan(pts)
 report[arg]={'oldVsDetail':compare(a,b,pts),'detailVsDistance':compare(b,c,pts)}
print(json.dumps(report,indent=2))
