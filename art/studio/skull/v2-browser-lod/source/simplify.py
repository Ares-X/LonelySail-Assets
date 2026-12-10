"""Reduce the skull without filling cavities or repainting its embedded source material."""
import argparse,json,math,sys
from pathlib import Path
import bpy,bmesh
import numpy as np
from mathutils.kdtree import KDTree
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('out',type=Path)
p.add_argument('--triangles',type=int,choices=(70000,48000),required=True)
p.add_argument('--rims',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.source.resolve()),merge_vertices=True)
o,=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
def count():return sum(len(p.vertices)-2 for p in o.data.polygons)
n=count();assert 91000<n<=440000,n
rim=np.load(a.rims)
k=KDTree(len(rim))
for i,v in enumerate(rim):k.insert(v,i)
k.balance()
def point(v):
    return (v.co.x,v.co.z,-v.co.y)
def at_rim(v):
    x,y,z=point(v)
    # Unlike a sharp crest, the nasal septum's opposing walls can be close,
    # nearly parallel and smoothly shaded. Preserve the full core volume here.
    paired_nasal_core=.104<x<.323 and -.067<y<.100 and abs(z)<.053
    return paired_nasal_core or k.find((x,y,z))[2]<=.006
ids=[v.index for v in o.data.vertices if at_rim(v)]
originalPins={tuple(round(x,7)for x in point(v))for v in o.data.vertices if at_rim(v)}
assert len(originalPins)>5200
guard=o.vertex_groups.new(name='Immutable measured aperture lips')
guard.add(ids,1,'REPLACE')
def reduce(t,count):
    m=o.modifiers.new('Source QEM','DECIMATE');m.decimate_type='COLLAPSE';m.ratio=t/count;m.use_collapse_triangulate=True
    m.vertex_group=guard.name;m.invert_vertex_group=True;m.vertex_group_factor=250.
    bpy.ops.object.modifier_apply(modifier=m.name)
# Isolate morphology before applying a tighter cut. No voxelization, hole filling, solidifier or smoothing displacement.
reduce(92000,n)
n1=count();assert 91000<n1<93000,n1
reduce(a.triangles,n1)
nm=count()
bm=bmesh.new();bm.from_mesh(o.data)
def zero(f):
    AA,BB,CC=[tuple(v.co)for v in f.verts];u=[b-a for a,b in zip(AA,BB)];v=[c-a for a,c in zip(AA,CC)]
    cr=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
    return sum(q*q for q in cr)<=4e-26
bad=[f for f in bm.faces if zero(f)]
if bad:bmesh.ops.delete(bm,geom=bad,context='FACES_ONLY');bm.to_mesh(o.data);o.data.update()
bm.free()
assert len(bad)<50 and abs(count()-a.triangles)<120,(len(bad),count())
for f in o.data.polygons:f.use_smooth=True
assert not o.data.validate()
retained=len(originalPins&{tuple(round(t,7)for t in point(v))for v in o.data.vertices if at_rim(v)})
assert retained==len(originalPins),(retained,len(originalPins))
bpy.ops.export_scene.gltf(filepath=str(a.out.resolve()),export_format='GLB',use_selection=True,export_yup=True,
    export_tangents=True,export_animations=False,export_draco_mesh_compression_enable=False)
print(json.dumps(dict(inputTriangles=n,stageOneTriangles=n1,beforeDegenerateCull=nm,removedZeroArea=len(bad),
    triangles=count(),fixedCavityCoordinates=retained,blenderVertices=len(o.data.vertices)),sort_keys=True))
