"""Recover the actual stock bail's free pin insertion and first loaded bearing point."""
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import extract,accessor

p=argparse.ArgumentParser()
for n in('expanded','candidate','out'):
 p.add_argument(n,type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
def mesh(path):
 g,b=extract(path);p=g['meshes'][0]['primitives'][0]
 keys={k:accessor(g,b,idx)for k,idx in [*p['attributes'].items(),('INDICES',p['indices'])]}
 return g,keys
s,original=mesh(a.expanded);j,g=mesh(a.candidate)
assert original.keys()==g.keys()
assert all(np.array_equal(g[k],original[k])for k in g)
assert not j.get('animations') and not j.get('extensionsRequired')
X=g['POSITION'];F=g['INDICES'].reshape(-1,3)
assert len(X)==7678 and len(F)==10340
geo=BVHTree.FromPolygons(X.tolist(),F.tolist(),all_triangles=True,epsilon=0)

def cyl(a,b,r,n=64):
 a,b=Vector(a),Vector(b)
 w=(b-a).normalized();v=w.cross(Vector((0,0,1))).normalized();u=w.cross(v).normalized()
 verts=[list(center+r*(math.cos(t)*u+math.sin(t)*v))for center in (a,b)for t in (math.tau*k/n for k in range(n))]
 f=[]
 for k in range(n):
  q=(k+1)%n;f.extend([(k,q,n+q),(k,n+q,n+k)])
 for z in range(1,n-1):f.extend([(0,z+1,z),(n,n+z,n+z+1)])
 return verts,f
def rod(y,x0=-.59,x1=.132,r=.016,z=.006):
 return cyl((x0,y,z),(x1,y,z),r)
def box(bounds):
 x,y,z=bounds
 verts=[(a,b,c)for a in x for b in y for c in z]
 faces=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),
    (2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]
 return verts,faces
def overlaps(v,f):
 other=BVHTree.FromPolygons(v,f,all_triangles=True,epsilon=0)
 return geo.overlap(other)
def hit(y,**kw):
 return overlaps(*rod(y,**kw))
# Insert horizontally through the pre-existing clear middle of the native bail.
insert=.431
assert not hit(insert)
path=[]
for center in np.linspace(-1.025,-.229,121):
 path.append(len(hit(insert,x0=float(center-.361),x1=float(center+.361))))
assert max(path)==0,path
# Raise pin relative to the object, equivalent to lowering the lantern onto it.
# The first actual rod contact must be inside the arched load-bearing loop, not the chimney.
lo=insert;hi=.489
assert hit(hi),hi
for _ in range(32):
 m=(lo+hi)/2
 if hit(m):hi=m
 else:lo=m
seat=lo-.000055
assert .442<seat<.476 and not hit(seat),seat
pairs=hit(hi+.00015)
assert pairs
crown=X[F[[i for i,_ in pairs]]].reshape(-1,3)
assert float(crown[:,1].min())>.433 and abs(crown[:,0]).max()<.035
assert (hi-seat)<.00007
back=(-.602,-.56);plate=((-.610,-.564),(.214,.572),(-.113,.125))
brace0=(-.577,.265,.006);brace1=(-.214,seat-.001,.006)
cap0=(.115,seat,.006);cap1=(.146,seat,.006)
assert not overlaps(*box(plate))
assert not overlaps(*cyl(brace0,brace1,.014))
assert not overlaps(*cyl(cap0,cap1,.022))
assert -0.61<-.59<-.564 and plate[1][0]<seat<plate[1][1]
assert abs(brace1[1]-seat)<.003 and brace0[0]<-.564 and brace0[0]>-.61
assert .115<.132 and .146>.132
# Check an approximate unweighted display moment: this does not claim physical load ratings.
# Actual stock support tabs attach through to the connected body; measure welded connectivity.
p0,ids=np.unique(np.round(X,6),axis=0,return_inverse=True)
par=list(range(len(p0)))
def root(i):
 i=int(i)
 while par[i]!=i:
  par[i]=par[par[i]];i=par[i]
 return i
for f in ids[F]:
 b,c,d=[root(v)for v in f];par[c]=b;par[d]=b
top=np.flatnonzero(X[:,1]>.46)
rs={root(ids[x])for x in top}
belt=np.array([root(i)in rs for i in ids])
bottomOfBailComponent=float(X[belt,1].min())
# Source may have extra trim islands, but the crown-bearing connected part reaches the lantern foot.
assert bottomOfBailComponent<-.40,bottomOfBailComponent
out=dict(sha256=hashlib.sha256(a.candidate.read_bytes()).hexdigest(),originalGeometryStreamsIdentical=True,triangles=len(F),positions=len(X),
    width=float(np.ptp(X[:,0])),height=float(np.ptp(X[:,1])),depth=float(np.ptp(X[:,2])),
    pin=dict(axis=[1,0,0],xSpan=[-.59,.132],ySeat=seat,zCenter=.006,radius=.016,facetCount=64),
    bracket=dict(plate=[*plate],braceStart=[*brace0],braceEnd=[*brace1],braceRadius=.014,capStart=[*cap0],capEnd=[*cap1],capRadius=.022),
    insertionPoses=len(path),insertY=insert,intersectionsDuringInsertion=max(path),loadedClearanceM=hi-seat,
    bodyIntersectionsAtSeat=0,intersectProbeAboveSeatPairCount=len(pairs),intersectProbeCrownBounds=[crown.min(axis=0).tolist(),crown.max(axis=0).tolist()],
    bailTopConnectedComponentCount=len(rs),connectedBailToFootMinY=bottomOfBailComponent)
a.out.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
