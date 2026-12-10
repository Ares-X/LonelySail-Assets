"""Kraken v2: two real source tentacle tips, bounded pose sweep, no body skeleton claims."""
import argparse,heapq,json,math,sys
from pathlib import Path
from collections import defaultdict, deque
import bpy
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--save-scene',type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()))
sc=bpy.context.scene
o,=[o for o in sc.objects if o.type=='MESH'];bpy.context.view_layer.objects.active=o
V=[Vector((v.co.x,v.co.z,-v.co.y)) for v in o.data.vertices] # exact v1 glTF axes and metres
o.data.calc_loop_triangles()
F=[tuple(t.vertices)for t in o.data.loop_triangles]
n=len(V);coords=[tuple(v) for v in V]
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
A,ar=limb((-.087,.454,-.187),(.050,.281,-.200),(.83,0,.56),.24,
 lambda x,y,z: -.204<x<.150 and y>.232 and z<-.090,.117)
B,br=limb((.011,-.386,-.399),(.137,-.316,-.294),(.17,.94,.26),.25,
 lambda x,y,z:-.072<x<.209 and y<-.191 and z<-.255,.143)
assert min(ar['movedVertices'],br['movedVertices'])>=16,(ar,br)
assert not any(a.length>1.e-8 and b.length>1.e-8 for a,b in zip(A,B))
active=[i for i,t in enumerate(F)if any(A[k].length>1.e-8 or B[k].length>1.e-8 for k in t)]
def intersection(V):
 fast=BVHTree.FromPolygons(V,[F[i]for i in active],all_triangles=True,epsilon=0)
 full=BVHTree.FromPolygons(V,F,all_triangles=True,epsilon=0)
 pairs=set()
 for k,j in fast.overlap(full):
  i=active[k]
  if F_unique[i].isdisjoint(F_unique[j]):pairs.add(tuple(sorted((i,j))))
 return pairs
old_pairs=intersection(V)
def coeff(phase):
 return (.85*math.sin(phase)+.12*math.sin(2*phase+.30),.87*math.sin(phase-1.42)+.11*math.sin(2*phase-.43))
edges=[(i,j,(V[i]-V[j]).length)for e in o.data.edges for i,j in [tuple(e.vertices)]
 if (V[i]-V[j]).length>.00025 and any(x[k].length>1e-8 for x in (A,B) for k in (i,j))]
poses=[coeff(math.tau*i/64) for i in range(65)]+[(a,b)for a in (-1,0,1)for b in (-1,0,1)]
attempts=[]
selected=None
for scale in (1.,.84,.70,.58,.46,.36):
 worst=0;fresh=[];mn=1.;mx=1.
 for pa,pb in poses:
  W=[v+a*(pa*scale)+b*(pb*scale) for v,a,b in zip(V,A,B)]
  extra=intersection(W)-old_pairs
  if extra:fresh.append({'pose':[pa,pb],'pairs':len(extra),'examples':[list(x) for x in sorted(extra)[:4]]})
  for i,j,d in edges:
   q=(W[i]-W[j]).length/d;mn=min(mn,q);mx=max(mx,q)
 record={'amplitudeScale':scale,'newIntersectionPoseCount':len(fresh),'newIntersectionExamples':fresh[:4],
         'minEdgeRatio':mn,'maxEdgeRatio':mx}
 attempts.append(record)
 if not fresh and .70<mn and mx<1.30:
  selected=scale;break
proof={'sourceGeometry':str(a.source.name),'triangles':len(F),'points':n,'upperCurl':ar,'lowerHook':br,
 'originalNonAdjacentPairsInActiveArea':len(old_pairs),'activeTriangles':len(active),'sampledPoses':len(poses),
 'attempts':attempts,'selected':selected}
a.out.with_suffix('.geometry-qa.json').write_text(json.dumps(proof,indent=2))
assert selected is not None,proof
assert min(ar['peakDisplacementSourceUnits'],br['peakDisplacementSourceUnits'])*selected>.009,proof
# Source head +X -> destination head +Z; preserve all body proportions and origin.
def dest(v):return Vector((-v.z,-v.x,v.y)) # Blender coordinate corresponding to glTF (-src.z,src.y,src.x)
o.data.transform(Matrix.Rotation(-math.pi/2,4,'Z'))
o.data.update()
o.shape_key_add(name='Basis',from_mix=False)
u=o.shape_key_add(name='UpperCurl',from_mix=False)
l=o.shape_key_add(name='LowerHook',from_mix=False)
for target,delta in [(u,A),(l,B)]:
 target.slider_min=-1.0;target.slider_max=1.0
 for i,d in enumerate(delta):
  # Shape key's base is the rotated float32 mesh, not a re-evaluated analytic transform.
  if d.length>1e-10:target.data[i].co=o.data.vertices[i].co+dest(d*selected)
keys=o.data.shape_keys
keys.animation_data_create();act=bpy.data.actions.new('Drift');keys.animation_data.action=act
sc.render.fps=30;sc.frame_start=0;sc.frame_end=240
for f in range(0,241,4):
 t=math.tau*(f%240)/240
 pa,pb=coeff(t)
 u.value=pa;l.value=pb
 u.keyframe_insert('value',frame=f)
 l.keyframe_insert('value',frame=f)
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
