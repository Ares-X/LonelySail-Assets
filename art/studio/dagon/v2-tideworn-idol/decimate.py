# Blender 4.3.2 background topology simplification, preserving glTF UV islands.
import bpy
from pathlib import Path
p=Path.cwd()
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(p/'source-geometry.glb'))
o=next(z for z in bpy.context.scene.objects if z.type=='MESH')
src=o.data
assert len(src.polygons)==1000030 and len(src.uv_layers)==1
for name,budget in [('detail',48000),('distance',11300)]:
 bpy.context.view_layer.update()
 for obj in list(bpy.context.view_layer.objects):
  if obj is not None:obj.select_set(False)
 dupe=o.copy();dupe.data=src.copy();bpy.context.collection.objects.link(dupe)
 dupe.name=dupe.data.name='DagonBasalt_'+name
 dupe.select_set(True);bpy.context.view_layer.objects.active=dupe
 dec=dupe.modifiers.new('Atlas preserving simplification','DECIMATE')
 dec.decimate_type='COLLAPSE';dec.use_collapse_triangulate=True;dec.ratio=budget/len(src.polygons)
 bpy.ops.object.modifier_apply(modifier=dec.name)
 assert len(dupe.data.polygons)<budget+20
 for f in dupe.data.polygons:f.use_smooth=True
 bpy.ops.export_scene.gltf(filepath=str(p/(name+'-geometry.glb')),use_selection=True,export_yup=True,export_materials='NONE',export_texcoords=True,export_normals=True,export_animations=False)
 print(name,len(dupe.data.vertices),len(dupe.data.polygons),flush=True)
 mesh=dupe.data;bpy.data.objects.remove(dupe,do_unlink=True);bpy.data.meshes.remove(mesh)

