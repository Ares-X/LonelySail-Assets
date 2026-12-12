import bpy,sys,os,json,struct,hashlib,math
from pathlib import Path
from collections import Counter
from mathutils import Vector,Matrix
D=Path(sys.argv[sys.argv.index('--')+1]);f=D.parent/'G2-woodline-appearance-private.blend'
sh=hashlib.sha256(f.read_bytes()).hexdigest();assert sh=='0387f394027ef1e5c582a88942877faa26c0555873db7c9b0f85367db53134b9'
bpy.ops.wm.open_mainfile(filepath=str(f))
C=bpy.context; S=C.scene
def asg(p):return [float(p[0]),float(p[2]),float(-p[1])]
def V(a):return Vector((a[0],-a[2],a[1]))
mask=lambda o:(o.type=='MESH' and (o.name.startswith(('near.','pilot.thwart','helm.'))))
meshes=[o for o in S.objects if mask(o)]
assert len(meshes)==22,[(o.name,o.type) for o in meshes]
anchors=[o for o in S.objects if o.type=='EMPTY' and o.name.startswith(('anchor.','helm.rotor'))]
assert len(anchors)>7
def xyz(p):return tuple(round(k*100_000) for k in asg(p))
def facekey(x):return tuple(sorted(x))
def brief(oo):
 names={};fprints={}
 d=C.evaluated_depsgraph_get()
 for root in sorted(oo,key=lambda o:o.name):
  o=root.evaluated_get(d);m=o.to_mesh();m.calc_loop_triangles()
  p=[xyz(o.matrix_world@a.co) for a in m.vertices];g=sorted([facekey([p[i] for i in t.vertices]) for t in m.loop_triangles])
  k=root.name.removeprefix('near.')
  names[k]={'triangles':len(g),'worldMeterFaceSha':hashlib.sha256(json.dumps(g,separators=(',',':')).encode()).hexdigest()}
  fprints[k]=g
  o.to_mesh_clear()
 return names,fprints
