"""A single static exterior asset; preserve measured vessel silhouette/spar locations."""
import argparse,json,sys
from pathlib import Path
import bmesh,bpy
from mathutils.kdtree import KDTree
import numpy as np
p=argparse.ArgumentParser()
for label in ('source','rig','out'):p.add_argument(label,type=Path)
p.add_argument('--triangles',type=int,default=110000)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.source.resolve()),merge_vertices=True)
o,=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
def count():return sum(len(p.vertices)-2 for p in o.data.polygons)
n=count();assert 244000<n<460000,n
ref=np.load(a.rig)
k=KDTree(len(ref))
for i,xyz in enumerate(ref):k.insert(xyz,i)
k.balance()
def native(v):return (v.co.x,v.co.z,-v.co.y)
def locked(v):
 p=native(v)
 return p[1]>.407 or k.find(p)[2]<.00073
ids=[v.index for v in o.data.vertices if locked(v)]
pins={tuple(round(q,7)for q in native(v))for v in o.data.vertices if locked(v)}
assert len(pins)>21000
mask=o.vertex_groups.new(name='Measured rig and sail perimeters')
mask.add(ids,1,'REPLACE')
dec=o.modifiers.new('Protected static exterior QEM','DECIMATE')
dec.decimate_type='COLLAPSE';dec.ratio=a.triangles/n;dec.use_collapse_triangulate=True
dec.vertex_group=mask.name;dec.invert_vertex_group=True;dec.vertex_group_factor=160.
bpy.ops.object.modifier_apply(modifier=dec.name)
b=bmesh.new();b.from_mesh(o.data)
def zero(f):
 A,B,C=[tuple(v.co)for v in f.verts];u=[y-x for x,y in zip(A,B)];v=[z-x for x,z in zip(A,C)]
 cr=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
 return sum(q*q for q in cr)<=4e-26
b.verts.index_update()
seen=set();remove=[];duplicate=zeroCount=0
for f in b.faces:
    key=tuple(sorted(v.index for v in f.verts))
    if zero(f):
        remove.append(f);zeroCount+=1;continue
    if key in seen:
        remove.append(f);duplicate+=1;continue
    seen.add(key)
if remove:
    bmesh.ops.delete(b,geom=remove,context='FACES_ONLY');b.to_mesh(o.data);o.data.update()
b.free()
assert len(remove)<100 and abs(count()-a.triangles)<100,(len(remove),count())
for f in o.data.polygons:f.use_smooth=True
repairBefore=count()
validationCleaned=o.data.validate(verbose=True,clean_customdata=False)
validationFacesRemoved=repairBefore-count()
assert 0<=validationFacesRemoved<=32,(repairBefore,count())
assert not o.data.validate(clean_customdata=False)
retained=len(pins&{tuple(round(q,7)for q in native(v))for v in o.data.vertices if locked(v)})
assert retained==len(pins),(retained,len(pins))
bpy.ops.export_scene.gltf(filepath=str(a.out.resolve()),export_format='GLB',use_selection=True,export_yup=True,
    export_tangents=False,export_animations=False,export_draco_mesh_compression_enable=False)
report={'coarseTriangles':n,'outputTriangles':count(),'weldedPositionLockCount':retained,
 'removedDegenerateFaces':zeroCount,'removedDuplicateFaces':duplicate,'blenderValidationCleaned':validationCleaned,'blenderValidationFacesRemoved':validationFacesRemoved,'builderVertices':len(o.data.vertices)}
a.out.with_suffix('.build.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
