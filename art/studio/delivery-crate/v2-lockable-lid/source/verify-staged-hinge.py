import bpy,sys,math,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
D=bpy.data.objects
h=D['delivery_lid_pivot'];h.rotation_mode='XYZ';s=D['delivery_latch_slide'];s0=s.location.copy()
names=['wooden_crate_01','wooden_crate_01_lid','delivery_tongue','delivery_lift_tab']
def tr(o):
 o.data.calc_loop_triangles()
 return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(f.vertices)for f in o.data.loop_triangles],all_triangles=True)
fixed=[o for o in D if o.type=='MESH'and o.name.startswith('delivery_keeper')]
guides=[o for o in D if o.type=='MESH'and (o.name.startswith('delivery_slide_rail')or o.name.startswith('delivery_rail_rivet'))]
check=['wood','keeper','guides','lidToKeeper']
mov=[D[n]for n in names[2:]]
b=tr(D[names[0]]);k=[tr(o)for o in fixed]
def clear(r,a):
 s.location.z=s0.z+.05*r
 h.rotation_euler.x=-math.radians(a)
 bpy.context.view_layer.update()
 m=[tr(o)for o in mov];rim=tr(D[names[1]])
 g=[tr(o)for o in guides]
 return [sum(len(q.overlap(b)) for q in m),sum(len(q.overlap(p))for p in k for q in m),
   sum(len(q.overlap(p))for p in g for q in m),sum(len(rim.overlap(p))for p in k)]
hingefixed=[o for o in D if o.type=='MESH'and (o.name.startswith('delivery_hinge_fixed')or o.name.startswith('delivery_hinge_pin'))]
hingemoving=[o for o in D if o.type=='MESH'and o.name.startswith('delivery_hinge_moving')]
ft=[tr(o) for o in hingefixed]
hb=[]
for j in range(401):
 h.rotation_euler.x=-math.radians(j/4)
 bpy.context.view_layer.update()
 li=tr(D[names[1]])
 mt=[tr(o)for o in hingemoving]
 hb.append([j/4,sum(len(p.overlap(q))for p in mt for q in ft),sum(len(p.overlap(b))for p in mt),sum(len(p.overlap(li))for p in ft)])
print('HINGE',[(j,sum(x[j]>0 for x in hb),max(x[j]for x in hb))for j in (1,2,3)])
assert not any(any(x[1:]) for x in hb), 'Hinge intersects along its swing'
h.rotation_euler.x=0;bpy.context.view_layer.update()
states=[clear(j/100,0) for j in range(101)]+[clear(1,j/10)for j in range(1,1001)]
reject=[clear(0,j/10)[1] for j in range(41)]
proof={n:{'badPoses':sum(bool(p[i])for p in states),'peakPairs':max(p[i]for p in states)}for i,n in enumerate(check)}
print('REIMPORTED',len(states),proof,'lockStopsAt',next((i/10 for i,n in enumerate(reject)if n),None))
assert all(v['badPoses']==0 for v in proof.values()), proof
assert any(reject), 'Latch fails to hold closed'
