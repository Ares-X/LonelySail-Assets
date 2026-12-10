"""Actual support and obstruction probes on original and revised dock meshes."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from itertools import product
import json
import numpy as np
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
def shape(path):
 p,t=g.read(path);return p[t]
D={'source':shape('source-geometry.glb'),'detail':shape('model.glb')}
assert np.array_equal(D['detail'],shape('detail-geometry.glb'))
zones=dict(
 original_stone_feet=[(-.443,-.275),(-.046,-.273),(-.042,.009),(-.439,.011),(.420,.014),(.421,.258),(-.040,.260),(-.446,.266)],
 gray_patch=[(-.37,-.12),(-.32,-.09),(-.26,-.08),(-.2,-.054)],
 exposed_native_seam=[(.102,.12),(.102,.13),(.102,.165),(.102,.18),(.102,.193),(.102,.209),(.102,.224)])
sample=[]
for c in zones['original_stone_feet']:
 for x,z in [(0,0),(-.011,-.009),(-.009,.010),(.011,-.010),(.010,.011)]:sample.append((c[0]+x,c[1]+z))
def rays(T,probes,f):
 a=[]
 for p in probes:
  Y=g.intersect_xz(T,p,1);a.append(float(f(Y))if len(Y)else None)
 return a
box_cache={}
def box_hit(t,pos,half):
 lo=pos-half;hi=pos+half
 if id(t)not in box_cache:box_cache[id(t)]=(t.min(1),t.max(1))
 mn,mx=box_cache[id(t)];A=t[((mn<=hi)&(mx>=lo)).all(1)]-pos
 if not len(A):return False
 E=A[:,[1,2,0]]-A
 N=np.cross(E[:,0],E[:,1]);I=np.eye(3)
 axes=np.concatenate([N[:,None,:],np.cross(E[:,:,None,:],I[None,None,:,:]).reshape(-1,9,3)],axis=1)
 tol=1e-8*np.linalg.norm(axes,axis=-1)
 proj=np.einsum('bai,bpi->bap',axes,A)
 limit=(abs(axes)*half[None,None,:]).sum(axis=2)
 blocked=~((proj.min(2)>limit+tol)|(proj.max(2)<-limit-tol)).any(axis=1)
 return bool(blocked.any())
def draft():
 result={}
 for name,T in D.items():
  X=np.linspace(.162,.454,73);Z=[.086,.135,.184];support=list(product(X,Z))
  land=rays(T,[(x+u,z+v)for x,z in support for u,v in [(0,0),(-.012,-.015),(-.012,.015),(.012,-.015),(.012,.015)]],max)
  half=np.array([.017,.045,.030]);start=.058
  clear=[not box_hit(T,np.array([x,start+half[1],z]),half)for x,z in support]
  result[name]=dict(obstructedCoordinates=[p for p,v in zip(support,clear)if not v],sweptBoxes=len(clear),boxClear=sum(clear),motionRangeLocal=[float(X[0]),float(X[-1])],laneZ=Z,
    footSupportSamples=len(land),inDeckBand=sum(v is not None and .028<v<.054 for v in land),
    minDeckHeight=min(v for v in land if v is not None),maxDeckHeight=max(v for v in land if v is not None),
    halfExtentsOfSurrogate=half.tolist(),boxBaseY=start,actualActorAndNavigationNotTested=True)
 return result
feet={k:rays(T,sample,min)for k,T in D.items()}
paired=np.array(feet['detail'])-np.array(feet['source'])
assert max(abs(paired))<.004
gray=list(product(np.linspace(-.366,-.193,16),np.linspace(-.144,.079,16)))
grayRaw={k:rays(T,gray,max)for k,T in D.items()}
G={k:dict(n=len(v),deckHeightBand=sum(x is not None and .03<x<.055 for x in v),median=float(np.median([x for x in v if x is not None])))for k,v in grayRaw.items()}
seam={k:rays(T,zones['exposed_native_seam'],max)for k,T in D.items()}
test=draft()
approach={};exactRays={}
L=list(product(np.linspace(.370,.448,29),[.085,.108,.135,.158,.182]))
for name,T in D.items():
 half=np.array([.012,.046,.023]);base=.064
 clear=[not box_hit(T,np.array([x,base+half[1],z]),half)for x,z in L]
 foot=[(x+u,z+v)for x,z in L for u,v in [(0,0),(-.008,-.010),(-.008,.010),(.008,-.010),(.008,.010)]]
 l=rays(T,foot,max);exactRays[name]=l
 approach[name]=dict(sweptBoxes=len(clear),boxClear=sum(clear),obstructed=[p for p,v in zip(L,clear)if not v],
  nativeFootprintRays=len(l),actualHittingSurface=sum(v is not None for v in l),withinStudySocketDeckBand=sum(v is not None and .028<v<.066 for v in l),
  mockBody=[.024,.092,.046],scope='Short end bay only; no actor or game physics test.')

srcFoot=np.array([np.nan if p is None else p for p in exactRays['source']])
outFoot=np.array([np.nan if p is None else p for p in exactRays['detail']])
srcMask,outMask=np.isfinite(srcFoot),np.isfinite(outFoot);valid=srcMask&outMask
pairedFoot=outFoot[valid]-srcFoot[valid]
proof=dict(shortBayPairDepth={'sharedActualHits':int(valid.sum()),'sourceNoHit':int((~srcMask).sum()),'detailNoHit':int((~outMask).sum()),'changedHitStatus':int((srcMask!=outMask).sum()),'p95AbsoluteDelta':float(np.quantile(abs(pairedFoot),.95)),'maximumDelta':float(max(abs(pairedFoot)))},footing=dict(footings=8,measuredCenters=zones['original_stone_feet'],totalRays=len(sample),bothTiersY=feet,p95AbsoluteDelta=float(np.quantile(abs(paired),.95)),maximumDelta=float(max(abs(paired)))),
 grayRegionIsActualDeck=G,retainedRightArmNativeSeam=seam,wholeBranchStudyNotWalkability=test,shortMeasuredShoreSocket=approach,fixtureSeabedAndShoreNotInAsset=True,materialReprojectionMovedNoTriangleCorner=True)
Path('geometry-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
print('footing p95/max',np.quantile(abs(paired),.95),max(abs(paired)))
print('gray deck',G,'native seam',seam)
print('surrogate',test)
assert test['detail']['obstructedCoordinates']==test['source']['obstructedCoordinates']
assert test['detail']['boxClear']<test['source']['sweptBoxes']
assert G['source']['deckHeightBand']==G['detail']['deckHeightBand']==256
assert sum(v is None or v<.019 for v in seam['source'])>=6
assert sum(v is None or v<.019 for v in seam['detail'])>=7
print('short shore socket',approach);print('paired',proof['shortBayPairDepth'])
assert all(q['boxClear']==q['sweptBoxes'] for q in approach.values())
assert (srcMask!=outMask).sum()<=2
assert np.quantile(abs(pairedFoot),.95)<.0017
assert abs(approach['detail']['withinStudySocketDeckBand']-approach['source']['withinStudySocketDeckBand'])<=2
