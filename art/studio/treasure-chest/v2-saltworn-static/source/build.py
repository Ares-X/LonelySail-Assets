"""Static maritime chest v2; preserve v1 exterior, axis-correct, reduce one mesh."""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix
p=argparse.ArgumentParser()
p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--triangles',type=int,required=True)
p.add_argument('--save-source',type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert a.triangles in (28000,8000)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.input.resolve()),merge_vertices=True)
o,=[x for x in bpy.context.scene.objects if x.type=='MESH']
o.name='TreasureChestStatic';bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
o.data.transform(Matrix.Rotation(-math.pi/2,4,'Z'))
bottom=min(x.co.z for x in o.data.vertices);assert abs(bottom+.317325145)<1e-6
for v in o.data.vertices:v.co.z-=bottom
o.data.update()
def count():return sum(len(f.vertices)-2 for f in o.data.polygons)
def dims():
 return [max(v.co[k]for v in o.data.vertices)-min(v.co[k]for v in o.data.vertices) for k in (0,2,1)]
before=count()
assert 98000<before<=98762,before
raw_dims=dims()
dec=o.modifiers.new('UV-preserving geometry simplify','DECIMATE');dec.decimate_type='COLLAPSE';dec.ratio=a.triangles/before;dec.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier=dec.name)
assert abs(count()-a.triangles)<=500,count()
before_clean=count()
repaired=o.data.validate(verbose=False)
o.data.update()
assert not o.data.validate(verbose=False),'mesh is still invalid before export'
assert 0<=before_clean-count()<=12,(before_clean,count())
assert len(o.data.uv_layers)==1 and len(o.data.materials)==1
for f in o.data.polygons:f.use_smooth=True
for i,x in enumerate(dims()):assert abs(x-raw_dims[i])<.01, (dims(),raw_dims)
assert abs(min(v.co.z for v in o.data.vertices))<.006
if a.save_source:
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(a.save_source.resolve()))
bpy.ops.export_scene.gltf(filepath=str(a.output.resolve()),export_format='GLB',use_selection=True,
 export_yup=True,export_tangents=True,export_animations=False,export_draco_mesh_compression_enable=False)
print(json.dumps({'triangles':count(),'meshVertices':len(o.data.vertices),'importedTriangles':before,'dimensionsXYZm':dims(),'preSimplifyDimensionsXYZm':raw_dims,'openingAnimation':False,'repairedBeforeExport':repaired,'duplicateFacesRemoved':before_clean-count(),'geometryNotes':'One scanned exterior, no simulated opening lid or interior; LOD only'},sort_keys=True))

