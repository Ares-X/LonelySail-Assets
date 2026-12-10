"""Build rigged 16.7 m fin-and-fluke whale from exact v1 geometry."""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('input',type=Path)
p.add_argument('output',type=Path)
p.add_argument('--triangles',type=int,default=18960)
p.add_argument('--save-source',type=Path)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert 3000<=args.triangles<=18960
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(args.input.resolve()),merge_vertices=args.triangles<18960)
mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
mesh.name='HumpbackSkin'
bpy.context.view_layer.objects.active=mesh
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# Import maps source x,y,z to Blender x,-z,y. Source nose is -Z.
# Author coordinates: x=-sourceX, yBlender=sourceZ, zBlender=sourceY.
for v in mesh.data.vertices:v.co.x,v.co.y=-v.co.x,-v.co.y
lo=min(v.co.y for v in mesh.data.vertices);hi=max(v.co.y for v in mesh.data.vertices)
assert abs(lo+.492081791)<1e-5 and abs(hi-.489274174)<1e-5
scale=16.7/(hi-lo);offset=.95-scale*(lo+hi)/2
def point(x,y,z):return (x*scale,y*scale+offset,z*scale)
for v in mesh.data.vertices:v.co=point(*v.co)
mesh.data.update()
count=lambda:sum(len(q.vertices)-2 for q in mesh.data.polygons)
imported=count()
assert imported==(18957 if args.triangles<18960 else 18960),imported
if args.triangles<18960:
 mod=mesh.modifiers.new('UV and profile preserving QEM','DECIMATE')
 mod.decimate_type='COLLAPSE';mod.ratio=args.triangles/imported;mod.use_collapse_triangulate=True
 bpy.ops.object.modifier_apply(modifier=mod.name)
assert args.triangles*.95<=count()<=args.triangles*1.01,(args.triangles,count())
assert len(mesh.data.uv_layers)==1 and len(mesh.data.materials)==1
for q in mesh.data.polygons:q.use_smooth=True

arm=bpy.data.armatures.new('HumpbackSkeleton')
rig=bpy.data.objects.new('HumpbackWhale',arm);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);mesh.select_set(False)
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,A,B,parent=None):
 b=arm.edit_bones.new(name);b.head=point(*A);b.tail=point(*B);b.align_roll(Vector((0,0,1)))
 if parent is not None:b.parent=parent
 return b
body=bone('Body',(0,-.31,.034),(0,.079,.001))
tail0=bone('Tail_Base',(0,.079,.001),(0,.176,.023),body)
tail1=bone('Tail_Mid',(0,.176,.023),(0,.272,.054),tail0)
tail2=bone('Peduncle',(0,.272,.054),(0,.368,.104),tail1)
bone('Fluke',(0,.368,.104),(0,.488,.176),tail2)
for name,s in [('Port',-1),('Starboard',1)]:
 bone('Pectoral_'+name,(s*.102,-.211,-.051),(s*.282,-.094,-.172),body)
bpy.ops.object.mode_set(mode='OBJECT')
mesh.parent=rig
mod=mesh.modifiers.new('Humpback deformation','ARMATURE');mod.object=rig
groups={b.name:mesh.vertex_groups.new(name=b.name)for b in arm.bones}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)))
 return t*t*(3-2*t)
roll=[(.045,.228),(.139,.319),(.225,.403),(.318,.438)]
names=('Body','Tail_Base','Tail_Mid','Peduncle','Fluke')
max_inf=0;fin_vertices=0
for v in mesh.data.vertices:
 x,y,z=v.co.x/scale,(v.co.y-offset)/scale,v.co.z/scale
 s=[smooth(a,b,y)for a,b in roll]
 swim=[1-s[0],s[0]-s[1],s[1]-s[2],s[2]-s[3],s[3]]
 fin=smooth(.097,.213,abs(x))*(1-smooth(-.117,-.037,z))*smooth(-.289,-.231,y)*(1-smooth(-.043,.028,y))
 assert 0<=fin<=1
 if fin>.35:fin_vertices+=1
 weights={k:q*(1-fin)for k,q in zip(names,swim)}
 weights['Pectoral_'+('Port' if x<0 else 'Starboard')]=fin
 weights={k:q for k,q in weights.items()if q>1e-5}
 max_inf=max(max_inf,len(weights));assert len(weights)<=4
 total=sum(weights.values())
 for n,w in weights.items():groups[n].add([v.index],w/total,'REPLACE')

scene=bpy.context.scene;scene.render.fps=30
period=171;scene.frame_start=0;scene.frame_end=period
keys=[('Tail_Base',3.6,0.),('Tail_Mid',5.65,-.59),('Peduncle',7.3,-1.11),('Fluke',8.0,-1.67),('Pectoral_Port',5.5,.74),('Pectoral_Starboard',5.5,-.42)]
rig.animation_data_create();clip=bpy.data.actions.new('Swim');rig.animation_data.action=clip
for n,a,phi in keys:
 b=rig.pose.bones[n];b.rotation_mode='XYZ'
 for f in range(0,period+1,3):
  u=2*math.pi*(f%period)/period
  b.rotation_euler.x=math.radians(a)*(math.sin(u+phi)+.095*math.sin(2*u+phi))
  b.keyframe_insert('rotation_euler',frame=f,group=n)
for c in clip.fcurves:
 for k in c.keyframe_points:k.interpolation='LINEAR'
scene.frame_set(0)
if args.save_source:
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(args.save_source.resolve()))
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(args.output.resolve()),export_format='GLB',use_selection=True,
 export_yup=True,export_tangents=True,export_animations=True,export_animation_mode='ACTIONS',export_skins=True,
 export_frame_range=True,export_force_sampling=True,export_nla_strips=False,export_current_frame=False,
 export_try_sparse_sk=False,export_draco_mesh_compression_enable=False)
print(json.dumps({'triangles':count(),'meshVertices':len(mesh.data.vertices),'importedTriangles':imported,'strongPectoralVertices':fin_vertices,
 'maxSkinInfluences':max_inf,'modelLengthMeters':16.7,'sourceScaleFactor':scale,'topologyReduced':args.triangles<18960,
 'clip':'Swim','durationSeconds':period/30,'boneNames':list(groups)},sort_keys=True))

