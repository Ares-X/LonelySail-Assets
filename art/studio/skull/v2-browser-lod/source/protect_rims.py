"""Locate real ancestral cavity lip edges by orthographic depth discontinuities."""
import math,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from data import extract,accessor

source,out=map(Path,sys.argv[sys.argv.index('--')+1:])
g,raw=extract(source);m=g['meshes'][0]['primitives'][0]
P=accessor(g,raw,m['attributes']['POSITION'])
F=accessor(g,raw,m['indices']).reshape(-1,3)
mesh=BVHTree.FromPolygons(P.tolist(),F.tolist(),all_triangles=True,epsilon=0)
# Real landmarks from the stock +X orthographic study. Original shape remains the authority.
regions=[(174,207,43,34),(305,215,43,34),(235,225,23,43),(151,298,26,30),(318,304,26,30),(233,322,45,22)]
ref=set()
n=55
for a in (0,-11,11):
    phi=math.radians(a);di=(-math.cos(phi),0,math.sin(phi));shift=.75/(-di[0])
    for cx,cy,rx,ry in regions:
        grid={}
        for i in range(n):
            for j in range(n):
                px=cx+rx*(2*i/(n-1)-1);py=cy+ry*(2*j/(n-1)-1)
                var1=(235-py)/470*1.22;var2=(235-px)/470*1.22-di[2]*shift
                cast=mesh.ray_cast((.88,var1,var2),di,1.62)
                if cast[0] is not None:grid[i,j]=(cast[3],tuple(float(t) for t in cast[0]))
        for (i,j),(d,v) in grid.items():
            for ij in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
                if ij not in grid:
                    if 0<ij[0]<n-1 and 0<ij[1]<n-1:ref.add(v)
                elif grid[ij][0]-d>.023:
                    ref.add(v)
pts=np.array(sorted(ref),dtype='<f4')
assert 250<len(pts)<10000,len(pts)
np.save(out,pts)
print(json.dumps({'cavityRimSamples':len(pts), 'deltaDepthM':.023,'angles':[0,-11,11]},sort_keys=True))
