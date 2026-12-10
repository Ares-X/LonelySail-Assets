"""Blender 4.3 background; continuous topology with per-corner UV retained."""
from pathlib import Path
import bpy,bmesh
w=Path.cwd()
for x in list(bpy.data.objects):bpy.data.objects.remove(x,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(w/'source-geometry.glb'));o=next(z for z in bpy.context.scene.objects if z.type=='MESH')
src=o.data;assert len(src.polygons)==935100 and len(src.uv_layers)==1
bm=bmesh.new();bm.from_mesh(src);before=len(bm.verts)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000015)
print('seam weld positions',before,len(bm.verts),flush=True)
bm.to_mesh(src);bm.free();src.update()
for name,budget in [('detail',56000),('distance',10500)]:
 bpy.context.view_layer.update()
 for v in list(bpy.context.view_layer.objects):
  if v:v.select_set(False)
 c=o.copy();c.data=src.copy();c.name=c.data.name='RuinedLighthouse_'+name;bpy.context.collection.objects.link(c);c.select_set(True);bpy.context.view_layer.objects.active=c
 m=c.modifiers.new('Seam-safe topology','DECIMATE');m.decimate_type='COLLAPSE';m.use_collapse_triangulate=True;m.ratio=budget/len(src.polygons);bpy.ops.object.modifier_apply(modifier=m.name)
 for f in c.data.polygons:f.use_smooth=True
 prior=c.data.validate(clean_customdata=True,verbose=False);assert not c.data.validate(clean_customdata=True,verbose=False)
 bpy.ops.export_scene.gltf(filepath=str(w/(name+'-geometry.glb')),use_selection=True,export_materials='NONE',export_yup=True,export_normals=True,export_texcoords=True,export_animations=False)
 print(name,len(c.data.vertices),len(c.data.polygons),prior,flush=True)
 b=c.data;bpy.data.objects.remove(c,do_unlink=True);bpy.data.meshes.remove(b)
