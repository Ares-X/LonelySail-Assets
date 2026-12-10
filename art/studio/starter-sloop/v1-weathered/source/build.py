"""Game art edit for the owner-provided starter sailboat; run with Python + NumPy + Pillow."""
import argparse, hashlib, io, json, math, struct
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image

SHA='b883e9c675a0da5568ead63e78749976f2f0958a0479143ce19dd9e75f10f98e'
p=argparse.ArgumentParser()
p.add_argument('input',type=Path);p.add_argument('output',type=Path)
q=p.parse_args();raw=q.input.read_bytes()
assert hashlib.sha256(raw).hexdigest()==SHA, 'Expected exact owner-provided GLB'
N=struct.unpack_from('<I',raw,12)[0];src=json.loads(raw[20:20+N]);buf=raw[28+N:]
def access(i):
 a=src['accessors'][i];b=src['bufferViews'][a['bufferView']]
 k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
 t={5126:'<f4',5125:'<u4'}[a['componentType']]
 return np.frombuffer(buf,t,a['count']*k,b.get('byteOffset',0)+a.get('byteOffset',0)).reshape((-1,k))
def normal(x):
 a=np.asarray(x,dtype=np.float64);return a / max(1e-12,float(np.linalg.norm(a)))
old=access(0)[:,[0,2,1]].copy()
old[:,2]*=-1
P=old.copy()
P[:,[0,2]]*=-1  # bake source node transform, then align bow with game +Z
Nrm=access(1)[:,[0,2,1]].copy()
Nrm[:,0]*=-1
UV=access(2)
F=access(3).reshape((-1,3))
U,I=np.unique(np.round(old,5),axis=0,return_inverse=True)
par=np.arange(len(U))
def root(i):
 while i!=par[i]:par[i]=par[par[i]];i=par[i]
 return i
for a,b,c in I[F]:
 par[root(a)]=root(b);par[root(a)]=root(c)
groups=defaultdict(list)
for i,row in enumerate(I[F]):groups[root(row[0])].append(i)
assert len(F)==9529 and len(groups)==167 and [len(groups[i]) for i in (1950,2660,3325,935,2462)]==[776,393,78,280,50]
gids=np.zeros(len(F),int)
for i,v in groups.items():gids[v]=i

G=P[F]
cr=np.cross(G[:,1]-G[:,0],G[:,2]-G[:,0])
size=np.linalg.norm(cr,axis=1)
is_sail=(gids==2660)&(size>0.00029)&(np.abs(cr[:,0])>.62*size)
assert is_sail.sum()>40
is_hull=gids==1950
# Direct clipping in canvas plane (forward Z and height Y), not alpha punching.
# Most cuts look irregular because adjacent tapered convex pieces overlap.
# Positions are authored in the *old* sail survey; convert old Z to canonical +Z.
def ccw(t):
 a=np.asarray(t,np.float64).copy();a[:,0]*=-1
 area=np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1))
 return a if area>0 else a[::-1]
tear_groups={
 'leech-fork':[
  [(.39,-.083),(.433,-.104),(.496,-.115),(.486,-.062),(.435,-.073)],
  [(.405,-.081),(.425,-.111),(.478,-.125),(.454,-.094)],
  [(.425,-.069),(.459,-.044),(.485,-.045),(.454,-.079)],
 ],
 'split-upper':[
  [(.257,.173),(.279,.180),(.303,.208),(.297,.219),(.279,.207)],
  [(.274,.181),(.286,.188),(.315,.202),(.308,.207),(.286,.203)],
 ],
 'split-mid':[
  [(.337,.020),(.356,.028),(.381,.061),(.375,.068),(.354,.050)],
  [(.356,.034),(.377,.044),(.391,.043),(.383,.056),(.369,.056)],
 ],
 'wormhole-foot':[
  [(.081,-.111),(.091,-.114),(.101,-.103),(.101,-.095),(.087,-.098)],
  [(.145,-.103),(.150,-.109),(.159,-.102),(.154,-.090)],
 ]
}
cuts=[ccw(x) for a in tear_groups.values() for x in a]
def sided(a,b,pt):
 x=b-a;v=pt[[2,1]]-a;return float(x[0]*v[1]-x[1]*v[0])
