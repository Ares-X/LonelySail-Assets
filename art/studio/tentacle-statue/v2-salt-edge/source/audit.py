"""Audit exact source and exported geometry, support and carved-front depth using real ray hits."""
import argparse, hashlib, json, math, sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import extract,accessor

ap=argparse.ArgumentParser()
for n in ('source','near','far','result'):ap.add_argument(n,type=Path)
arg=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
def shape(path):
    g,d=extract(path);m=g['meshes'][0];p=m['primitives'][0]
    assert len(g['meshes'])==len(m['primitives'])==1 and len(g['images'])==3 and not g.get('animations')
    assert not g.get('extensionsRequired') and len(g['buffers'])==1
    a=p['attributes']; X=accessor(g,d,a['POSITION']).astype('f8'); F=accessor(g,d,p['indices']).reshape(-1,3)
    G=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]])
    area=np.linalg.norm(G,axis=1)*.5
    return dict(X=X,F=F,zeroArea=int((area<=1e-13).sum()),bvh=BVHTree.FromPolygons(X.tolist(),F.tolist(),all_triangles=True,epsilon=0),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),normal='NORMAL'in a,bytes=path.stat().st_size,triangles=len(F))
shapes=[shape(p)for p in(arg.source,arg.near,arg.far)]
o=shapes[0];U=[]
foot=[(x,z)for x in np.linspace(-.238,.238,25)for z in np.linspace(-.238,.238,25)if x*x+z*z<=.238**2]
carved=[(y,z)for y in np.linspace(.12,.37,32)for z in np.linspace(-.15,.15,39)]
def return_y(s,c):
    x,z=map(float,c); out=s['bvh'].ray_cast((x,-.7,z),(0,1,0),.27)[0]
    return None if out is None else float(out.y)
def return_x(s,c):
    y,z=map(float,c); out=s['bvh'].ray_cast((.62,y,z),(-1,0,0),.9)[0]
    return None if out is None else float(out.x)
def unique(s):
    X=s['X'];x,y,z=X.T
    mask=(y<-.492)&(np.hypot(x,z)>.238)|((x>.139)&(y>.117)&(y<.34)&(np.abs(z)>.035))
    return {tuple(np.round(p,7))for p in X[mask]}
baseline=[return_y(o,c)for c in foot]
sculpture=[return_x(o,c)for c in carved]
old=unique(o)
def error(left,right):
    e=[abs(a-b)for a,b in zip(left,right)if a is not None and b is not None]
    lost=sum(a is not None and b is None for a,b in zip(left,right))
    gained=sum(a is None and b is not None for a,b in zip(left,right))
    return dict(common=len(e),p95=float(np.quantile(e,.95)),max=float(max(e)),over1cm=sum(q>.01 for q in e),lost=lost,gained=gained)
for s in shapes:
    joints=[return_y(s,c)for c in foot]
    relief=[return_x(s,c)for c in carved]
    protected=old&unique(s)
    points=s['X']
    report={k:v for k,v in s.items()if k not in ('bvh','X','F')}
    report.update(boundsMin=points.min(axis=0).tolist(),boundsMax=points.max(axis=0).tolist(),
        protectedCount=len(old),exactProtectedRetained=len(protected),
        footprintHits=sum(a is not None for a in joints),footprintSampleCount=len(joints),
        footVsOriginal=error(baseline,joints),
        reliefSampleCount=len(relief),reliefVsOriginal=error(sculpture,relief))
    U.append(report)
print(json.dumps(U,indent=2));arg.result.write_text(json.dumps(U,indent=2)+'\n')
assert U[0]['sha256']=='f2dfe32b4689632d763e9f879252e340a2a5af089f11c70ec9fdab0cb87dd3ee'
for t in U[1:]:
    assert t['zeroArea']==0 and t['normal']
    assert t['exactProtectedRetained']==t['protectedCount'],t
    assert t['footVsOriginal']['lost']==0 and t['footVsOriginal']['max']<.0015,t
    assert t['reliefVsOriginal']['p95']<.008 and t['reliefVsOriginal']['lost']<20,t
