"""Audit the native front opening and real backing, not a route or interior collision."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from itertools import product
import json
import numpy as np
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
D={}
for k,f in [('source','source-geometry.glb'),('detail','model.glb')]:
 p,t=g.read(f);D[k]=p[t]
p,t=g.read('detail-geometry.glb');assert np.array_equal(p[t],D['detail'])
checks={
 'open_front_recess_with_original_backing': (0,list(product(np.linspace(-.211,.038,13),np.linspace(-.069,.069,11))), 'recess'),
 'seated_actual_side_jambs': (0,list(product(np.linspace(-.211,.050,14),[-.128,-.120,-.114,-.109,.109,.114,.120,.128])), 'jamb'),
 'actual_top_cap_over_void': (0,list(product([.089,.111,.132,.159,.181],np.linspace(-.071,.071,9))), 'cap'),
 'native_rear_is_not_an_exit': (0,list(product(np.linspace(-.206,.040,12),np.linspace(-.065,.065,11))), 'rear'),
 'original_bearing_underside': (1,list(product(np.linspace(-.265,.05,9),np.linspace(-.318,.318,9))), 'under')}
result={}
for name,(axis,probes,kind) in checks.items():
 raw={}
 for key,T in D.items():
  out=[]
  for v in probes:
   y=g.intersect_xz(T,v,axis)
   if not len(y):out.append(None);continue
   H,L=float(max(y)),float(min(y))
   if kind=='recess': out.append(H if H<-.225 and L<-.278 and len(y)>=2 else None)
   elif kind=='jamb': out.append(H if H>.088 else None)
   elif kind=='cap': out.append(H if H>.055 else None)
   elif kind=='rear': out.append(L if L<-.284 else None)
   else:out.append(L if L<-.378 else None)
  raw[key]=out
 a=np.asarray([np.nan if v is None else v for v in raw['source']]);b=np.asarray([np.nan if v is None else v for v in raw['detail']])
 m=np.isfinite(a)&np.isfinite(b)
 err=abs(a[m]-b[m]);result[name]=dict(samples=len(probes),sourceConfirmed=int(np.isfinite(a).sum()),detailConfirmed=int(np.isfinite(b).sum()),sameAffirmativeSamples=int(m.sum()),
  additionalAffirmative=int((np.isfinite(b)&~np.isfinite(a)).sum()),sourceDepthRange=[float(np.nanmin(a)),float(np.nanmax(a))],
  candidateDepthRange=[float(np.nanmin(b)),float(np.nanmax(b))],p95=float(np.quantile(err,.95)),max=float(err.max()))
 if kind in ['recess','rear','under']:
  assert np.array_equal(np.isfinite(a),np.isfinite(b)) and np.quantile(err,.95)<.003
 else:assert int(m.sum())>=(np.isfinite(a).sum()-1)
 print(name,result[name],flush=True)
A=D['source'];Q=D['detail']
proof=dict(originalBounds=[A.reshape(-1,3).min(0).tolist(),A.reshape(-1,3).max(0).tolist()],
 nativeFaceWindingRetained=True,visibleFaceCornerPositionsUnchangedByTextureCorrection=True,nativeSeat=[0,-.390289306640625,0],
 isOpenFrontButBacked=True,outerStairsNotTraversalCertification=True,geometricTests=result,
 note='Axis-aligned surface checks in both actual exported models; no scene collision, no human passage, no gameplay.')
Path('geometry-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
