# Blender 4.3.2 background topology simplification, preserving glTF UV islands.
import bpy, bmesh
from pathlib import Path
p=Path.cwd()
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(p/'source-geometry.glb'))
o=next(z for z in bpy.context.scene.objects if z.type=='MESH')
src=o.data
assert len(src.polygons)==1000098 and len(src.uv_layers)==1
# Join scan/atlas vertex duplicates before collapse; UV data are per-corner, not positional seams.
mesh=bmesh.new()
mesh.from_mesh(src)
before=len(mesh.verts)
bmesh.ops.remove_doubles(mesh,verts=list(mesh.verts),dist=.000015)
bmesh.ops.recalc_face_normals(mesh,faces=list(mesh.faces))
print('welded identical source seam positions:',before,'->',len(mesh.verts),flush=True)
mesh.to_mesh(src);mesh.free();src.update()
assert len(src.uv_layers)==1
for name,budget in [('detail',42000),('distance',6200)]:
 bpy.context.view_layer.update()
 for obj in list(bpy.context.view_layer.objects):
  if obj is not None:obj.select_set(False)
 dupe=o.copy();dupe.data=src.copy();bpy.context.collection.objects.link(dupe)
 dupe.name=dupe.data.name='WeatheredMonolith_'+name
 dupe.select_set(True);bpy.context.view_layer.objects.active=dupe
 dec=dupe.modifiers.new('Atlas preserving simplification','DECIMATE')
 dec.decimate_type='COLLAPSE';dec.use_collapse_triangulate=True;dec.ratio=budget/len(src.polygons)
 bpy.ops.object.modifier_apply(modifier=dec.name)
 assert len(dupe.data.polygons)<budget+20
 for f in dupe.data.polygons:f.use_smooth=True
 clean=dupe.data.validate(verbose=False,clean_customdata=True)
 assert not dupe.data.validate(verbose=False,clean_customdata=True), "changed after validation"
 print("normalized exported mesh data", name, clean, flush=True)
 bpy.ops.export_scene.gltf(filepath=str(p/(name+'-geometry.glb')),use_selection=True,export_yup=True,export_materials='NONE',export_texcoords=True,export_normals=True,export_animations=False)
 print(name,len(dupe.data.vertices),len(dupe.data.polygons),flush=True)
 mesh=dupe.data;bpy.data.objects.remove(dupe,do_unlink=True);bpy.data.meshes.remove(mesh)

