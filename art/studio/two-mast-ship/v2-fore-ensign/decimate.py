"""Preserve original position and winding at both seam-fixed exports."""
from pathlib import Path
import bpy,bmesh
w=Path.cwd()
for fn,budget in [('hull',72000),('flag',2200)]:
 for x in list(bpy.data.objects):bpy.data.objects.remove(x,do_unlink=True)
 bpy.ops.import_scene.gltf(filepath=str(w/('source-'+fn+'.glb')))
 o=next(z for z in bpy.context.scene.objects if z.type=='MESH');src=o.data
 bm=bmesh.new();bm.from_mesh(src);before=len(bm.verts);beforeFaces=len(bm.faces)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000014);bm.to_mesh(src);bm.free();src.update()
 print(fn,'weld vertices',before,len(src.vertices),'faces',beforeFaces,len(src.polygons),flush=True)
 for x in bpy.context.view_layer.objects:x.select_set(False)
 o.select_set(True);bpy.context.view_layer.objects.active=o
 m=o.modifiers.new('Native seam-safe collapse','DECIMATE');m.decimate_type='COLLAPSE';m.use_collapse_triangulate=True
 m.ratio=budget/len(src.polygons);bpy.ops.object.modifier_apply(modifier=m.name)
 for f in o.data.polygons:f.use_smooth=True
 prior=o.data.validate(clean_customdata=True,verbose=False);assert not o.data.validate(clean_customdata=True,verbose=False)
 bpy.ops.export_scene.gltf(filepath=str(w/(fn+'-geometry.glb')),use_selection=True,export_materials='NONE',export_yup=True,export_normals=True,export_texcoords=True,export_animations=False)
 print(fn,len(o.data.vertices),len(o.data.polygons),prior,flush=True)