def split(poly,a,b):
 side=[sided(a,b,x) for x in poly];inside=[];outs=[]
 for i,(x,d) in enumerate(zip(poly,side)):
  if d>=-1e-11:inside.append(x)
  if d<=1e-11:outs.append(x)
  j=(i+1)%len(poly);e=side[j]
  if d*e<0 and abs(d)>1e-11 and abs(e)>1e-11:
   v=x+(poly[j]-x)*d/(d-e);inside.append(v);outs.append(v)
 return inside,outs
def subtract(poly,cut):
 candidates=poly;pieces=[]
 for a,b in zip(cut,np.roll(cut,-1,axis=0)):
  if len(candidates)<3:break
  candidates,out=split(candidates,a,b)
  if len(out)>=3:pieces.append(out)
 return pieces
def triangle_area(pts):
 return .5*float(np.linalg.norm(np.cross(pts[1,:3]-pts[0,:3],pts[2,:3]-pts[0,:3])))
def triangulate(poly):
 for i in range(1,len(poly)-1):
  t=np.asarray([poly[0],poly[i],poly[i+1]])
  if triangle_area(t)>1e-10:yield t
def row(pos,n,uv,col):return np.r_[pos,n,uv,col]
data=np.concatenate([P,Nrm,UV,np.ones((len(P),3))],axis=1)
part=defaultdict(list)
def timber(x,y,z):
 # Subtle wood exposure near plank edges with interrupted tide stain.
 # Uses painted wood atlas underneath; colors below are linear multipliers.
 roll=.5+.5*math.sin(11*z+6*y)
 tide=.5+.5*math.tanh((y+.339+math.sin(z*11)*.007+math.cos(z*29)*.003)/.023)
 salt=(.5+.5*math.sin(z*25+math.sin(y*57)*.8))*.35+.07
 return np.array([.68,.72,.74])+.13*roll+.12*tide+salt*.13
def canvas(x,y,z):
 grey=.87+.13*(.5+.5*math.sin(13*z-12*y))* (.6+.4*(.5+.5*math.cos(23*z+6*y)))
 return np.array([grey*.98,grey*.97,grey*.91])
areas=[0.,0.];n_removed=0
for i,v in enumerate(F):
 r=data[v].copy();g=gids[i]
 if g in (935,2462): # one superfluous barrel and ornamental pennant removed
  n_removed+=1;continue
 if is_sail[i]:
  for k,x in enumerate(r):r[k,8:]=canvas(*x[:3])
  areas[0]+=triangle_area(r)
  polys=[list(r)]
  for cut in cuts:
   # A quick 2-D reject avoids touching any physically intact patch.
   a=r[:,:3][:,[2,1]]
   if np.any(a.max(0)<cut.min(0)) or np.any(a.min(0)>cut.max(0)):continue
   polys=[piece for pg in polys for piece in subtract(pg,cut)]
  for pg in polys:
   for tri in triangulate(pg):
    part['cloth'].append(tri);areas[1]+=triangle_area(tri)
 elif is_hull[i]:
  for k,x in enumerate(r):r[k,8:]=timber(*x[:3])
  part['hull'].append(r)
 elif g==3325:
  r[:,8:]=(.78,.82,.81);part['rudder'].append(r)
 elif g==1918:part['barrel'].append(r)
 else:
  if r[:,1].max()<-.245:r[:,8:]=(.81,.83,.84)
  part['static'].append(r)

# Locate real outer cloth on both sides, then add sewn, slightly raised repairs
# that follow its local shape. Patches in the opposite layers always move with
# the main sail shape key. Nothing is attached to the mast/boom by accident.
orig= data[F[is_sail]]
clips=[]
for t in orig:
 yz=t[:,[2,1]]
 if abs(np.linalg.det(np.stack([yz[1]-yz[0],yz[2]-yz[0]])))<1e-9:continue
 M=np.linalg.inv(np.stack([yz[1]-yz[0],yz[2]-yz[0]],axis=1))
 clips.append((t,yz,M))
def project(z,y,side):
 hits=[]
 for t,yz,m in clips:
  u,v=m@([z,y]-yz[0])
  if min(u,v,1-u-v)>=-2e-6:hits.append(t[0]+u*(t[1]-t[0])+v*(t[2]-t[0]))
 if not hits: raise ValueError((z,y,'not on original cloth'))
 return max(hits,key=lambda t:t[0]*side)
