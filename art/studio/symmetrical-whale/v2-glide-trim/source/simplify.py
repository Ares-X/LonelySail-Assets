"""QEM with source UV; this stage deliberately does NOT invent a rig."""
import argparse,json,sys
from pathlib import Path
import bpy
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--triangles',type=int,choices=(20000,7200),required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.source.resolve()),merge_vertices=True)
o,=[o for o in bpy.context.scene.objects if o.type=='MESH']
o.name='SymmetricalWhaleSkin';bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
def count():return sum(len(f.vertices)-2 for f in o.data.polygons)
n=count();assert 109000<n<=112170,n
dec=o.modifiers.new('QEM triangle reduction','DECIMATE');dec.decimate_type='COLLAPSE';dec.ratio=a.triangles/n;dec.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier=dec.name)
old=count();fixed=o.data.validate();o.data.update();assert not o.data.validate()
assert 0<=old-count()<=64,(old,count())
assert abs(count()-a.triangles)<100 and len(o.data.materials)==1 and len(o.data.uv_layers)==1,count()
for f in o.data.polygons:f.use_smooth=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(a.out.resolve()))
bpy.ops.export_scene.gltf(filepath=str(a.out.with_suffix('.glb').resolve()),export_format='GLB',use_selection=True,export_yup=True,
 export_tangents=True,export_animations=False,export_draco_mesh_compression_enable=False)
print(json.dumps({'importedTriangles':n,'triangles':count(),'corrected':fixed,'vertices':len(o.data.vertices)},sort_keys=True))
