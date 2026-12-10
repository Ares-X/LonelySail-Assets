import bpy,json,bmesh,sys,hashlib
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent
original,output=map(Path,sys.argv[sys.argv.index('--')+1:])
assert hashlib.sha256(original.read_bytes()).hexdigest()=='7d99bb58022c94037a6678cfdf2b1f44ed62b2ed06060f60a12bb8aa996348d5'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(original))
parts={o.name.rsplit('_',1)[-1]:o for o in bpy.context.scene.objects if o.type=='MESH'}
assert parts.keys()=={'crate','lid'}
lid=parts['lid'];toLocal=lid.matrix_world.inverted()
for k in lid.data.vertices:
 p=lid.matrix_world@k.co
 q=max(0.,min(1.,(.45413-p.z)/(.45413-.38687)))
 k.co=toLocal@(p+Vector((0,0,q*(.43-.38687))))
source=json.loads((D/'support-fits.json').read_text())
m=bpy.data.materials.new('Chest lid supports - worn warm oak');m.use_nodes=True
pr=m.node_tree.nodes.get('Principled BSDF')
pr.inputs['Base Color'].default_value=(.162,.076,.042,1)
pr.inputs['Roughness'].default_value=.89
vertices=[];faces=[]
for p in source['padLocalGeometry']:
 a=len(vertices);vertices.extend([toLocal@Vector(v)for v in p['vertices']]);faces.extend([tuple(a+i for i in f)for f in p['faces']])
mesh=bpy.data.meshes.new('Rim-matched support keys');mesh.from_pydata(vertices,[],faces);mesh.update()
ed=bmesh.new();ed.from_mesh(mesh);bmesh.ops.recalc_face_normals(ed,faces=list(ed.faces));assert all(e.is_manifold for e in ed.edges);ed.to_mesh(mesh);ed.free()
pads=bpy.data.objects.new('wooden_crate_02_lid_supports',mesh);bpy.context.collection.objects.link(pads);pads.parent=lid;pads.data.materials.append(m)
lid['canLiftAlongLocalYUp']=True
lid['previewOnlyNotGameplay']=True
lid['maxTestedVerticalLiftMeters']=.16
lid['maxTestedSideShiftMeters']=.64
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(output.with_suffix('.blend')),compress=True)
bpy.ops.export_scene.gltf(filepath=str(output),export_format='GLB',export_extras=True)