patch_material_col=[(.322,.337,.299),(.369,.323,.232)]
patch_zones=[
  # clockwise relaxed corner placement; one hand-sewn larger canvas scrap,
  # a smaller repair below the upper sail split in an older color.
  [(-.166,-.064),(-.250,-.053),(-.241,.013),(-.170,.003)],
  [(-.221,.100),(-.159,.120),(-.179,.169),(-.228,.147)],
]
for patch_id,verts in enumerate(patch_zones):
 order=list(range(4))
 ar=sum(verts[k][0]*verts[(k+1)%4][1]-verts[k][1]*verts[(k+1)%4][0] for k in range(4))
 if ar<0:verts=verts[::-1]
 for side in (-1,1):
  # Quilt with 8x8 subpanels, sampled onto the actual sail shape at each point.
  loft=[]
  for j in range(9):
   for k in range(9):
    u=k/8;v=j/8;a,b,c,d=np.asarray(verts)
    z,y=(1-v)*((1-u)*a+u*b)+v*((1-u)*d+u*c)
    hit=project(z,y,side).copy()
    hit[0]+=(.00165+.00052*math.sin(math.pi*u)*math.sin(math.pi*v))*side
    hit[3:6]=normal(np.array([side,.015,.014]))
    hit[6:8]=(u,v);hit[8:]=np.array(patch_material_col[patch_id])*(.77+.16*abs(math.sin(17*u-14*v+.8))+.065*math.sin(v*69+u*4))
    loft.append(hit)
  for j in range(8):
   for k in range(8):
    i=j*9+k
    for ix in [(i,i+1,i+10),(i,i+10,i+9)]:
     t=np.asarray([loft[n] for n in ix])
     if np.cross(t[1,:3]-t[0,:3],t[2,:3]-t[0,:3])[0]*side<0:t=t[::-1]
     part['patch'].append(t)
  # Little contrasting physical saddle stitches offset just above the patch.
  # Draw narrow slanted ribbons instead of painting repeated rectangles.
  for k,a in enumerate(verts):
   a=np.asarray(a);b=np.asarray(verts[(k+1)%4]);t=normal(b-a)
   interior=np.array([-t[1],t[0]])
   L=float(np.linalg.norm(b-a))
   for j in range(1,round(L/.009)):
    if (j+k*3+patch_id*2)%11==0:continue
    phase=.11*math.sin(j*3.13+k)
    pt=a+(b-a)*((j+phase)/round(L/.009))
    start=pt-interior*(.00151+phase*.0008)
    end=pt+interior*(.0038-phase*.0012)+t*(.0013+phase*.0009)
    seq=[]
    for point in (start-t*.00057,end-t*.00064,end+t*.00064,start+t*.00057):
     h=project(*point,side).copy();h[0]+=.0032*side;h[3:6]=(side,0,0);h[8:]=(.43,.365,.267);seq.append(h)
    for ix in [(0,1,2),(0,2,3)]:
     vv=np.asarray([seq[n] for n in ix]);face=np.cross(vv[1,:3]-vv[0,:3],vv[2,:3]-vv[0,:3])[0]
     if face*side<0:vv=vv[::-1]
     part['stitch'].append(vv)

# Separate real frayed fibres, crossing only verified cut boundaries. A fixed
# seed yields irregular tails rather than a tiled border treatment.
def cut_contains(a):
 return any(all(np.linalg.det(np.stack((d-c,a-c)))>0 for c,d in zip(pp,np.roll(pp,-1,axis=0))) for pp in cuts)
strand_count=0
for k,c in enumerate(cuts):
 for j,(a,b) in enumerate(zip(c,np.roll(c,-1,axis=0))):
  v=normal(b-a);inward=np.array([-v[1],v[0]])
  L=float(np.linalg.norm(b-a))
  if L<.009 or (k+j*3)%4==0:continue
  for side in (-1,1):
   f=(.31+.12*math.sin(k*13.1+j*3.2))
   u=a+(b-a)*f
   begin=u-inward*.0014
   end=u+inward*min(.0065,L*.22)+v*(.0025*math.cos(j*3.1+k))
   if cut_contains(begin) or not cut_contains(end):continue
   try:
    seq=[]
    for i,pt in enumerate((begin-v*.00055,end-v*.00013,end+v*.00013,begin+v*.00055)):
     h=project(*pt,side).copy();h[0]+=(.00048+.0003*math.sin(i*3+k))*side
     h[3:6]=(side,0,0); h[8:]=(.278,.216,.145);seq.append(h)
   except ValueError:continue
   for ix in [(0,1,2),(0,2,3)]:
    t=np.asarray([seq[n] for n in ix]);a0=np.cross(t[1,:3]-t[0,:3],t[2,:3]-t[0,:3])[0]
    if a0*side<0:t=t[::-1]
    part['stitch'].append(t)
   strand_count+=1

