import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
args=sys.argv[sys.argv.index('--')+1:]
stock,destination=map(Path,args)
if hashlib.sha256(stock.read_bytes()).hexdigest()!='92277c877f9a1564f2525ae6e36840ec28b478cea7974aaa70b20f96d5e283a8':
 raise ValueError('Unexpected original delivery crate')
bpy.ops.import_scene.gltf(filepath=str(stock.resolve()))
def geom(n):
 o=bpy.data.objects[n];o.data.calc_loop_triangles()
 return [o.matrix_world@v.co for v in o.data.vertices],[tuple(f.vertices)for f in o.data.loop_triangles]
def bvh(v,f):return BVHTree.FromPolygons(v,f,all_triangles=True)
def pos(v,axis,angle):
 q=Vector((0,*axis));m=Matrix.Rotation(math.radians(angle),3,'X')
 return [q+m@(p-q)for p in v]
bv,bf=geom('wooden_crate_01');lv,lf=geom('wooden_crate_01_lid');hv,hf=geom('wooden_crate_01_latch')
bt=bvh(bv,bf)
def pairs(x,y):return set(x.overlap(y))
body=bpy.data.objects['wooden_crate_01']
body.data.calc_loop_triangles()
ringIds={t.polygon_index for t in body.data.loop_triangles if all(abs(bv[i].x)<.008 and bv[i].y<-.192 and .244<bv[i].z<.268 for i in t.vertices)}
assert len(ringIds)==72,len(ringIds)
fixed_ids=ringIds
from itertools import product
quad=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def box(x,y,z):
 return [Vector(p)for p in product(x,y,z)],[(a,b,c)for a,b,c,d in quad]+[(a,c,d)for a,b,c,d in quad]
def join(parts):
 v=[];f=[]
 for vs,fs in parts:
  f.extend(tuple(i+len(v)for i in face)for face in fs);v.extend(vs)
 return v,f
# Replace only existing latch mesh + its keeper ring. The new tongue must retract before opening.
keeper=join([box((-.022,.022),(-.222,-.2147),(.264,.315)),
 box((-.022,-.013),(-.216,-.1985),(.263,.315)),
 box((.013,.022),(-.216,-.1985),(.263,.315)),box((-.022,.022),(-.205,-.192),(.263,.272))])
fixed=bvh(*keeper)
tongue=box((-.009,.009),(-.214,-.210),(.269,.330))
import bmesh
pivot=(.210,.310)
from mathutils import Quaternion
dest=destination.resolve();dest.mkdir(exist_ok=True,parents=True)
lid=bpy.data.objects['wooden_crate_01_lid']
obj=bpy.data.objects['wooden_crate_01_latch'];bpy.data.objects.remove(obj,do_unlink=True)
bm=bmesh.new();bm.from_mesh(body.data);bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.faces[i]for i in fixed_ids],context='FACES')
bm.to_mesh(body.data);bm.free()
def empty(name,xyz):
 q=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(q);q.location=xyz
 return q
hinge=empty('delivery_lid_pivot',(0,*pivot))
latch=empty('delivery_latch_slide',(0,0,0));latch.parent=hinge
latch.location=(0,-pivot[0],-pivot[1])
bpy.context.view_layer.update()
def parent(q,p):
 bpy.context.view_layer.update();mw=q.matrix_world.copy();q.parent=p;q.matrix_world=mw
parent(lid,hinge)
iron=bpy.data.materials.new('Weathered low-gloss forged iron')
iron.use_nodes=True
p=iron.node_tree.nodes.get('Principled BSDF')
p.inputs['Base Color'].default_value=(.061,.049,.033,1)
p.inputs['Metallic'].default_value=.78;p.inputs['Roughness'].default_value=.47
dark=bpy.data.materials.new('Blackened retaining pin')
dark.use_nodes=True
p=dark.node_tree.nodes.get('Principled BSDF')
p.inputs['Base Color'].default_value=(.034,.032,.031,1)
p.inputs['Metallic'].default_value=.81;p.inputs['Roughness'].default_value=.5
def cube(name,x,y,z,mat=iron,relative=None,rounding=.00035):
 v,f=box(x,y,z);mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],[tuple(q)for q in quad]);mesh.update()
 obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(mat)
 bpy.context.view_layer.objects.active=obj
 bevel=obj.modifiers.new('Worn along corners','BEVEL');bevel.width=rounding;bevel.segments=2
 bpy.ops.object.modifier_apply(modifier=bevel.name)
 if relative:parent(obj,relative)
 return obj
