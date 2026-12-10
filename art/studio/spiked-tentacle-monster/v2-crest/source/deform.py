"""Spiked tentacle v2: anchored movement in one actual raised spiny hook."""
import argparse,heapq,json,math,sys
from pathlib import Path
from collections import defaultdict, deque
import bpy
import bmesh
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--save-scene',type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()))
sc=bpy.context.scene
o,=[o for o in sc.objects if o.type=='MESH'];bpy.context.view_layer.objects.active=o
# Some near-collapses retain true zero-area loops. Remove only those before rigs and normal export.
b=bmesh.new();b.from_mesh(o.data)
def zero_face(f):
 A0,B0,C0=[tuple(v.co)for v in f.verts]
 u=[b-a for a,b in zip(A0,B0)];v=[c-a for a,c in zip(A0,C0)]
 cr=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
 return sum(q*q for q in cr)<=4e-26
bad=[f for f in b.faces if zero_face(f)]
cleanedFaces=len(bad)
if bad:
 bmesh.ops.delete(b,geom=bad,context='FACES_ONLY')
 b.to_mesh(o.data);o.data.update()
b.free()
assert cleanedFaces<=400,cleanedFaces
V=[Vector((v.co.x,v.co.z,-v.co.y)) for v in o.data.vertices] # exact v1 glTF axes and metres
o.data.calc_loop_triangles()
F=[tuple(t.vertices)for t in o.data.loop_triangles]
n=len(V)
# Canonical exact-position vertices collapse source split seams for graph and adjacency checks.
can={};uni=[]
for i,v in enumerate(V):
 k=tuple(round(float(t),7)for t in v);uni.append(can.setdefault(k,i))
adj=defaultdict(list)
for e in o.data.edges:
 i,j=(uni[k]for k in e.vertices)
 if i!=j:adj[i].append(j);adj[j].append(i)
F_unique=[frozenset(uni[i]for i in tri)for tri in F]
assert all(len(q)>=2 for q in F_unique)
def smooth(a,b,t):
 q=max(0.,min(1.,(t-a)/(b-a)))
 return q*q*(3.-2.*q)
def island(seed,pick):
 eligible={i for i in can.values() if pick(*V[i])}
 first=min(eligible,key=lambda i:(V[i]-Vector(seed)).length_squared)
 q=deque([first]);seen={first}
 while q:
  k=q.popleft()
  for j in adj[k]:
   if j in eligible and j not in seen:seen.add(j);q.append(j)
 return seen,first,len(eligible)
def limb(seed,piv,axis,mag,pick,falloff):
 part,first,all_roi=island(seed,pick)
 border={i for i in part if any(j not in part for j in adj[i])}
 assert border,'no anchored boundary'
 dist={i:0. for i in border};H=[(0.,i)for i in border];heapq.heapify(H)
 while H:
  d,i=heapq.heappop(H)
  if d!=dist[i]:continue
  for j in adj[i]:
   if j not in part:continue
   q=d+(V[i]-V[j]).length
   if q<dist.get(j,math.inf):dist[j]=q;heapq.heappush(H,(q,j))
 assert len(dist)==len(part)
 orig=Vector(piv)
 d=[]
 for i,q in enumerate(V):
  k=uni[i]
  if k not in part:d.append(Vector((0,0,0)));continue
  w=smooth(.004,falloff,dist[k])
  rot=Quaternion(Vector(axis).normalized(),mag*w)
  d.append(orig+rot@(q-orig)-q)
 info={'selectedWeldedVertices':len(part),'eligibleWeldedVertices':all_roi,'seedPoint':V[first][:],
       'geodesicBoundaryVertices':len(border),'maxGeodesicDistance':max(dist.values()),
       'peakDisplacementSourceUnits':max(x.length for x in d),'movedVertices':sum(x.length>1.e-6 for x in d)}
 return d,info
A,ar=limb((.014,.095,-.295),(.145,-.053,-.239),(.95,.14,.18),.269,
 lambda x,y,z:-.11<x<.325 and -.449<z<-.155 and y>-.071 and (z<-.212 or y>.008 or x>.062),.155)