# Fit two barged-in repair boards against the *actual* outside of the hull;
# undersides/ends intersect the parent shell, no floating decals.
hs=[]
for t in data[F[is_hull]]:
 yz=t[:,[2,1]]
 m=np.stack([yz[1]-yz[0],yz[2]-yz[0]],axis=1)
 if abs(np.linalg.det(m))>1e-9:hs.append((t,yz,np.linalg.inv(m)))
def hull_x(z,y,side):
 hits=[]
 for t,yz,m in hs:
  a,b=m@([z,y]-yz[0])
  if min(a,b,1-a-b)>=-2e-6:hits.append(t[0,0]+a*(t[1,0]-t[0,0])+b*(t[2,0]-t[0,0]))
 assert hits,(z,y,side)
 return max(hits,key=lambda x:x*side)
for side,z,yl,span in ((-1,.136,-.345,.150),(1,-.208,-.352,.139)):
 V=[];H=.019
 for k in range(7):
  f=k/6;front=z+(f-.5)*span
  for d in (-1,1):
   curl=.00155*math.sin(k*1.98+side);sideY=yl+d*H/2+curl+f*.007
   dx=hull_x(front,sideY,side)
   for inset in (-.0009,.0034):
    V.append(row([dx+inset*side,sideY,front],normal([side,.12,.07]),[f,(d+1)/2],[.197+.034*math.sin(k*4),.175+.014*math.cos(k*5),.136]))
 def add(ix,expected):
  for v in [(ix[0],ix[1],ix[2]),(ix[0],ix[2],ix[3])]:
   tri=np.asarray([V[i] for i in v])
   n=np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3]);n=normal(n)
   if np.dot(n,expected)<0:tri=tri[::-1];n=-n
   tri[:,3:6]=n
   part['scarfs'].append(tri)
 for k in range(6):
  a=k*4
  add([a+1,a+3,a+7,a+5],[side,0,0])
  add([a,a+4,a+5,a+1],[0,-1,0])
  add([a+2,a+3,a+7,a+6],[0,1,0])
  add([a,a+2,a+6,a+4],[-side,0,0])
 add([0,1,3,2],[0,0,-1]);add([24,26,27,25],[0,0,1])
 # Five slightly recessed dark pegs on each new scarf (sparse, no hardware spam).
 for f,d in ((.09,-.35),(.225,.24),(.51,-.14),(.73,.21),(.89,-.31)):
  pz=z+(f-.5)*span;py=yl+d*H+f*.007
  XX=hull_x(pz,py,side)+.0041*side
  center=row([XX,py,pz],[side,0,0],[f,.5],[.046,.039,.03])
  coords=[(math.sin(j*math.pi/3)*.00148,math.cos(j*math.pi/3)*.00155) for j in range(6)]
  ring=[row([XX,py+y,pz+zz],[side,0,0],[f,.5],[.055,.044,.037]) for y,zz in coords]
  for j in range(6):
   tri=np.asarray([center,ring[j],ring[(j+1)%6]])
   if np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])[0]*side<0:tri=tri[::-1]
   part['scarfs'].append(tri)

