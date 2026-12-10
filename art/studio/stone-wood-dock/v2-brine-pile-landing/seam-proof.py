"""Dense orthogonal measurement of real narrow seam and clear neighboring boards."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
import json, numpy as np
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
testZ=[.12,.13,.165,.18,.193,.209,.224]
grid=np.linspace(.094,.110,65)
def probe(fn):
 a,b=g.read(fn);m=a[b]
 samples=[]
 for z in testZ:
  raw=[g.intersect_xz(m,(x,z),1)for x in grid]
  open=np.array([len(v)==0 for v in raw])
  floor=np.array([bool(len(v)and max(v)>.028)for v in raw])
  i=np.flatnonzero(open)
  assert len(i)>1
  samples.append(dict(z=z,openExact=not len(g.intersect_xz(m,(.102,z),1)),
   spanLocal=[float(grid[i[0]]),float(grid[i[-1]])],openCount=int(open.sum()),
   profileOpen=open.tolist(),adjacentDeckSupports=[bool(floor[0]),bool(floor[-1])]))
 return samples
S=probe('source-geometry.glb');A=probe('model.glb')
worst=max(abs(x-y)for m,n in zip(S,A)for x,y in zip(m['spanLocal'],n['spanLocal']))
outside=0
for k,p in enumerate(S):
 for i,w in enumerate(A[k]['profileOpen']):
  if w and (grid[i]<p['spanLocal'][0]-.000501 or grid[i]>p['spanLocal'][1]+.000501):outside+=1
report=dict(source=S,detail=A,crossSectionSamplesPerRay=len(grid),probeSpacingLocal=float(grid[1]-grid[0]),
 exactNativeSeamHitsSource=sum(t['openExact'] for t in S),exactNativeSeamHitsDetail=sum(t['openExact'] for t in A),
 adjacentHardDeckEndpointSupports=sum(sum(t['adjacentDeckSupports'])for t in A),largestEdgeShiftLocal=worst,
 introducedOpenOutsideHalfMillimeterNativeSeamNeighborhood=outside,
 note='Orthogonal seven cross sections only. Renderer asset, not collision/navigation surface.')
Path('seam-proof.json').write_text(json.dumps(report,indent=2)+'\n')
print({k:v for k,v in report.items() if k not in ['source','detail']})
assert report['exactNativeSeamHitsSource']==report['exactNativeSeamHitsDetail']==7
assert report['adjacentHardDeckEndpointSupports']==14 and outside==0 and worst<=.00051
