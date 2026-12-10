"""Make only the far mesh; cull triangle density while retaining the original corneal cap."""
import argparse,json,math,sys
from pathlib import Path
import bpy
ap=argparse.ArgumentParser()
ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
ap.add_argument('--triangles',type=int,default=4800)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.input.resolve()),merge_vertices=True)
o,=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
def num_faces():return sum(len(p.vertices)-2 for p in o.data.polygons)
def in_cap(v):
 x,gz,y=v.co
 return x>.451 and math.hypot(y-.0681,-gz-.0053)<.105
def cornea_coords():return {tuple(round(q,7)for q in v.co)for v in o.data.vertices if in_cap(v)}
before=cornea_coords()
vs=o.vertex_groups.new(name='Protected corneal cap')
vs.add([v.index for v in o.data.vertices if in_cap(v)],1,'REPLACE')
m=o.modifiers.new('Protected QEM','DECIMATE')
m.decimate_type='COLLAPSE';m.ratio=a.triangles/num_faces();m.use_collapse_triangulate=True
m.vertex_group=vs.name;m.vertex_group_factor=300.0;m.invert_vertex_group=True
bpy.ops.object.modifier_apply(modifier=m.name)
count=num_faces();cornea=len(cornea_coords());retained=len(cornea_coords()&before)
o.data.validate();o.data.update()
print(json.dumps({'beforeCap':len(before),'afterCap':cornea,'exactRetainedCap':retained,'initialTriangles':count,'triangles':num_faces()},sort_keys=True))
assert num_faces()<6000 and num_faces()>2000, num_faces()
assert retained >= len(before)*.48, (retained,len(before))
bpy.ops.export_scene.gltf(filepath=str(a.output.resolve()),export_format='GLB',use_selection=True,
 export_yup=True,export_animations=False,export_tangents=False,export_draco_mesh_compression_enable=False)