# GLB carrying one shared baked source atlas plus a tiny original procedural
# repair-cloth atlas. Original input never changed.
doc={'asset':{'version':'2.0','generator':'LonelySail starter-sloop weathered asset builder'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Starter_Sloop','children':[]}],'meshes':[],
     'buffers':[{}],'bufferViews':[],'accessors':[],'images':[],'textures':[],
     'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'materials':[]}
binary=bytearray()
def buffer_view(b,target=None):
 while len(binary)%4:binary.append(0)
 v={'buffer':0,'byteOffset':len(binary),'byteLength':len(b)}
 if target:v['target']=target
 doc['bufferViews'].append(v);binary.extend(b)
 return len(doc['bufferViews'])-1
def img(data,kind,name):
 ii=len(doc['images']);doc['images'].append({'name':name,'mimeType':kind,'bufferView':buffer_view(data)})
 doc['textures'].append({'source':ii,'sampler':0});return ii
def accessor(a,target=34962,detail=True):
 a=np.asarray(a);bb=a.astype(np.float32 if target==34962 else np.uint16,copy=False)
 ob={'bufferView':buffer_view(bb.tobytes(),target),'componentType':5126 if target==34962 else 5123,
     'count':len(a),'type':{1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[a.shape[1] if len(a.shape)>1 else 1]}
 if detail:ob.update({'min':np.min(bb,0).reshape(-1).tolist(),'max':np.max(bb,0).reshape(-1).tolist()})
 doc['accessors'].append(ob);return len(doc['accessors'])-1
def jpg(im,quality):
 a=io.BytesIO();im.save(a,'JPEG',quality=quality,subsampling=0,optimize=True);return a.getvalue()
at=src['bufferViews'][src['images'][0]['bufferView']];a=at.get('byteOffset',0)
original=Image.open(io.BytesIO(buf[a:a+at['byteLength']])).convert('RGB');old_dim=original.size
# Downsample once; true close-up texture detail preserved by in-source A/B.
source_atlas=img(jpg(original.resize((2048,2048),Image.Resampling.LANCZOS),92),'image/jpeg','Owner boat atlas (2048)')
SEED=45455;rng=np.random.default_rng(SEED)
v,u=np.mgrid[:256,:256]/255
relief=.90-.088*(np.sin(u*314+np.sin(v*18)*.43)**8)-.065*(np.sin(v*420+np.sin(u*13)*.31)**8)
grey=(relief-.03*np.sin(u*48+v*23)+rng.normal(0,.024,relief.shape)).clip(0,1)
tif=np.uint8(np.stack([grey,grey*.98,grey*.93],axis=-1)*255)
repimg=img(jpg(Image.fromarray(tif),94),'image/jpeg','Original fine cloth repair weave (256)')
g=.82+.042*np.sin(v*77+1.9*np.sin(u*7))+.033*np.sin(v*210+3*np.sin(u*18+3*v))
g+=.035*np.sin(v*330+2.4*np.sin(u*22))+.025*np.sin(u*32-12*v)
g+=rng.normal(0,.013,g.shape)
g-=.09*np.maximum(0,(.14-u)/.14)+.05*np.maximum(0,(u-.9)/.1)
woodimg=img(jpg(Image.fromarray(np.uint8(np.stack([g,g*.975,g*.93],axis=-1).clip(0,1)*255)),93),'image/jpeg','Original weathered plank grain (256)')
def material(name,rough,texture=None,base=1.):
 m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[base,base,base,1],'metallicFactor':0,'roughnessFactor':rough}}
 if texture is not None:m['pbrMetallicRoughness']['baseColorTexture']={'index':texture}
 doc['materials'].append(m);return len(doc['materials'])-1
mats={
 'hull':material('Paint_Hull_Tarred_Weathered_Wood',.94,source_atlas,.84),
 'cloth':material('Paint_Sail_Faded_Patched_Linen',.96,source_atlas,.875),
 'static':material('Hardware_Used_Oak_and_Rig',.91,source_atlas,.80),
 'rudder':material('Rudder_Waterworn_Oak',.96,source_atlas,.81),
 'barrel':material('Cargo_Barrel_Worn_Oak',.91,source_atlas,.80),
 'patch':material('Repair_Scraps_Natural_Cloth',.97,repimg,.82),
 'stitch':material('Repair_Hand_Stitches',.97,None,.79),
 'scarfs':material('Hull_Repair_Worn_Hand_Planed_Oak',.946,woodimg,.76),
}
# The rest of the hull matches the source. New canvas bend is proportional to
# the static physical sail perimeter; attachments within 0.05 stay immobile.
pivot=np.array([0.,-.384,-.377],dtype='f4')
def dh(pos):
 y=pos[:,1];z=-pos[:,2]
 limits=np.stack([(y+.160+.069*(.44-z)),.358-.846*(.405-z)-y,(.452-(y+.135)*.26)-z,z+(.073+(y+.146)*.16)],axis=1)
 # Approx signed distances to contact zone; deck and solid spars do not move.
 edge=np.maximum(0,limits.min(1));en=np.clip((edge-.012)/.058,0,1);en=en*en*(3-2*en)
 return en*np.clip((y+.19)/.36,0,1)*.026

part_sizes={}
def prim(key,morph=False,loc=None):
 tris=np.asarray(part[key])
 # Quantize only lookup key for dedup; vertices remain authored float32 data.
 flat=tris.reshape((-1,11)).astype('f4')
 distinct,K=np.unique(flat,axis=0,return_inverse=True)
 assert len(distinct)<65536
 pos=distinct[:,:3].copy()
 if loc is not None:pos-=loc
 nor=np.array([normal(x) for x in distinct[:,3:6]])
 p={'attributes':{'POSITION':accessor(pos),'NORMAL':accessor(nor,detail=False),
                   'COLOR_0':accessor(distinct[:,8:],detail=False)},
    'indices':accessor(K,34963),'material':mats[key],'mode':4}
 if key!='stitch':p['attributes']['TEXCOORD_0']=accessor(distinct[:,6:8],detail=False)
 if morph:
  a=np.zeros_like(pos);a[:,0]=dh(pos)
  p['targets']=[{'POSITION':accessor(a)},{'POSITION':accessor(-a)}]
 part_sizes[key]={'tris':len(tris),'vertices':len(distinct)}
 return p
def make(name,role,keys,offset=None,extra=None,morph=False):
 mi=len(doc['meshes']);m={'name':name,'primitives':[prim(k,morph,offset) for k in keys]}
 if morph:m.update({'weights':[0,0],'extras':{'targetNames':['WindPort','WindStarboard']}})
 doc['meshes'].append(m)
 node={'name':name,'mesh':mi,'extras':{'partId':role,**(extra or {})}}
 if offset is not None:node['translation']=offset.tolist()
 doc['nodes'][0]['children'].append(len(doc['nodes']));doc['nodes'].append(node)
make('Hull_External_Wood','hull.external',['hull','scarfs'],extra={'paintChannel':'hull.finish','repairPlanks':2})
make('Deck_Cabin_Rig_Fixed','deck.rig.fixed',['static'])
make('Sail_Cloth_and_Mends','sail.main.gaff',['cloth','patch','stitch'],extra={'paintChannel':'sail.main','prototypeWindMorph':True},morph=True)
make('Rudder_Blade','helm.rudder.blade',['rudder'],offset=pivot,extra={'axis':[0,1,0],'candidatePivot':True})
make('Loose_Cargo_Barrel','deck.cargo.barrel',['barrel'])
doc['nodes'][0]['extras']={'unitNote':'1 normalized length before game fit','orientation':'Y-up,+Z bow',
                           'paintChannels':['hull.finish','sail.main'],'sourceOriginalSha256':SHA}
while len(binary)%4:binary.append(0)
doc['buffers'][0]['byteLength']=len(binary)
encoded=json.dumps(doc,separators=(',',':'),ensure_ascii=True).encode()
encoded+=b' '*((-len(encoded))%4)
q.output.parent.mkdir(parents=True,exist_ok=True)
q.output.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(encoded)+len(binary))+struct.pack('<I4s',len(encoded),b'JSON')+encoded+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
report={'sourceSha256':SHA,'outputSha256':hashlib.sha256(q.output.read_bytes()).hexdigest(),'bytes':q.output.stat().st_size,
        'sourceTriangles':len(F),'sourceTextureSize':old_dim,'removedOrnamentTriangles':n_removed,'parts':part_sizes,
        'mainSailSelectedOriginalTriangles':int(is_sail.sum()),'totalTriangles':sum(d['tris'] for d in part_sizes.values()),
        'originalCanvasArea':areas[0],'cutCanvasArea':areas[1],'removedClothFraction':1-areas[1]/areas[0],
        'properFrames':['core default is yaw-only, no deformation'],'tearGroups':list(tear_groups),'localBladePivot':pivot.tolist(),
        'actualMorphMax':float(max(dh(P[F[is_sail]].reshape(-1,3)))),
        'fittedRepairBoards':2,'validatedBoundaryFibres':strand_count,
        'canonicalBBox':[P.min(0).tolist(),P.max(0).tolist()]}
q.output.with_name('build-proof.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,indent=2))
