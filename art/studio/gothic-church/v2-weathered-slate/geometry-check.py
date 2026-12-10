"""Protect true original window openness, masonry and support, without inferring routes."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from itertools import product
import numpy as np
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
def parsed(path):
 d,b=g.glb(path);pr=d['meshes'][0]['primitives'][0]
 return tuple(g.arr(d,b,i) for i in [pr['attributes']['POSITION'],pr['attributes']['TEXCOORD_0'],pr['indices']])
S,M,F=[parsed(p) for p in ['source-geometry.glb','model.glb','model-lod.glb']]
channels={k:bool(np.array_equal(a,b))for k,a,b in zip(('position','uv','orderedIndices'),S,M)}
assert all(channels.values())
T={}
for name,(pts,uv,idx) in zip(('source','detail','distance'),[S,M,F]):
 v=pts[idx.reshape(-1,3)];A=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);assert np.min(np.linalg.norm(A,axis=1))>1e-11
 T[name]=v
def inspect(ax,probe,which,lim):
 hits=g.intersect_xz(T[which],probe,ax)
 return dict(hits=len(hits),near=bool(np.any(hits>lim)),
   first=float(max(hits))if len(hits) else None)
C={
 'rose_from_outside_real_full_ray_aperture':(0,list(product([.346,.357,.361,.371],[-.015,0,.015])),.185,'empty'),
 'upper_left_and_right_gable_lancet_real_front_aperture':(0,list(product([.063,.083,.106,.132],[-.048,-.036,.034,.047])),.185,'open'),
 'existing_upper_gable_center_mullion':(0,list(product([.029,.053,.080,.104],[-.001,0,.001])),.185,'near'),
 'entry_arch_geom_open_in_front_not_route':(0,list(product([-.418,-.368,-.312,-.270,-.232],[-.038,-.019,0,.019,.038])),.185,'open'),
 'long_plusZ_left_lancet_physically_open':(2,list(product([-.086,-.078,-.067,-.048,-.043],[-.335,-.310,-.282])),.39,'open'),
 'long_plusZ_adjacent_dark_pane_remains_opaque_scan':(2,list(product([.045,.057,.069,.081],[-.331,-.293,-.256])),.39,'near'),
}
out={}
for name,(ax,probes,lim,key) in C.items():
 samples=[{k:inspect(ax,q,k,lim)for k in T}for q in probes]
 pred={'empty':lambda r:r['hits']==0,'open':lambda r:not r['near'],'near':lambda r:r['near']}[key]
 core=[p for p in samples if pred(p['source'])]
 rows=[i for i,p in enumerate(samples)if pred(p['source'])]
 take={k:sum(pred(p[k])for p in core)for k in ('detail','distance')}
 out[name]=dict(tupleOrder=('y,z' if ax==0 else 'x,y'),probes=probes,expectedRawSampleIndices=rows,nativeCondition=len(core),matches=take)
assert all(r['nativeCondition']==r['matches']['detail'] and r['nativeCondition']>4 for r in out.values())
foot=[[-.22,-.405],[-.22,-.255],[-.22,-.125],[-.22,0],[-.22,.125],[-.22,.255],[-.22,.405],[-.14,-.34],[-.14,.34],[0,-.405],[0,.405],[.14,-.405],[.14,.405],[.22,-.405],[.22,-.34],[.22,-.125],[.22,.125],[.22,.255],[.22,.405],[.265,-.405],[.265,.405]]
d={}
for k in T:
 a=[g.intersect_xz(T[k],q,1)for q in foot]
 d[k]=[float(v.min())if len(v) and v.min()<-.440 else None for v in a]
dump=dict(nativeChannelsNearIdenticallyDecoded=channels,apertures=out,physicalNativeContactSamples=d,
 undersideIsNotSolid=True,seat=[0,-.50146484375,0],closestAssetIsOriginalScanNotGamePlayWalkable=True)
Path('geometry-proof.json').write_text(json.dumps(dump,indent=2)+'\n')
print({k:(v['nativeCondition'],v['matches'])for k,v in out.items()})
print('foot matched', {k:sum(x is not None for x in v)for k,v in d.items()})
assert all(q['matches']['distance']>=q['nativeCondition']-1 for q in out.values())
assert all(all(v is not None for v in s)for s in d.values())
