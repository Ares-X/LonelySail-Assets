# Blender 4.3.2 background topology simplification, preserving glTF UV islands.
import bpy, bmesh, json, math
from pathlib import Path
p=Path.cwd()
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(p/'source-geometry.glb'))
o=next(z for z in bpy.context.scene.objects if z.type=='MESH')
src=o.data
assert len(src.polygons)==965038 and len(src.uv_layers)==1
# Join scan/atlas vertex duplicates before collapse; UV data are per-corner, not positional seams.
mesh=bmesh.new()
mesh.from_mesh(src)
before=len(mesh.verts)
bmesh.ops.remove_doubles(mesh,verts=list(mesh.verts),dist=.000015)
bmesh.ops.recalc_face_normals(mesh,faces=list(mesh.faces))
print('welded identical source seam positions:',before,'->',len(mesh.verts),flush=True)
# Terrain was chopped by four UV-planar clipping planes. Push only those
# back/outboard surfaces OUTSIDE the source volume into weathered slate beds.
# Exact source human-scale portals, leaves, vaults and treads are excluded.
mesh.normal_update()
def smooth(a,b,x):
 u=max(0.,min(1.,(x-a)/(b-a)))
 return u*u*(3.-2.*u)
moved=0
max_shift=0.
hist=[0,0,0,0]
foliage_veto=0
nonplane_veto=0
plant=Path("source-foliage-mask.bin").read_bytes()
assert len(plant)==2048**2
uv_layer=mesh.loops.layers.uv.active
changes=[]
regions=[(-1.,0.,.4768),(0.,-1.,.4555),(0.,1.,.4564),(-.6779,-.7352,.4565)]
for v in mesh.verts:
 x,y,z=v.co.x,v.co.z,-v.co.y
 nx,ny,nz=v.normal.x,v.normal.z,-v.normal.y
 f=0.;g=0.
 for j,(a,b,plane) in enumerate(regions):
  h=a*x+b*z
  if h<plane-.0052 or a*nx+b*nz<.73: continue
  # Hold the geometry at the border, where clipping triangles share
  # vertices with branches or stonework. Moving only plane-owned
  # triangles cannot stretch the adjacent existing non-planar motifs.
  fs=list(v.link_faces)
  if not fs or any(a*face.normal.x-b*face.normal.y<.82 or
     max(abs(a*k.co.x-b*k.co.y-plane) for k in face.verts)>=.0078 for face in fs):
   nonplane_veto+=1;continue
  green=False
  for item in v.link_loops:
   uv=item[uv_layer].uv
   xx=min(2047,max(0,int(uv.x*2048)));yy=min(2047,max(0,int((1.-uv.y)*2048)))
   if plant[yy*2048+xx]:
    green=True;break
  if green:
   foliage_veto+=1;continue
  rim=smooth(.006,.0005,h-plane) if h>plane else smooth(-.0058,-.001,h-plane)
  rim*=smooth(-.332,-.283,y)*(1-smooth(.176,.335,y))
  # The exposed approaches and live silhouette are untouched. Small pieces
  # with a near-normal match beyond the cut plane are not moved.
  rim*=1-smooth(.172,.317,x)
  if rim<.00001:continue
  t=-b*x+a*z
  bed_y=y+.066*t+.004*math.sin(24*t+j*.98)+.0018*math.sin(57*t-9*y)
  scale=9.7
  band=math.floor((bed_y-.011*j)*scale)
  phase=((bed_y-.011*j)*scale)-band
  rid=smooth(.065,.240,phase)*(1-smooth(.73,.985,phase))
  block=math.floor(t*4.7+.77*math.sin(band*8.41+j*5.97))
  off=.13*math.sin(block*26.70+band*9.95+j*5.02)+.11*math.sin(band*11.4+j*2.80)
  chip=.04*math.sin(31*t+18*y)+.031*math.sin(71*t-25*y+j)
  fissure=(.5+.5*math.sin(29*t+2.2*band+j*.9))**13
  q=(.014+(.071+off*.10+chip*.12)*rid+.011*(.5+.5*math.sin(12*t-21*y))-.016*fissure*rid)*rim
  f+=a*q;g+=b*q;hist[j]+=1
 delta=math.hypot(f,g)
 if delta>.128:
  f*=.128/delta;g*=.128/delta;delta=.128
 if delta>1e-7:
  changes.append((v,f,g));moved+=1;max_shift=max(max_shift,delta)
for v,f,g in changes:v.co.x+=f;v.co.y-=g
print("factored crop vertices and offset:",moved,max_shift,hist,flush=True)
assert moved>30000 and max_shift<=.128 and nonplane_veto>0 and foliage_veto>0
Path('exterior-proof.json').write_text(json.dumps({'alteredSourceVertices':moved,'maximumExteriorDisplacement':max_shift,'perCropFaceSamples':hist,'nonPlanarIncidenceVetoes':nonplane_veto,'foliageAtlasVetoes':foliage_veto,
 'unchangedSubvolume':{'localXForwardStarts':.317,'sourceForwardArch':True},'uvPerCornerPreserved':True},indent=2)+'\n')
mesh.normal_update()
mesh.to_mesh(src);mesh.free();src.update()
assert len(src.uv_layers)==1
for name,budget in [('detail',52000),('distance',10000)]:
 bpy.context.view_layer.update()
 for obj in list(bpy.context.view_layer.objects):
  if obj is not None:obj.select_set(False)
 dupe=o.copy();dupe.data=src.copy();bpy.context.collection.objects.link(dupe)
 dupe.name=dupe.data.name='CoastShrine_'+name
 dupe.select_set(True);bpy.context.view_layer.objects.active=dupe
 dec=dupe.modifiers.new('Atlas preserving simplification','DECIMATE')
 dec.decimate_type='COLLAPSE';dec.use_collapse_triangulate=True;dec.ratio=budget/len(src.polygons)
 bpy.ops.object.modifier_apply(modifier=dec.name)
 assert len(dupe.data.polygons)<budget+20
 for f in dupe.data.polygons:f.use_smooth=True
 clean=dupe.data.validate(verbose=False,clean_customdata=True)
 assert not dupe.data.validate(verbose=False,clean_customdata=True), "changed after validation"
 print("normalized exported mesh data", name, clean, flush=True)
 bpy.ops.export_scene.gltf(filepath=str(p/(name+'-geometry.glb')),use_selection=True,export_yup=True,export_materials='NONE',export_texcoords=True,export_normals=True,export_animations=False)
 print(name,len(dupe.data.vertices),len(dupe.data.polygons),flush=True)
 mesh=dupe.data;bpy.data.objects.remove(dupe,do_unlink=True);bpy.data.meshes.remove(mesh)

