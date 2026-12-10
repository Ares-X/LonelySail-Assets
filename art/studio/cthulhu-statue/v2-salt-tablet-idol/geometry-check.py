"""Strict local geometric evidence, not game collider/walkability or literary interpretation."""
import json,runpy,hashlib,numpy as np
from pathlib import Path
from scipy.ndimage import gaussian_filter
g=runpy.run_path('geometry-lib.py')
def exact(file):
 p,t=g['read'](file)
 return p,t
def raster(p,t,box,size):
 box=np.array(box,'f8');size=np.array(size,'i4')
 lo=np.array(box[0]); span=np.array(box[1])-lo
 A=p[t]
 # Exclude hands / wings / background from tablet face using its actual depth band.
 good=(A[:,:,:2].max(1)>box[0]).all(1)&(A[:,:,:2].min(1)<box[1]).all(1)
 center=A[:,:,2].mean(1);good&=(center>.186)&(center<.233)
 A=A[good];xy=(A[:,:,:2]-lo)/span*(size-1);z=A[:,:,2]
 depth=np.full((size[1],size[0]),-1,'f4')
 for (a,b,c),(z0,z1,z2) in zip(xy,z):
  x0,y0=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
  x1,y1=np.minimum(size-1,np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
  if x0>x1 or y0>y1:continue
  u,v=b-a,c-a;D=u[0]*v[1]-u[1]*v[0]
  if abs(D)<1e-11:continue
  Y,X=np.ogrid[y0:y1+1,x0:x1+1]
  t=((X-a[0])*v[1]-(Y-a[1])*v[0])/D;s=((Y-a[1])*u[0]-(X-a[0])*u[1])/D
  zz=z0+t*(z1-z0)+s*(z2-z0);buf=depth[y0:y1+1,x0:x1+1]
  c=(t>=-1e-6)&(s>=-1e-6)&(t+s<=1.000001)&(zz>buf)
  buf[c]=zz[c]
 return depth
files=['source-geometry.glb','model.glb'];p,t=map(list,zip(*map(exact,files)))
A,B=[raster(x,z,[[-.130,-.382],[.122,-.162]],(229,207))for x,z in zip(p,t)]
ok=(A>0)&(B>0); delta=np.abs(A[ok]-B[ok])
# Depressed bands are chosen from source, not estimated from color. Coherent
# grooves are compared with their Gaussian local relief reference surfaces.
D0=gaussian_filter(np.where(ok,A,.224),2.65)-np.where(ok,A,.224)
D1=gaussian_filter(np.where(ok,B,.224),2.65)-np.where(ok,B,.224)
include=ok.copy();include[:7]=include[-7:]=False;include[:,:7]=include[:,-7:]=False
G0=(D0>.00185)&include;G1=(D1>.0015)&include
groove=dict(count=int(G0.sum()),retained=int((G0&G1).sum()),recall=float((G0&G1).sum()/G0.sum()),candidateVsSourceCorrelation=float(np.corrcoef(D0[include],D1[include])[0,1]))
assert ok.sum()>.998*ok.size and np.quantile(delta,.95)<.0013, (ok.sum(),np.quantile(delta,.95))
assert groove['count']>110 and groove['recall']>.88 and groove['candidateVsSourceCorrelation']>.93,groove
ray=g['intersect_xz']
zlists=[]
# Intersect actual wing skin and original clear surrounds.
for side in [-1,+1]:
 sets=[]
 for q,I in zip(p,t):
  S=q[I]; j=(S[:,:,1].min(1)<.335)&(S[:,:,1].max(1)>.125)
  if side==1:j&=S[:,:,0].max(1)>.238
  else:j&=S[:,:,0].min(1)<-.235
  sets.append(S[j])
 for x in np.linspace(.258,.334,8)*side:
  for y in np.linspace(.135,.325,13):
   state=[]
   for J in sets:
    a=ray(J,(x,y),2);v=a[(a>-.28)&(a<-.065)];state.append(float(max(v))if len(v)else None)
   zlists.append(state)
 ray.__globals__['_ray_axes'].clear()
wingSame=sum((a is None)==(b is None) for a,b in zlists)
wingboth=[abs(a-b)for a,b in zlists if a is not None and b is not None]
assert wingSame>=204 and len(wingboth)>100 and np.quantile(wingboth,.95)<.002
bases=[]
for q,I in zip(p,t):
 S=q[I]; S=S[S[:,:,1].min(1)<-.492];ray.__globals__['_ray_axes'].clear()
 bases.append([min(ray(S,(x,z),1),default=np.nan)for x in np.linspace(-.175,.175,9)for z in np.linspace(-.153,.153,9)])
assert np.isfinite(bases).all()
br=np.abs(np.subtract(*bases));assert max(br)<.00021
result=dict(
 exactCandidateSHA256=hashlib.sha256(Path("model.glb").read_bytes()).hexdigest(),
 tablet=dict(paired=int(ok.sum()),possible=int(ok.size),absoluteDepthErrorPercentile=[float(np.quantile(delta,k))for k in [.5,.95,.99,1]],nativeIncisedPixelEvidence=groove), 
 wings=dict(agreeingNativeSurfacePresence=wingSame,comparisonProbes=len(zlists),bothPhysicallyPresent=len(wingboth),depthP95=float(np.quantile(wingboth,.95))),
 plinth=dict(underSurfaceSourceAndCandidateProbeMatches=81,maximumDelta=float(max(br)),allRelativeToOriginalLocalUnits=True), 
 note='Exact static triangles, not a walking route, gameplay collision, source-language interpretation, or resonance effect.')
Path('geometry-proof.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
