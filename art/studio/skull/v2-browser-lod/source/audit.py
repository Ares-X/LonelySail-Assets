"""Measure actual open projected gaps and first-hit depth of the stock relief cavities."""
import argparse,hashlib,json,math,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import extract,accessor

p=argparse.ArgumentParser()
for n in ('originalExpanded','near','far','out'):
    p.add_argument(n,type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
# From the actual stock's +X orthographic rendering, not nominal biology.
# Pixel units refer to the 470² reference with 1.22 m orthographic diameter.
areas={
    'screenLeftOrbit':(174,207,30,23,.190), 'screenRightOrbit':(305,215,30,24,.190),
    'screenLeftNasal':(228,225,7,20,.181),'screenRightNasal':(247,228,7,20,.181),
    'screenLeftCheek':(151,298,13,18,.098),'screenRightCheek':(318,304,13,18,.098),
    'infraDentalRecess':(232,324,35,16,.065),
}
def read(path):
    g,raw=extract(path);m=g['meshes'][0];pr=m['primitives'][0]
    assert len(g['meshes'])==len(m['primitives'])==1 and len(g['images'])==3 and not g.get('animations') and not g.get('extensionsRequired')
    X=accessor(g,raw,pr['attributes']['POSITION']).astype('f8');F=accessor(g,raw,pr['indices']).reshape(-1,3)
    area=np.linalg.norm(np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]),axis=1)*.5
    G=BVHTree.FromPolygons(X.tolist(),F.tolist(),all_triangles=True,epsilon=0)
    return G,dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,triangles=len(F),vertices=len(X),
        normals='NORMAL'in pr['attributes'],zeroArea=int((area<=1e-13).sum()),minimumXYZ=X.min(axis=0).tolist(),maximumXYZ=X.max(axis=0).tolist())
samples=[]
for name,(cx,cy,rx,ry,deepX) in areas.items():
    for ang in (0.,-11.,11.):
        theta=math.radians(ang);di=(-math.cos(theta),0,math.sin(theta));dist=.75/(-di[0])
        for i in np.linspace(-1,1,19):
            for j in np.linspace(-1,1,19):
                if i*i+j*j>.97:continue
                y=(235-cy-j*ry)/470*1.22; z=(235-cx-i*rx)/470*1.22
                origin=(.88,y,z-di[2]*dist)
                samples.append((name,ang,deepX,origin,di))
# Gaps under the side arch and around the lower edge of this stock model,
# counted only where the exact original passes the whole ray without hitting anything.
gap=[]
for ang in (-27.,-12.,0.,12.,27.):
    theta=math.radians(ang);di=(-math.cos(theta),0,math.sin(theta));dis=.75/(-di[0])
    for y in np.linspace(-.405,-.204,20):
        for z in np.linspace(-.338,.338,33):
            gap.append(((.88,float(y),float(z)-di[2]*dis),di))
def cast(m,origin,d):
    out=m.ray_cast(origin,d,1.64)
    return (float(out[3]),float(out[0].x))if out[0] is not None else None
original,stock=read(a.originalExpanded)
solid=[cast(original,q[3],q[4]) for q in samples]
air=[q for q in gap if cast(original,*q) is None]
assert len(air)>300 and stock['triangles']==1001262
out={}
for path in (a.near,a.far):
    b,st=read(path)
    report={};closed=0
    for n in areas:
        row=[(p,s,cast(b,p[3],p[4]))for p,s in zip(samples,solid)if p[0]==n]
        # Compare whole first-hit distribution, plus explicitly test previously deep front rays for capping.
        common=[abs(old[0]-v[0])for p,old,v in row if old is not None and v is not None]
        core=[(old,v)for p,old,v in row if p[1]==0 and old is not None and old[1]<p[2]]
        flag=[(q[3][1],q[3][2],old[1],v[1]) for q,old,v in row if q[1]==0 and old is not None and old[1]<q[2] and v is not None and old[0]-v[0]>.027]
        blocked=len(flag)
        missing=sum(v is None for old,v in core)
        lost=sum(old is not None and v is None for p,old,v in row)
        report[n]=dict(tested=len(row),common=len(common),p95FirstHitDeltaM=float(np.quantile(common,.95)),
                       maxFirstHitDeltaM=float(max(common)),deepCoreRays=len(core),deepCoreBlocked27mm=blocked,
                       deepCoreMissing=missing,sourceHitLost=lost, blockedRayYZX0X1=flag)
        closed+=blocked
    sameOpen=sum(cast(b,*q) is None for q in air)
    st.update(cavities=report,originalOpenGapRays=len(air),openGapRaysRetained=sameOpen,
              deepCoreBlockedRays=closed)
    out[path.name]=st
doc=dict(original=stock,totalFocusedCavityRays=len(samples),results=out)
a.out.write_text(json.dumps(doc,indent=2)+'\n')
print(json.dumps(doc,indent=2))
for f,result in out.items():
    near=f=='model.glb'
    assert result['zeroArea']==0 and result['normals']
    assert result['openGapRaysRetained']/len(air)>(.995 if near else .98),result
    assert result['deepCoreBlockedRays']==0,result
    for v in result['cavities'].values():
        assert v['p95FirstHitDeltaM']<(.008 if near else .018),v
        assert v['deepCoreMissing']==0 and v['sourceHitLost']<=3,v