def cyl(name,location,r,depth,material,relative=None):
 bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=depth,location=location,rotation=(math.pi/2,0,0))
 q=bpy.context.object;q.name=name;q.data.materials.append(material)
 if relative:parent(q,relative)
 return q
cube('delivery_keeper_crown',(-.022,.022),(-.222,-.2147),(.264,.315))
for sign in (-1,1):
 sides=tuple(sorted((sign*.013,sign*.022)))
 cube('delivery_keeper_web_'+str(sign),sides,(-.216,-.1985),(.263,.315))
cube('delivery_keeper_base',(-.022,.022),(-.205,-.192),(.263,.272))
cube('delivery_tongue',(-.009,.009),(-.214,-.210),(.269,.330),dark,latch,.00024)
cube('delivery_lift_tab',(-.011,.011),(-.226,-.210),(.326,.333),iron,latch)
for sign in (-1,1):
 sides=tuple(sorted((sign*.0145,sign*.0195)))
 cube('delivery_slide_rail_'+str(sign),sides,(-.216,-.192),(.316,.349),iron,hinge)
 cyl('delivery_keeper_rivet_'+str(sign),(sign*.016,-.223,.277),.0027,.003,dark)
 cyl('delivery_rail_rivet_'+str(sign),(sign*.0175,-.218,.340),.0021,.004,dark,hinge)
def ring(name,x0,x1,ri,ro,relative=None):
 v=[];faces=[];n=16
 for x,r in ((x0,ro),(x1,ro),(x0,ri),(x1,ri)):
  v.extend((x,pivot[0]+r*math.cos(math.tau*j/n),pivot[1]+r*math.sin(math.tau*j/n))for j in range(n))
 for j in range(n):
  k=(j+1)%n
  faces.extend(((j,k,k+n,j+n),(k+2*n,j+2*n,j+3*n,k+3*n),(k,j,j+2*n,k+2*n),(j+n,k+n,k+3*n,j+3*n)))
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],faces);m.update()
 q=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(q);q.data.materials.append(dark)
 if relative:parent(q,relative)
 return q
for x,tag in ((-.224,'L'),(.224,'R')):
 cube('delivery_hinge_fixed_leaf_'+tag,(x-.029,x+.029),(.191,.201),(.263,.2965),iron)
 for k,(a,b) in enumerate(((-.029,-.012),(.012,.029))):
  ring('delivery_hinge_fixed_knuckle_'+tag+str(k),x+a,x+b,.0034,.0076)
  cube('delivery_hinge_fixed_web_'+tag+str(k),(x+a,x+b),(.198,.212),(.296,.306),iron)
 cube('delivery_hinge_moving_leaf_'+tag,(x-.010,x+.010),(.191,.214),(.316,.337),iron,hinge)
 ring('delivery_hinge_moving_knuckle_'+tag,x-.010,x+.010,.0034,.0076,hinge)
 bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.003,depth=.061,location=(x,*pivot),rotation=(0,math.pi/2,0))
 pin=bpy.context.object;pin.name='delivery_hinge_pin_'+tag;pin.data.materials.append(dark)
 for off in (-.018,.018):cyl('delivery_hinge_fixed_rivet_'+tag,(x+off,.202,.279),.0026,.004,dark)
 cyl('delivery_hinge_moving_rivet_'+tag,(x,.202,.327),.0026,.004,dark,hinge)
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Delivery-Crate-Sliding-Latch.blend'))
bpy.ops.export_scene.gltf(filepath=str(dest/'Delivery-Crate-Sliding-Latch.glb'),export_format='GLB')
print('STAGED',len(body.data.polygons),len(lid.data.polygons))
