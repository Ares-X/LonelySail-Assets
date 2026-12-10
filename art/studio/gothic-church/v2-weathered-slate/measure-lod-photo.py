"""Compare the actual fixed-view distance tier under identical light."""
from PIL import Image
import numpy as np
import json
from pathlib import Path
def read(p): return np.asarray(Image.open(p).convert('RGB'),np.float32)
def profile(reference,other,r=None):
 assert reference.shape==other.shape==(780,920,3)
 bg=reference[45,45];a=np.max(abs(reference-bg),axis=-1)>6;b=np.max(abs(other-bg),axis=-1)>6
 match=a&b;err=abs(reference-other).max(-1)
 if r is not None:
  x0,y0,x1,y1=r; match=match[y0:y1,x0:x1];err=err[y0:y1,x0:x1]
 pixels=err[match]
 return dict(pixelPairs=int(match.sum()),meanMaxRgb255=float(pixels.mean()),p95MaxRgb255=float(np.quantile(pixels,.95)))
ref,after=read('detail-transition.png'),read('distance-transition.png')
results=dict(fixedCamera='transition neutral',wholeOverlap=profile(ref,after),roofPrimaryRoi=[425,290,485,322],roof=profile(ref,after,[425,290,485,322]))
for name,loc in [('inherited_atlas_trial','candidate-far-atlas'),('vertex_color_trial','candidate-far-vertex'),('normal_only_trial','candidate-far-normal')]:
 f=Path(loc,'distance-transition.png')
 if f.exists():results[name]=dict(wholeOverlap=profile(ref,read(f)),roof=profile(ref,read(f),results['roofPrimaryRoi']))
assert results['roof']['p95MaxRgb255']<=7 and results['roof']['meanMaxRgb255']<4
Path('distance-photo-proof.json').write_text(json.dumps(results,indent=2)+'\n')
