import os,bpy,bmesh,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
P=Path(os.environ['SPYGLASS_OUT'])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(P/'spyglass-seat-grafted.glb'))
def mesh(o):
 o.data.calc_loop_triangles();return [o.matrix_world@v.co for v in o.data.vertices],[tuple(x.vertices)for x in o.data.loop_triangles]
base=bpy.data.objects['Spyglass_Cradle'];scope=bpy.data.objects['Spyglass_Telescope']
S,F=mesh(scope);C,G=mesh(base);ot=BVHTree.FromPolygons(S,F,all_triangles=True);ct=BVHTree.FromPolygons(C,G,all_triangles=True)
mat=next(m for m in base.data.materials if 'leather' in m.name);new=[]
for name,lo,hi,span in [('Objective',-.102,-.095,.0083),('Eyepiece',.020,.027,.007)]:
 N=13;M=11;v=[]
 for i in range(N):
  x=lo+(hi-lo)*i/(N-1)
  for j in range(M):
   y=span*(j/(M-1)*2-1)
   p,*_=ot.ray_cast(Vector((x,y,.015)),Vector((0,0,1)),.07)
   q,*_=ct.ray_cast(Vector((x,y,.104)),Vector((0,0,-1)),.09)
   assert p and q and p.z-q.z>.001
   v.append((x,y,p.z-.00055));v.append((x,y,q.z-.0009))
 quads=[]
 for i in range(N-1):
  for j in range(M-1):
   a=2*(i*M+j);bb=a+2;c=a+2*M+2;d=a+2*M
   quads+=((a,bb,c,d),(d+1,c+1,bb+1,a+1))
 perimeter=[[(0,k) for k in range(M)],[(i,M-1)for i in range(N)],[(N-1,k)for k in reversed(range(M))],[(i,0)for i in reversed(range(N))]]
 for side in perimeter:
  for (i,j),(k,l) in zip(side,side[1:]):
   a=2*(i*M+j);b=2*(k*M+l);quads.append((b,a,a+1,b+1))
 me=bpy.data.meshes.new('FittedLiner_'+name);me.from_pydata(v,[],quads)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert all(e.is_manifold for e in bm.edges)
 if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
 bm.to_mesh(me);bm.free();me.materials.append(mat)
 o=bpy.data.objects.new('Spyglass_AlignedLiner_'+name,me);bpy.context.collection.objects.link(o);new.append(o)
 vv,ff=mesh(o)
 t=BVHTree.FromPolygons(vv,ff,all_triangles=True)
 assert len(t.overlap(ct))>0
 assert not any(t.overlap(BVHTree.FromPolygons([q+Vector((0,0,k*.0005)) for q in S],F,all_triangles=True)) for k in range(161))
 print(name,'matched scope underside, .55mm design gap, 161 lift poses clear')
bpy.ops.object.select_all(action='DESELECT')
for o in new:o.select_set(True)
bpy.context.view_layer.objects.active=new[0]
bpy.ops.export_scene.gltf(filepath=str(P/'fitted-leather-liners.glb'),export_format='GLB',use_selection=True)
bpy.data.libraries.write(str(P/'fitted-leather-liners.blend'),set(new),compress=True)
