import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=Path(__file__).parent
stock,candidate,report=map(Path,sys.argv[sys.argv.index('--')+1:])
def importGLB(p):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
 return {o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
def geom(o):
 o.data.calc_loop_triangles()
 return ([o.matrix_world@v.co for v in o.data.vertices],[tuple(t.vertices)for t in o.data.loop_triangles])
def triangleCoords(g):
 v,f=g
 return sorted(tuple(sorted(tuple(round(c,7)for c in v[i])for i in t))for t in f)
orig=importGLB(stock)
bt=triangleCoords(geom(orig['wooden_crate_02_crate']))
lt=geom(orig['wooden_crate_02_lid'])
can=importGLB(candidate)
assert set(can)=={'wooden_crate_02_crate','wooden_crate_02_lid','wooden_crate_02_lid_supports'}
assert can['wooden_crate_02_lid_supports'].parent==can['wooden_crate_02_lid']
bg=geom(can['wooden_crate_02_crate']); lg=geom(can['wooden_crate_02_lid']); pg=geom(can['wooden_crate_02_lid_supports'])
assert triangleCoords(bg)==bt
assert max(v.z for v in lt[0])-max(v.z for v in lg[0]) in (-0.0,0.0) or abs(max(v.z for v in lt[0])-max(v.z for v in lg[0]))<.00001
B=BVHTree.FromPolygons(*bg,all_triangles=True)
L=BVHTree.FromPolygons(*lg,all_triangles=True)
P=BVHTree.FromPolygons(*pg,all_triangles=True)
assert P.overlap(L)
states=[]
for i in range(289):
 off=Vector((max(0,i-160)*.005,0,min(i,160)*.001))
 hit=[len(B.overlap(BVHTree.FromPolygons([p+off for p in v],f,all_triangles=True)))for v,f in (lg,pg)]
 if sum(hit):states.append((i,list(off),hit))
assert not states,states[:10]
report.write_text(json.dumps({'poses':289,'unintendedContacts':0,'originalBodyTrianglesEqual':len(bt),'lidTriangleCount':len(lg[1]),'fittedSupportTriangles':len(pg[1]),'parentingCorrect':True},indent=2))