before,bfaces=brief(meshes)
beforeAnch={o.name:asg(o.matrix_world.translation) for o in anchors}
assert sum(q['triangles'] for q in before.values())==3032
camera=S.camera
assert camera
S.render.resolution_x=840;S.render.resolution_y=540;S.render.resolution_percentage=100;S.cycles.samples=34;S.cycles.seed=49
S.render.image_settings.file_format='PNG'
views=[('wide-bow',(-7.65,1.90,5.10),(0,.21,0.),9.5),('close-deck',(-5.40,5.58,-5.52),(0,.35,-.09),8.48)]
def shade(tag):
 for k,a,aim,f in views:
  camera.location=V(a); camera.rotation_euler=(V(aim)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=f
  S.render.filepath=str(D/(tag+'-'+k+'.png'));bpy.ops.render.render(write_still=True)
if os.getenv('G3_KEEP_A')!='1':shade('A')
beforeMap={o.name:tuple(slot.material.name for slot in o.material_slots) for o in meshes}
# Freeze a local staging copy from identical evaluated geometry to let actual beveled faces receive the atlas.
DG=C.evaluated_depsgraph_get(); copies=[bpy.data.meshes.new_from_object(o.evaluated_get(DG),preserve_all_data_layers=True,depsgraph=DG) for o in meshes]
for o,new in zip(meshes,copies):
 o.modifiers.clear();o.data=new
afterFreeze,_=brief(meshes)
assert before==afterFreeze,[(k,v,afterFreeze[k]) for k,v in before.items() if v!=afterFreeze[k]]
orig=sorted({m for o in meshes for m in o.data.materials if m is not None},key=lambda x:x.name)
for o in meshes:
 m=o.data
 uv=m.uv_layers.new(name='ATLAS_BASE',do_init=False);m.uv_layers.active=uv;uv.active_render=True
 assert m.uv_layers.active.name=='ATLAS_BASE'
ready=os.getenv('G3_REUSE_EXACT_BAKE')=='1'
if ready:
 uvCheck=json.loads((D/'atlas-uv-witness.json').read_text())
 aPath=D/'G3-atlas-baseColor-1024.jpg';atlasb=aPath.read_bytes()
 assert hashlib.sha256(atlasb).hexdigest()=='e79f38e43914fc09ce910ce9ca560f2c8b60ef0d040e7fd189d28c6e7c8987f3'
 A=bpy.data.images.load(str(aPath),check_existing=False)
 A.colorspace_settings.name='sRGB';A.pack()
 ranges=[x for arr in uvCheck.values() for t in arr for ab in t for x in ab]
 cfg2={'source':'packed baked witness reused without UV change','margin':.007}
 for o in meshes:
  m=o.data;m.calc_loop_triangles();uv=m.uv_layers['ATLAS_BASE']
  hold=uvCheck[o.name.removeprefix('near.')];assert len(hold)==len(m.loop_triangles)
  ls={}
  for p,tex in zip(m.loop_triangles,hold):
   for i,x in zip(p.loops,tex):
    if i in ls:assert ls[i]==x
    ls[i]=x
  assert len(ls)==len(m.loops)
  for i,x in ls.items():uv.data[i].uv=x
  assert [[list(uv.data[i].uv) for i in p.loops] for p in m.loop_triangles]==hold
 print('G3_ATLAS',len(atlasb),hashlib.sha256(atlasb).hexdigest(),flush=True)
else:
 bpy.ops.object.select_all(action='DESELECT')
 for o in meshes:o.select_set(True)
 C.view_layer.objects.active=meshes[0]
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 op=bpy.ops.uv.smart_project
 cfg={'angle_limit':math.radians(67),'island_margin':.009,'area_weight':.20,'scale_to_bounds':True,'correct_aspect':True}
 cfg={k:v for k,v in cfg.items() if k in set(op.get_rna_type().properties.keys())}
 assert 'island_margin' in cfg
 op(**cfg)
 # Selected mesh edits are packed globally in one texture domain, not per part.
 bpy.ops.uv.select_all(action='SELECT')
 op2=bpy.ops.uv.pack_islands
 cfg2={'rotate':True,'margin':.007,'shape_method':'CONCAVE','rotate_method':'ANY','margin_method':'FRACTION'}
 cfg2={k:v for k,v in cfg2.items() if k in set(op2.get_rna_type().properties.keys())}
 op2(**cfg2)
 bpy.ops.object.mode_set(mode='OBJECT')
 A=bpy.data.images.new("G3 planks albedo 1024",width=1024,height=1024,alpha=False,float_buffer=False)
 A.colorspace_settings.name='sRGB';A.generated_color=(0,0,0,1)
 # Read actual UVs for independent occupancy and overlap, partitioned by export node.
 uvCheck={}
 for o in meshes:
  m=o.data;m.calc_loop_triangles();uv=m.uv_layers['ATLAS_BASE']; uv.active_render=True
  uvCheck[o.name.removeprefix('near.')]=[[[float(x) for x in uv.data[i].uv] for i in f.loops] for f in m.loop_triangles]
 (D/'atlas-uv-witness.json').write_text(json.dumps(uvCheck,separators=(',',':')))
 ranges=[x for arr in uvCheck.values() for t in arr for ab in t for x in ab];assert min(ranges)>=-1e-5 and max(ranges)<=1.00001,(min(ranges),max(ranges))
 # Stage an emission-only bake of the original material base colours: no light or AO is baked in.
 for m in orig:
  T=m.node_tree; ns=T.nodes; ls=T.links
  out=next(i for i in ns if i.type=='OUTPUT_MATERIAL')
  bs=next(i for i in ns if i.type=='BSDF_PRINCIPLED')
  q=bs.inputs['Base Color']
  em=ns.new('ShaderNodeEmission')
  if q.is_linked:ls.new(q.links[0].from_socket,em.inputs['Color'])
  else:em.inputs['Color'].default_value=q.default_value
  ls.new(em.outputs[0],out.inputs['Surface'])
  tex=ns.new('ShaderNodeTexImage');tex.image=A
  for n in ns:n.select=False
  tex.select=True;ns.active=tex
 S.render.bake.use_clear=False;S.render.bake.margin=7;S.render.bake.use_selected_to_active=False
 S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=1;S.cycles.use_denoising=False
 for o in meshes:o.select_set(True)
 C.view_layer.objects.active=meshes[0]
 bpy.ops.object.bake(type='EMIT',margin=7,use_clear=False)
 A.file_format='JPEG'; A.filepath_raw=str(D/'G3-atlas-baseColor-1024.jpg')
 S.render.image_settings.quality=90
 A.save()
 atlasb=(D/'G3-atlas-baseColor-1024.jpg').read_bytes();print('G3_ATLAS',len(atlasb),hashlib.sha256(atlasb).hexdigest(),flush=True)
 A.filepath=str(D/'G3-atlas-baseColor-1024.jpg');A.source='FILE';A.reload();A.pack()
 
def pbr(n,metal,rough):
 m=bpy.data.materials.new(n);m.use_nodes=True;m.use_backface_culling=True
 pr=m.node_tree.nodes.get('Principled BSDF');pr.inputs['Metallic'].default_value=metal;pr.inputs['Roughness'].default_value=rough;pr.inputs['Alpha'].default_value=1.
 t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=A;t.extension='EXTEND'
 u=m.node_tree.nodes.new('ShaderNodeUVMap');u.uv_map='ATLAS_BASE'
 m.node_tree.links.new(u.outputs['UV'],t.inputs['Vector']);m.node_tree.links.new(t.outputs['Color'],pr.inputs['Base Color'])
 return m
wood=pbr('prologue old timber | atlas',.0,.89); iron=pbr('prologue oxidised iron | atlas',.56,.73)
for o in meshes:
 m=o.data
 for i,s in enumerate(m.materials):m.materials[i]=iron if ('Oxidised-dark-forged-iron' in s.name) else wood
 for nm in [t.name for t in m.uv_layers if t.name!='ATLAS_BASE']:
  old=m.uv_layers.get(nm)
  if old is not None:m.uv_layers.remove(old)
 m.uv_layers.active=m.uv_layers['ATLAS_BASE'];m.uv_layers.active.active_render=True
 o.name=o.name.removeprefix('near.')
B=bpy.data.objects.new('prologue-wreck.model',None);S.collection.objects.link(B)
B['units']='metres';B['role']='prologue-only private near model';B['axis']='+Y up, +Z bow';B['waterline_reference_game_not_design']=.20
group=meshes+anchors+[B]
for o in group:
 if o!=B and o.parent is None:
  mm=o.matrix_world.copy();o.parent=B;o.matrix_world=mm
C.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
for o in group:o.select_set(True)
C.view_layer.objects.active=B
ex=bpy.ops.export_scene.gltf
excfg={'filepath':str(D/'G3-prologue-wreck-near-standard.glb'),'export_format':'GLB','use_selection':True,'export_apply':False,
'export_yup':True,'export_normals':True,'export_materials':'EXPORT','export_tangents':False,'export_extras':True,
'export_animations':False,'export_cameras':False,'export_lights':False,'export_draco_mesh_compression_enable':False,'export_image_format':'AUTO',
'export_texcoords':True,'export_vertex_color':'NONE','export_all_vertex_colors':False}
excfg={k:v for k,v in excfg.items() if k in set(ex.get_rna_type().properties.keys())}
ex(**excfg)
gpath=D/'G3-prologue-wreck-near-standard.glb';raw=gpath.read_bytes()
gl,ver,tot,jsize,jtype=struct.unpack_from('<5I',raw)
assert (gl,ver,tot,jtype)==(0x46546C67,2,len(raw),0x4e4f534a)
jg=json.loads(raw[20:20+jsize])
# Blender emits two identical Texture wrappers for distinct material nodes.
# Collapse only exact duplicate wrapper records. All binary geometry and image bytes stay exact.
binary0=raw[20+jsize:];binSHA=hashlib.sha256(binary0).hexdigest()
textureWrapBefore=len(jg['textures'])
if textureWrapBefore>1:
 assert all(tex==jg['textures'][0] for tex in jg['textures'])
 for m in jg['materials']:
  t=m['pbrMetallicRoughness']['baseColorTexture']; assert 0<=t['index']<textureWrapBefore;t['index']=0
 jg['textures']=jg['textures'][:1]
 out=json.dumps(jg,separators=(',',':'),ensure_ascii=True).encode();out+=b' '*((-len(out))%4)
 raw=struct.pack('<5I',0x46546c67,2,20+len(out)+len(binary0),len(out),0x4e4f534a)+out+binary0
 gpath.write_bytes(raw); jsize=len(out)
assert hashlib.sha256(raw[20+jsize:]).hexdigest()==binSHA
views0=jg['bufferViews'];bbase=28+jsize
imgs=[]
for im in jg['images']:
 assert 'uri' not in im
 q=views0[im['bufferView']];m=bbase+q.get('byteOffset',0); by=raw[m:m+q['byteLength']];imgs.append(dict(bytes=len(by),sha=hashlib.sha256(by).hexdigest(),mime=im.get('mimeType')))
report0=dict(glbBytes=len(raw),glbSHA=hashlib.sha256(raw).hexdigest(),src=sh,materials=jg.get('materials',[]),images=imgs,
textureCount=len(jg['textures']),textureWrapBefore=textureWrapBefore,samplerCount=len(jg.get('samplers',[])),binaryChunkSHA=binSHA,docExt=jg.get('extensionsUsed',[]),docRequired=jg.get('extensionsRequired',[]),
attributes=sorted(set(tuple(sorted(p['attributes'])) for m in jg['meshes'] for p in m['primitives'])),
triangles=sum(jg['accessors'][p['indices']]['count']//3 for m in jg['meshes'] for p in m['primitives']),nodes=len(jg['nodes']),meshCount=len(jg['meshes']),childRotors=[dict(name=o.get('name'),children=o.get('children'),translation=o.get('translation')) for o in jg['nodes'] if o.get('name')=='helm.rotor.Y-pivot'],
uvPacking=cfg2,rangeUV=[min(ranges),max(ranges)])
assert len(imgs)==len(jg['textures'])==1 and len(jg['materials'])==2,(imgs,len(jg['materials']))
assert not report0['docExt'] and not report0['docRequired'],report0
assert report0['triangles']==3032
assert report0['attributes']==[('NORMAL','POSITION','TEXCOORD_0')],report0['attributes']
# Native standard Blender readback, not just static parsing. Preserve lights and camera; unload original staging mesh objects.
for o in group:bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(gpath))
loaded=[o for o in C.selected_objects if o.type=='MESH']
if len(loaded)!=22:
 loaded=[o for o in S.objects if o.type=='MESH' and not o.name.startswith('far.')]
after,afaces=brief(loaded)
la={o.name:asg(o.matrix_world.translation) for o in S.objects if o.type=='EMPTY' and o.name in beforeAnch}
ea=max(abs(w-v) for k,a in beforeAnch.items() for w,v in zip(a,la[k]))
geom={"rawGeometryNamesTriangles":before,"reimportNamesTriangles":after,"sameCanonicalWorldTriangles1e5":before==after,"anchorCount":len(la),"maxAnchorDifferenceM":ea,
"anchorsBefore":beforeAnch,"anchorsAfter":la,
"worldAxisMode":"Frame x,y-up,+z bow; Blender .gltf standard reader; reimport no device"}
bad=[k for k in before if before[k]!=after.get(k)]; geom['GeometryNamesDiffer'] = bad
report0.update(geom)
(D/'G3-proof.json').write_text(json.dumps(report0,indent=2))
print('G3_VALIDATE',json.dumps({k:v for k,v in report0.items() if k not in ['rawGeometryNamesTriangles','reimportNamesTriangles','materials']},separators=(',',':')),flush=True)
assert ea<1e-5 and len(loaded)==22
S.cycles.samples=34;S.render.image_settings.file_format='PNG';shade('B')

