"""Check all browser archive poses against native nearby ship geometry and fitted ties."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
import numpy as np
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
D,B=g.glb('model.glb')
raw=json.load(open('build-proof.json'));assert len(D['meshes'])==3
def model(j):
 p=D['meshes'][j]['primitives'][0]
 return g.arr(D,B,p['attributes']['POSITION']),g.arr(D,B,p['indices']).reshape(-1,3)
H,J=model(0);Flag,I=model(1);Tie,L=model(2);pivot=np.asarray(D['nodes'][1]['translation'])
V=np.fromfile('motion-positions.bin',dtype='<f4').reshape(-1,len(Flag),3)
assert np.array_equal(V[0],Flag)
A=H[J];R=Tie[L];F=V.astype('f8')+pivot
los,his=F.min((0,1)),F.max((0,1))
tolerance=1e-7
def intersect_ind(a,b,eps=1e-7):
 E=a[:,[1,2,0]]-a;F=b[:,[1,2,0]]-b
 na=np.cross(E[:,0],E[:,1]);nb=np.cross(F[:,0],F[:,1])
 axes=np.concatenate([na[:,None],nb[:,None],np.cross(E[:,:,None,:],F[:,None,:,:]).reshape(-1,9,3),
    np.cross(na[:,None,:],E),np.cross(nb[:,None,:],F)],axis=1)
 n=np.linalg.norm(axes,axis=-1);P=a-a[:,:1];Q=b-a[:,:1]
 X=np.einsum('bai,bpi->bap',axes,P);Y=np.einsum('bai,bpi->bap',axes,Q)
 bad=((X.max(2)+eps*n<Y.min(2))|(Y.max(2)+eps*n<X.min(2)))&(n>1e-18)
 return ~bad.any(1)
def overlap(mesh,poses):
 mn,mx=mesh.min(1),mesh.max(1)
 shortlist=np.flatnonzero(((mn<=his+tolerance)&(mx>=los-tolerance)).all(1))
 a=mesh[shortlist];mi,ma=mn[shortlist],mx[shortlist]
 stats=[];baseline=None
 for f in poses:
  t=f[I];lo,hi=t.min(1),t.max(1)
  pair=np.argwhere((((lo[None,:,:]<=ma[:,None,:]+tolerance)&(hi[None,:,:]>=mi[:,None,:]-tolerance)).all(axis=2)))
  if len(pair):
   Ai,Bi=pair.T;mask=intersect_ind(a[Ai],t[Bi]);result=list(zip(shortlist[Ai[mask]].tolist(),Bi[mask].tolist()))
  else:result=[]
  current=set(result)
  if baseline is None:baseline=current
  stats.append(dict(broadPairs=len(pair),exactPairs=len(current),newPairsAgainstCalm=len(current-baseline),newPairIds=sorted(current-baseline)))
 return dict(nativeStaticPotentiallyOverlappingFaces=len(shortlist),baselineExactlyTouchingPairs=sorted(baseline),frames=stats)
def ray(orig,end,tri):
 start=np.asarray(orig);direction=np.asarray(end)-start
 e1,e2=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
 h=np.cross(direction,e2);a=(e1*h).sum(1)
 good=abs(a)>1e-14;den=np.where(good,1/a,0.)
 s=start-tri[:,0];u=den*np.sum(s*h,axis=1);q=np.cross(s,e1);v=den*np.sum(direction*q,axis=1);t=den*np.sum(e2*q,axis=1)
 keep=good&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)&(t>=-1e-7)&(t<=1.0000001)
 return sorted(np.round(t[keep],9).tolist())
rests=F[0][I]
pins=[]
for j,proof in enumerate(raw['fittedPins']):
 rope=Tie[72*j:72*j+72].reshape(9,8,3);c=rope.mean(1)
 h=[];f=[]
 for k,(o,e)in enumerate(zip(c[:-1],c[1:])):
  h.extend([k+t for t in ray(o,e,A)])
  f.extend([k+t for t in ray(o,e,rests)])
 distance=float(np.linalg.norm(np.asarray(proof['mast'])-np.asarray(proof['luff'])))
 pins.append(dict(hullCrossingCenterlineSegments=h,clothCrossingCenterlineSegments=f,
                  lengthBetweenAttachmentSurfaces=distance,attachmentCoincidesWithFixedLuff=proof['luff'][0]<.152))
body=overlap(A,F);mount=overlap(R,F)
report=dict(nativeBody=body,headTies=mount,
           nativeClothTriangles=len(I),actualBrowserFrames=len(F),physicalThreeTieTests=pins,
           note='Direct triangle SAT on sampled pose envelopes, not whole-vessel collision or CFD. Tie attachments intentionally touch the fixed cloth.')
Path('geometry-proof.json').write_text(json.dumps(report,indent=2)+'\n')
print({k:dict(static=v['nativeStaticPotentiallyOverlappingFaces'],baseline=len(v['baselineExactlyTouchingPairs']),unexpected=max(g['newPairsAgainstCalm']for g in v['frames']))for k,v in [('body',body),('mount',mount)]})
print('three fitted pins',pins)
assert all(p['hullCrossingCenterlineSegments'] and p['clothCrossingCenterlineSegments'] and p['attachmentCoincidesWithFixedLuff'] for p in pins)
assert all(g['newPairsAgainstCalm']==0 for style in [body,mount] for g in style['frames'])
