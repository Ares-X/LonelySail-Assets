import bpy,bmesh,math,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=__import__('pathlib').Path(__file__).parent
PathOut=__import__('pathlib').Path(__import__('os').environ.get('SPYGLASS_OUT',str(D)))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'spyglass-separated.glb'))
cradle=bpy.data.objects['Spyglass_Cradle'];optic=bpy.data.objects['Spyglass_Telescope']
def mesh(o):
 o.data.calc_loop_triangles()
 return [o.matrix_world@v.co for v in o.data.vertices],[tuple(t.vertices)for t in o.data.loop_triangles]
def diff(a,b):
 mod=a.modifiers.new(name='Tailored seating relief',type='BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=a;bpy.ops.object.modifier_apply(modifier=mod.name)
o,of=mesh(optic);oc=BVHTree.FromPolygons(o,of,all_triangles=True)
old,oldf=mesh(cradle)
contacts0=len(BVHTree.FromPolygons(old,oldf,all_triangles=True).overlap(oc))
print('initial',contacts0)
# Stock optical axis is x; localized saddles designed around 66.67 mm centre height.
for side,x0,x1,r in [('forward',-.110,-.087,.023),('aft',.0135,.034,.0168)]:
 bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r,depth=x1-x0,location=((x0+x1)/2,0,.0666667),rotation=(0,math.pi/2,0))
 cut=bpy.context.object
 diff(cradle,cut);bpy.data.objects.remove(cut,do_unlink=True)
cv,cf=mesh(cradle);tree=BVHTree.FromPolygons(cv,cf,all_triangles=True)
counts=[len(tree.overlap(BVHTree.FromPolygons([v+Vector((0,0,k*.0005))for v in o],of,all_triangles=True)))for k in range(161)]
print('post relief',counts[:30], 'remaining faces',len(cf));(D/'relief-proof.json').write_text(json.dumps(dict(initialPairs=contacts0,after=counts,min=min(counts),maximum=max(counts),oldFaces=len(oldf),newFaces=len(cf)),indent=2))
if any(counts):raise SystemExit(1)
bpy.data.libraries.write(str(PathOut/'spyglass-seat-candidate.blend'),{cradle,optic},compress=True)
bpy.ops.export_scene.gltf(filepath=str(PathOut/'spyglass-seat-candidate.glb'),export_format='GLB')
