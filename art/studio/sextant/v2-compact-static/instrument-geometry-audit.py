"""Measure a source-limb circle and physically test an unmodified forward index-arm envelope."""
import json,math
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
sr=np.load('measured-source.npz');pos=sr['pos'];tri=sr['tri']
f=np.array([.914,.404,-.046]);f/=np.linalg.norm(f);right=np.cross([0,1,0],f);right/=np.linalg.norm(right);up=np.cross(f,right)
M=np.vstack([right,up,f]);pts=pos@M.T
x,y,z=pts.T
pairs=[]
for k in np.arange(-.30,.292,.012):
 m=(abs(x-k)<.009)&(y<-.19)&(z>.25)
 if m.any(): pairs.append(pts[np.where(m)[0][np.argmin(y[m])]])
outline=np.array(pairs)
def residual(t):
 return np.linalg.norm(outline[:,:2]-t[:2],axis=1)-t[2]
q=least_squares(residual,[-.07,.03,.5],loss='soft_l1',f_scale=.003).x
T=pts[tri];lo=T[:,:,:2].min(1);hi=T[:,:,:2].max(1)
def ranges(x,y):
 t=T[(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)]
 if not len(t):return []
 a,b,c=t.transpose(1,0,2);ab=b-a;ac=c-a;det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
 v=abs(det)>1e-12
 det=det[v];ab,ac,a=ab[v],ac[v],a[v]
 u=((x-a[:,0])*ac[:,1]-(y-a[:,1])*ac[:,0])/det
 v=((y-a[:,1])*ab[:,0]-(x-a[:,0])*ab[:,1])/det
 ok=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1.00000001)
 vals=a[:,2]+u*ab[:,2]+v*ac[:,2]
 vals=np.unique(np.round(vals[ok],7));return vals.tolist()
# The outer limb has a face tilted slightly relative to measured nominal frame normal.
# Read from physically sourced surfaces, not expected UV ticks.
alpha=np.linspace(-29,41,71);armR=q[2]-.0175
limb=[]
for t in alpha:
 j=math.radians(t)
 a=q[0]+armR*math.sin(j);b=q[1]-armR*math.cos(j)
 s=ranges(a,b)
 if s:limb.append([t,s[-1]])
depth=np.array(limb)[:,1];front=float(np.quantile(depth,.95))
nearOffset=.009;half=.006
axes=[];total=0
for t in alpha:
 j=math.radians(t);d=(math.sin(j),-math.cos(j));trans=(math.cos(j),math.sin(j))
 maxFront=-99.;blocked=0;witness=None
 for rr in np.linspace(.017,armR-.028,42):
  for ww in [-.011,0.,.011]:
   xy=q[:2]+rr*np.array(d)+ww*np.array(trans)
   s=ranges(*xy);total+=1
   if not s:continue
   if s[-1]>maxFront:
    maxFront=s[-1];witness=[float(rr),float(ww),s]
   target=front+nearOffset
   pair=any(s[i]<target+half and s[i+1]>target-half for i in range(0,len(s)-1,2))
   collision=pair or any(abs(v-target)<half for v in s)
   blocked+=collision
 axes.append({'trialAngleDeg':float(t),'projectedDepthMaximum':maxFront,'armEnvelopeCollisions':int(blocked),'nearestBlockWitness':witness})
limits=[row['projectedDepthMaximum'] for row in axes]
data=dict(
 basis=M.tolist(),limbCircle=q.tolist(),limbFitSourceSamples=len(pairs),limbFitResidualP95=float(np.quantile(abs(residual(q)),.95)),
 limbDepthRange=[float(depth.min()),float(depth.max())],trialAngles=[float(alpha[0]),float(alpha[-1])],
 permittedStrokeIsProven=False,scope='Illustrative planar arm without optical/rig claims; unmodified old source frame',
 armSamples=total,assumedArmWidth=.022,assumedThickness=half*2,estimatedNominalRailDepth=front,desiredArmDepthAboveLimb=nearOffset,
 onTopPlaneBlockingAngles=sum(row['armEnvelopeCollisions']>0 for row in axes),definiteBlockingExamples=[row for row in axes if row['armEnvelopeCollisions']>0][::7],maximumSourceOutboard=max(limits),
 zeroClipOuterClearanceDepth=max(limits)+half+.003,minimumProposedLimbStandoff=max(limits)+half+.003-front,
 widestPublicContourSourceBounds=[pos.min(0).tolist(),pos.max(0).tolist()])
Path('instrument-geometry-proof.json').write_text(json.dumps(data,indent=2)+'\n')
print({k:v for k,v in data.items() if k not in ['basis','definiteBlockingExamples']})
