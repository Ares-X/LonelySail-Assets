from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import numpy as np, json
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
d,b=g.glb('source-geometry.glb');p,n,uv,t=(g.arr(d,b,i)for i in range(4));t=t.reshape(-1,3)
Q=p[t];c=Q.mean(1);a=.5*np.linalg.norm(np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]),axis=1)
raw={}; out={}
for eps in [1e-6,1e-5,3e-5]:
 U,ids=np.unique(np.rint(p/eps).astype('i4'),axis=0,return_inverse=True);W=ids[t];e=W[:,[0,1,1,2,2,0]].reshape(-1,2)
 E=coo_matrix((np.ones(len(e),dtype='u1'),(e[:,0],e[:,1])),shape=(len(U),len(U))).tocsr();cnt,l=connected_components(E,directed=False)
 tag=l[ids];faces=tag[t[:,0]];sizes=np.bincount(faces,minlength=cnt);areas=np.bincount(faces,weights=a,minlength=cnt)
 L=[]
 for j in np.argsort(sizes)[::-1][:110]:
  i=faces==j
  if not np.any(i):continue
  P=Q[i].reshape(-1,3);low,hi=P.min(0).tolist(),P.max(0).tolist()
  L.append(dict(id=int(j),tri=int(i.sum()),area=float(areas[j]),min=low,max=hi,center=np.average(c[i],axis=0,weights=np.maximum(a[i],1e-16)).tolist()))
 out[str(eps)]={'welded':len(U),'islands':int(cnt),'top':L}
 print(eps,len(U),cnt,[(x['id'],x['tri']) for x in L[:16]],flush=True)
 if eps==1e-5:np.savez('components.npz',face=faces,area=a)
Path('source-topology.json').write_text(json.dumps(out,indent=2)+'\n')
print('zero area',int((a<1e-11).sum()),flush=True)
