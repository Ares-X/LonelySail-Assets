"""Separate physical native roof/rubble/original-depth verification for both shipping meshes."""
import json
from pathlib import Path
from itertools import product
import numpy as np
# source-audit also verifies source seat, crown and raw physical dimensions.
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('source_audit','source-audit.py');src=module_from_spec(spec);spec.loader.exec_module(src)
T={}
for name in ['source-geometry.glb','model.glb','model-lod.glb']:
 p,t=src.read(name);T[name]=p[t]
checks={
 'slab_underside':(1,list(product(np.linspace(-.15,.15,7),np.linspace(-.15,.15,7))),min),
 'opaque_crown_walls':(0,list(product([.315,.34,.365,.39,.415],[-.05,-.025,0,.025,.05])),max),
 'radial_tower_and_lime_spalls_X':(0,list(product(np.linspace(-.425,.445,26),np.linspace(-.209,.209,14))),max),
 'radial_tower_and_lime_spalls_Z':(2,list(product(np.linspace(-.209,.209,14),np.linspace(-.425,.445,26))),max)
}
res={}
for k,(a,samples,policy) in checks.items():
 A={}
 for name,data in T.items():
  projected=np.array([policy(p) if len(p) else np.nan for p in (src.intersect_xz(data,v,a) for v in samples)])
  A[name]=projected
 srcX=A['source-geometry.glb'];results={}
 for tier in ['model.glb','model-lod.glb']:
  x=A[tier];valid=np.isfinite(srcX)&np.isfinite(x);d=abs(srcX[valid]-x[valid])
  results[tier]={'paired':int(valid.sum()),'rawSourceHits':int(np.isfinite(srcX).sum()),'targetExtraHits':int((~np.isfinite(srcX)&np.isfinite(x)).sum()),
   'rms':float(np.sqrt(np.mean(d*d))),'p95':float(np.quantile(d,.95)),'max':float(d.max()),'depthExcursionsOver.03':int((d>.03).sum())}
 res[k]=results
Path('geometry-proof.json').write_text(json.dumps(res,indent=2)+'\n')
print(res)
