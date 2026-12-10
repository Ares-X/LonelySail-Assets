import bpy,bmesh,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
import sys, hashlib
D=Path.cwd()
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
assert len(args)==2, 'Usage: blender -b -P build.py -- stock.glb output.glb'
source_path,out_path=map(Path,args)
assert hashlib.sha256(source_path.read_bytes()).hexdigest()=='28baeb9793f1e9ebeb0dccb4b7ca47809c62f5be11bb5fe386d9176c352f16cb'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source_path))
source=next(o for o in bpy.data.objects if o.type=='MESH')
def mask(face):
 points=[source.matrix_world@v.co for v in face.verts]
 return all(.865<q.z<.867 and q.xy.length<.275 for q in points)
def part(name,islid):
 bm=bmesh.new();bm.from_mesh(source.data)
 picked=[f for f in bm.faces if mask(f)!=islid]
 bmesh.ops.delete(bm,geom=picked,context='FACES')
 loose=[v for v in bm.verts if not v.link_faces]
 if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
 me=source.data.copy();me.name=name;bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.matrix_world=source.matrix_world.copy()
 return o
body=part('Barrel_Body',False);lid=part('Barrel_LiftOff_Lid',True)
assert len(lid.data.polygons)==12
bpy.data.objects.remove(source,do_unlink=True)
bpy.context.view_layer.objects.active=lid
lid.select_set(True)
mod=lid.modifiers.new('Closed lid thickness','SOLIDIFY');mod.thickness=.023/lid.scale.z;mod.offset=-1;mod.use_even_offset=True
bpy.ops.object.modifier_apply(modifier=mod.name)
for v in lid.data.vertices:
 v.co.x*=.98;v.co.y*=.98
 world=lid.matrix_world@v.co
 if world.z<.865:
  v.co.x*=.97;v.co.y*=.97
for o in [body,lid]:o.data.calc_loop_triangles()
bodyv=[body.matrix_world@v.co for v in body.data.vertices]
bodyf=[tuple(t.vertices) for t in body.data.loop_triangles]
lv=[lid.matrix_world@v.co for v in lid.data.vertices]
lf=[tuple(t.vertices)for t in lid.data.loop_triangles]
host=BVHTree.FromPolygons(bodyv,bodyf,all_triangles=True)
def ice(d):
 q=BVHTree.FromPolygons([x+Vector((0,0,d)) for x in lv],lf,all_triangles=True)
 return len(q.overlap(host))
levels=[(i*.002,ice(i*.002)) for i in range(151)]
print('clearance',levels[:22], 'maxHigh',max(n for d,n in levels if d>.04))

bpy.ops.export_scene.gltf(filepath=str(out_path),export_format='GLB')
assert max(n for _,n in levels)==0
