"""Protect exact source support rim and carved overhangs while reducing planar stone."""
import argparse,json,math,sys
from pathlib import Path
import bpy
import bmesh
ap=argparse.ArgumentParser()
ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
ap.add_argument('--triangles',type=int,choices=(24000,9200),required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.input.resolve()),merge_vertices=True)
o,=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
def count():return sum(len(p.vertices)-2 for p in o.data.polygons)
def protected(v):
    x,nz,y=v.co; z=-nz
    # Maintain exact bottom anchors along the outer ring, and the front tentacle ridges.
    return (y<-.492 and math.hypot(x,z)>.238) or (x>.139 and .117<y<.34 and abs(z)>.035)
orig=count();assert 37000<=orig<=37219,orig
old={tuple(round(p,7)for p in v.co)for v in o.data.vertices if protected(v)}
mask=o.vertex_groups.new(name='Foot rim and face carving')
mask.add([v.index for v in o.data.vertices if protected(v)],1,'REPLACE')
dec=o.modifiers.new('Constrained stone decimation','DECIMATE');dec.decimate_type='COLLAPSE';dec.ratio=a.triangles/orig;dec.use_collapse_triangulate=True
dec.vertex_group=mask.name;dec.invert_vertex_group=True;dec.vertex_group_factor=220.
bpy.ops.object.modifier_apply(modifier=dec.name)
# Real raw position tolerance; don't re-triangulate or alter unaffected stone.
mesh=bmesh.new();mesh.from_mesh(o.data)
def zero(f):
    p,q,r=[tuple(v.co)for v in f.verts];u=[b-a for a,b in zip(p,q)];v=[c-a for a,c in zip(p,r)]
    cr=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
    return sum(x*x for x in cr)<=4e-26
bad=[f for f in mesh.faces if zero(f)]
if bad:bmesh.ops.delete(mesh,geom=bad,context='FACES_ONLY');mesh.to_mesh(o.data);o.data.update()
mesh.free()
assert not o.data.validate()
after={tuple(round(p,7)for p in v.co)for v in o.data.vertices if protected(v)}
assert len(after&old)==len(old),(len(after&old),len(old))
assert abs(count()-a.triangles)<125 and len(o.data.materials)==1 and len(o.data.uv_layers)==1,count()
# Actual geometric corners remain sharp; avoid every scan triangle shining independently.
for f in o.data.polygons:f.use_smooth=True
o.data.set_sharp_from_angle(angle=math.radians(47))
bpy.ops.export_scene.gltf(filepath=str(a.output.resolve()),export_format='GLB',use_selection=True,
  export_yup=True,export_tangents=True,export_animations=False,export_draco_mesh_compression_enable=False)
print(json.dumps({'inputTriangles':orig,'triangles':count(),'protectedCoordinateVertices':len(old),'retainedExactly':len(after&old),
    'degenerateFacesRemoved':len(bad)},sort_keys=True))
