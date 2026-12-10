"""Measure native opening depths and distinguish apparent dark panels from the mesh."""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import json
import numpy as np
from PIL import Image
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
p,t=g.read('source-geometry.glb');Q=p[t]
U,ids=np.unique(np.round(p,5),axis=0,return_inverse=True)
w=ids[t];e=np.sort(w[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1)
edges,ct=np.unique(e,axis=0,return_counts=True)
cc,labels=connected_components(coo_matrix((np.ones(len(edges)),(edges[:,0],edges[:,1])),shape=(len(U),len(U))).tocsr(),directed=False)
source=dict(tris=len(t),rawVertices=len(p),positionWelded=len(U),distinctTopologyComponents=int(cc),boundaryEdges=int((ct==1).sum()),nonmanifoldEdges=int((ct>2).sum()),largestWeldedVertexComponents=sorted(np.bincount(labels).tolist(),reverse=True)[:12],dimensions=[p.min(0).tolist(),p.max(0).tolist()])
tests={}
for ax,w0,w1 in [(0,-.515,.515),(2,-.36,.36)]:
 Y=np.linspace(.51,-.51,141);X=np.linspace(w0,w1,145)
 v=np.asarray(([g.intersect_xz(Q,(y,x)if ax==0 else (x,y),ax)for y in Y for x in X]),dtype=object)
 img=np.zeros((141,145,3),dtype='u1')
 for sign in [-1,1]:
  for j,h in enumerate(v):
   if len(h)==0:color=[20,37,43]
   else:
    d=int(np.clip((max(np.asarray(h)*sign)+.48)/.97*243+5,0,255))
    color=[d,d,d] if min(h)<max(h)-.002 else [d,min(255,d+21),d]
   img[j//145,j%145]=color
  Image.fromarray(img).resize((725,705)).save(f'diagnostic-depth-{ax}-{sign}.png')
 tests[str(ax)]={'samples':len(v),'emptyWholeAxis':sum(len(h)==0 for h in v),'singleDepth':sum(0<len(h) and max(h)-min(h)<.002 for h in v)}
Path('source-audit.json').write_text(json.dumps(dict(source=source,orthogonalFullDepth=tests),indent=2, default=lambda v:int(v))+'\n')
print(source)
