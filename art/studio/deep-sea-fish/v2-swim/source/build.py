"""Create two repaint-free, independently skinned swim LODs from the pinned GLB."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

p=argparse.ArgumentParser()
p.add_argument('input',type=Path)
p.add_argument('output',type=Path)
p.add_argument('--triangles',type=int,required=True)
p.add_argument('--texture-size',type=int,required=True)
p.add_argument('--save-source',type=Path)
p.add_argument('--reuse-decimated',type=Path,help='Skip QEM by using a cached candidate Blender scene from the same target budget')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert 1500 < args.triangles < 100000
assert args.texture_size in (512,1024,2048)
if args.reuse_decimated:
 bpy.ops.wm.open_mainfile(filepath=str(args.reuse_decimated.resolve()))
else:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(args.input.resolve()),merge_vertices=True)
mesh, = [o for o in bpy.context.scene.objects if o.type=='MESH']
mesh.name='DeepSeaFishSkin'
bpy.context.view_layer.objects.active=mesh
bpy.ops.object.select_all(action='DESELECT'); mesh.select_set(True)
count=lambda:sum(len(q.vertices)-2 for q in mesh.data.polygons)
if args.reuse_decimated:
 assert mesh.name=='DeepSeaFishSkin' and mesh.parent and mesh.parent.type=='ARMATURE'
 assert count()==args.triangles,(count(),args.triangles)
 assert all(abs(v.co.y)<=.51 for v in mesh.data.vertices)
 old_rig=mesh.parent
 old_mesh_world=mesh.matrix_world.copy()
 mesh.parent=None
 mesh.matrix_world=old_mesh_world
 for m in list(mesh.modifiers):mesh.modifiers.remove(m)
 for g in list(mesh.vertex_groups):mesh.vertex_groups.remove(g)
 bpy.data.objects.remove(old_rig,do_unlink=True)
 for a in list(bpy.data.actions):
  if a.name=='Swim':bpy.data.actions.remove(a)
 base=1955296
 length=.986573725938797
else:
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 c,s=0.02879305,0.99958539
 mesh.data.transform(Matrix(((c,s,0,0),(-s,c,0,0),(0,0,1,0),(0,0,0,1))))
 y0=min(v.co.y for v in mesh.data.vertices); y1=max(v.co.y for v in mesh.data.vertices)
 pivot=(y1+y0)*0.5
 length=y1-y0
 for v in mesh.data.vertices:
  v.co.y=(v.co.y-pivot)/length
  v.co.x/=length
  v.co.z/=length
 mesh.data.update()
 base=count()
 assert base==1955296,base
 print('DEEP_FISH_DECIMATE_START',base,args.triangles,flush=True)
 dec=mesh.modifiers.new('UV-preserving QEM collapse','DECIMATE')
 dec.decimate_type='COLLAPSE'
 dec.ratio=args.triangles/base
 dec.use_collapse_triangulate=True
 bpy.ops.object.modifier_apply(modifier=dec.name)
post=count()
assert args.triangles*.76 <post<=args.triangles*1.02,post
assert mesh.data.uv_layers, 'Missing original UV after simplification'
for q in mesh.data.polygons:q.use_smooth=True
print('DEEP_FISH_DECIMATE_END',post,flush=True)
# Retain actual source map colors. The original texture pixels are never re-created.
for image in bpy.data.images:
 if image.type!='IMAGE' or min(image.size)<=0:continue
 if max(image.size)>args.texture_size:
  w,h=image.size; f=args.texture_size/max(w,h)
  image.scale(max(1,round(w*f)),max(1,round(h*f)))
  image.pack()

arm=bpy.data.armatures.new('DeepSeaFishSkeleton')
rig=bpy.data.objects.new('DeepSeaFish',arm);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);mesh.select_set(False)
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,x0,y0,z0,x1,y1,z1,parent=None):
 b=arm.edit_bones.new(name); b.head=(x0,y0,z0); b.tail=(x1,y1,z1)
 if parent is not None:b.parent=parent
 return b
z=-.045
body=bone('Body',0,-.29,z,0,.105,z)
tail_a=bone('Tail_Base',0,.105,z,0,.238,z,body)
tail_b=bone('Tail_Mid',0,.238,z,0,.339,z,tail_a)
tail_c=bone('Tail_Wrist',0,.339,z,0,.413,z,tail_b)
bone('Caudal_Fin',0,.413,z,0,.501,z,tail_c)
# Same shape/pivot mirrored; fin feathers smoothly into the fixed body.
for side,mul in [('Port',-1),('Starboard',1)]:
 bone('Pectoral_'+side,mul*.202,-.167,-.065,mul*.370,-.196,-.083,body)
bpy.ops.object.mode_set(mode='OBJECT')
mesh.parent=rig
mod=mesh.modifiers.new('Swim deformation','ARMATURE')
mod.object=rig
groups={b.name:mesh.vertex_groups.new(name=b.name) for b in arm.bones}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)))
 return t*t*(3-2*t)
names=('Body','Tail_Base','Tail_Mid','Tail_Wrist','Caudal_Fin')
rolls=[(.075,.195),(.162,.342),(.255,.421),(.330,.500)]
max_influences=0
for v in mesh.data.vertices:
 x,y,z=v.co
 sw=[smooth(a,b,y)for (a,b)in rolls]
 ww=[1-sw[0],sw[0]-sw[1],sw[1]-sw[2],sw[2]-sw[3],sw[3]]
 # A fin mask requires lateral distance and front-body Y; this leaves gills,
 # eyes, mouth, dorsal armoring and tail untouched.
 fin=.88*smooth(.202,.343,abs(x))*(1-smooth(-.138,-.050,y))*smooth(-.318,-.244,y)*(1-smooth(-.066,-.007,z))
 weights={n:max(0,w)*(1-fin)for n,w in zip(names,ww)}
 weights['Pectoral_'+('Port' if x<0 else 'Starboard')]=fin
 weights={n:w for n,w in weights.items() if w>1e-5}
 max_influences=max(max_influences,len(weights))
 assert len(weights)<=4,weights
 scale=sum(weights.values())
 for n,w in weights.items():groups[n].add([v.index],w/scale,'REPLACE')
scene=bpy.context.scene
scene.render.fps=30
period=60
scene.frame_start=0;scene.frame_end=period
keys=[
 ('Tail_Base','Z',5.3,0.0),
 ('Tail_Mid','Z',8.4,-.72),
 ('Tail_Wrist','Z',11.8,-1.46),
 ('Caudal_Fin','Z',12.8,-2.05),
 ('Pectoral_Port','X',5.0,.8),
 ('Pectoral_Starboard','X',5.0,-.48),
]
rig.animation_data_create()
action=bpy.data.actions.new('Swim')
rig.animation_data.action=action
for name,axis,d,phase in keys:
 b=rig.pose.bones[name];b.rotation_mode='XYZ';ai='XYZ'.index(axis)
 for i in range(0,period+1,2):
  t=2*math.pi*(i%period)/period
  b.rotation_euler[ai]=math.radians(d)*math.sin(t+phase)
  b.keyframe_insert('rotation_euler',frame=i,group=name)
for fc in action.fcurves:
 for key in fc.keyframe_points:key.interpolation='LINEAR'
scene.frame_set(0)

# Keep an exact bind/rest asset in the unplayed default glTF transforms.
# The action is saved on the rig but temporarily detached for the scene pose.
if args.save_source:
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(args.save_source.resolve()))
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True);rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(args.output.resolve()),export_format='GLB',
 use_selection=True,export_yup=True,export_tangents=True,
 export_animations=True,export_animation_mode='ACTIONS',export_skins=True,
 export_frame_range=True,export_force_sampling=True,export_nla_strips=False,
 export_current_frame=False,export_try_sparse_sk=False,export_draco_mesh_compression_enable=False)
print(json.dumps({'sourceTriangles':base,'triangles':post,'vertices':len(mesh.data.vertices),
 'maxSkinInfluences':max_influences,'sourceLength':length,'size':args.texture_size,
 'bakeFps':30,'loopDurationSeconds':2,'joints':list(groups)},sort_keys=True))