assert ar['movedVertices']>=40,ar
active=[i for i,t in enumerate(F)if any(A[k].length>1.e-8 for k in t)]
def intersection(V):
 fast=BVHTree.FromPolygons(V,[F[i]for i in active],all_triangles=True,epsilon=0)
 full=BVHTree.FromPolygons(V,F,all_triangles=True,epsilon=0)
 pairs=set()
 for k,j in fast.overlap(full):
  i=active[k]
  if F_unique[i].isdisjoint(F_unique[j]):pairs.add(tuple(sorted((i,j))))
 return pairs
original=intersection(V)
def coeff(s):
 # Settle → lift → brief brace → release → rest; not a body or combat animation.
 landmarks=[(0.,0.),(.65,0.),(2.2,.92),(3.,.99),(3.64,.92),(5.3,-.22),(6.55,0.),(7.,0.)]
 for (a,va),(b,vb) in zip(landmarks,landmarks[1:]):
  if s<=b:return va+(vb-va)*smooth(a,b,s)
 return 0.
edges=[(i,j,(V[i]-V[j]).length)for e in o.data.edges for i,j in [tuple(e.vertices)]
 if (V[i]-V[j]).length>.00025 and any(A[k].length>1e-8 for k in (i,j))]
poses=sorted({coeff(7*i/84)for i in range(85)}|set(-.30+1.30*i/80 for i in range(81)))
attempts=[]
selected=None
for scale in (1.,.88,.76,.66,.55,.46):
 fresh=[];mn=1.;mx=1.
 for w in poses:
  W=[v+a*(w*scale)for v,a in zip(V,A)]
  extra=intersection(W)-original
  if extra:fresh.append({'coefficient':w,'pairs':len(extra),'examples':[list(x) for x in sorted(extra)[:4]]})
  for i,j,d in edges:
   val=(W[i]-W[j]).length/d
   mn=min(mn,val);mx=max(mx,val)
 record={'amplitudeScale':scale,'newIntersectionPoseCount':len(fresh),'newIntersectionExamples':fresh[:4],
         'minEdgeRatio':mn,'maxEdgeRatio':mx}
 attempts.append(record)
 if not fresh and .72<mn and mx<1.28:
  selected=scale;break
proof={'sourceGeometry':str(a.source.name),'triangles':len(F),'points':n,'zeroAreaFacesRemoved':cleanedFaces,'crown':ar,
 'originalNonAdjacentPairsInActiveArea':len(original),'activeTriangles':len(active),'sampledPoses':len(poses),
 'attempts':attempts,'selected':selected}
a.out.with_suffix('.geometry-preflight.json').write_text(json.dumps(proof,indent=2))
assert selected is not None,proof
assert ar['peakDisplacementSourceUnits']*selected>.027,proof
# Source forward +X -> game local +Z; no target rest change.
def dest(v):return Vector((-v.z,-v.x,v.y))
o.data.transform(Matrix(((0,1,0,0),(-1,0,0,0),(0,0,1,0),(0,0,0,1))))
o.data.update()
o.shape_key_add(name='Basis',from_mix=False)
u=o.shape_key_add(name='SpineCrest',from_mix=False)
u.slider_min=-.3;u.slider_max=1.
for i,d in enumerate(A):
 if d.length>1e-10:u.data[i].co=o.data.vertices[i].co+dest(d*selected)
keys=o.data.shape_keys
keys.animation_data_create();act=bpy.data.actions.new('Crest');keys.animation_data.action=act
sc.render.fps=30;sc.frame_start=0;sc.frame_end=210
for f in range(0,211,3):
 u.value=coeff(f/30)
 u.keyframe_insert('value',frame=f)
for fc in act.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_set(0)
if a.save_scene:
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(a.save_scene.resolve()))
bpy.ops.object.select_all(action='DESELECT');o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(a.out.resolve()),export_format='GLB',use_selection=True,
 export_yup=True,export_tangents=True,export_morph=True,export_morph_normal=True,export_morph_tangent=False,
 export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=True,
 export_current_frame=False,export_try_sparse_sk=True,export_draco_mesh_compression_enable=False)
print(json.dumps(proof,sort_keys=True))
