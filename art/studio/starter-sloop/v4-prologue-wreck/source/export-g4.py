# blender -b G4-authoring.blend --python export-g4.py -- <outdir>
# Maps the remaining G2 node materials onto engine material ids, applies modifiers, exports model.glb.
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
S = bpy.context.scene
# G2 material -> (engine key, tint) using the sloop palette in src/vessels/sloop-geometry.js
G2 = {
    'G2 plain working-boat timber deck': ('planking', (.226, .176, .115)),
    'G2 plain working-boat timber inner': ('oak', (.120, .078, .047)),
    'G2 plain working-boat timber rim': ('oak', (.223, .154, .094)),
    'G2 plain working-boat timber ends': ('transom', (.120, .078, .047)),
    'Oxidised-dark-forged-iron.001': ('iron', (.088, .086, .073)),
    'Grey-salt-strake.001': ('oak', (.150, .120, .090)),
    'Seat-bleached-transverse.001': ('oak', (.223, .154, .094)),
    'Knee-old-oak.001': ('oak', (.120, .078, .047)),
}
lsm = {m.name.split('.', 1)[1]: m for m in bpy.data.materials if m.name.startswith('lsm')}
root = bpy.data.objects['prologue-wreck.model']
meshes = [o for o in S.objects if o.type == 'MESH']
dg = bpy.context.evaluated_depsgraph_get()
for o in meshes:
    # apply modifiers (bevels) so the GLB carries the real edges
    if o.modifiers:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.clear(); o.data = me
    me = o.data
    if 'Tint' in me.color_attributes: continue
    bm = bmesh.new(); bm.from_mesh(me)
    col = bm.loops.layers.float_color.new('Tint')
    uvl = bm.loops.layers.uv.new('PLANK_UV')
    keys = []
    for slot in o.material_slots:
        keys.append(G2[slot.material.name] if slot.material and slot.material.name in G2 else ('oak', (.12, .078, .047)))
    # grain runs along the longest object axis
    xs = [v.co for v in bm.verts]
    ext = [max(c[i] for c in xs) - min(c[i] for c in xs) for i in range(3)]
    ax = ext.index(max(ext))
    for f in bm.faces:
        key, tint = keys[f.material_index] if keys else ('oak', (.12, .078, .047))
        n = f.normal; across = 2 if ax != 2 else 0
        for l in f.loops:
            l[col] = (*tint, 1)
            l[uvl].uv = (l.vert.co[ax], l.vert.co[across] if abs(n[across]) < .7 else l.vert.co[(ax + 1) % 3])
    bm.to_mesh(me); bm.free()
    for i, (key, _) in enumerate(keys):
        me.materials[i] = lsm.get(key) or lsm['oak']
    for uv in [u for u in me.uv_layers if u.name != 'PLANK_UV']:
        me.uv_layers.remove(uv)
    me.uv_layers['PLANK_UV'].active = True
for o in [o for o in S.objects if o.type == 'MESH']:
    ca = o.data.color_attributes
    ca.active_color = ca['Tint']; ca.render_color_index = ca.find('Tint')
# drop lights/camera and anything not under the model root
for o in list(S.objects):
    top = o
    while top.parent: top = top.parent
    if top != root: bpy.data.objects.remove(o, do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
# three.js GLTFLoader sanitises node names and drops '.', so the GLB uses '_' as the namespace separator.
for o in S.objects:
    o.name = o.name.replace('.', '_')
    if o.type == 'MESH': o.data.name = o.name
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects: o.select_set(True)
path = os.path.join(OUT, 'model.glb')
ex = bpy.ops.export_scene.gltf
cfg = {'filepath': path, 'export_format': 'GLB', 'use_selection': True, 'export_apply': True, 'export_yup': True,
       'export_normals': True, 'export_materials': 'EXPORT', 'export_tangents': False, 'export_extras': True,
       'export_animations': False, 'export_cameras': False, 'export_lights': False, 'export_texcoords': True,
       'export_vertex_color': 'ACTIVE', 'export_all_vertex_colors': False, 'export_draco_mesh_compression_enable': False}
props = set(ex.get_rna_type().properties.keys())
ex(**{k: v for k, v in cfg.items() if k in props})
print('G4_EXPORTED', path, os.path.getsize(path))
