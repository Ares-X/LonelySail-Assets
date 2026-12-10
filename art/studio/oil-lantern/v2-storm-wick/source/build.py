"""Convert exact V1 decoded data to a controllable, local GLB asset (not game integration)."""
import argparse, hashlib, io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image

SHA='48b4e9cca2a3d952aee87c3e18b370de0f0453fabd4904188ba6b74e5f8bfe2b'
A=argparse.ArgumentParser();A.add_argument('--input',default='oil-lantern-v1.glb');A.add_argument('--out',default='model.glb');a=A.parse_args()
baseSrc=Path(a.input).read_bytes();assert hashlib.sha256(baseSrc).hexdigest()==SHA
p=np.fromfile('pos.bin','<f4').reshape(-1,3)
norm=np.fromfile('normal.bin','i1').reshape(-1,4)[:,:3].astype(float)
norm/=np.linalg.norm(norm,axis=1)[:,None];norm=norm.astype('<f4')
uv=np.fromfile('uv.bin','<f4').reshape(-1,2)
f=np.fromfile('index.bin','<u2').reshape(-1,3)
assert len(p)==7616 and len(f)==11316 and np.isfinite(norm).all()
base=np.asarray(Image.open('base-source.jpg').resize((1024,1024),Image.Resampling.LANCZOS).convert('RGB')).astype(float)/255.
def soft(lo,hi,v):
 q=np.clip((v-lo)/(hi-lo),0,1);return q*q*(3.-2.*q)
fc=p[f].mean(1);u0=np.clip(np.int32(uv[f].mean(1)*1024),0,1023)
rgb=base[u0[:,1],u0[:,0],:];rad=np.linalg.norm(fc[:,[0,2]],axis=1)
# Rigid outer cage sits beyond the measured shell radius. Geometry excludes
# the collar and foot, and old chroma is a weak tie-breaker near the cage.
early=(fc[:,1]>-.139)&(fc[:,1]<.117)
rr=np.linalg.norm(p[f][:,:,[0,2]],axis=2);near=(rr.min(1)>.138)&(rad<.169)
stain=(rgb[:,0]>.190)&(rgb[:,0]-rgb[:,1]>.090)&(rgb[:,0]-rgb[:,2]>.15)
glass=early&near&((rad<.1605)|stain)
assert 390 < glass.sum() < 1200,glass.sum()
shell_f=f[~glass];glass_f=f[glass]
assert len(shell_f)+len(glass_f)==len(f)
# Recolor weathering rather than blanking source relief. Keep silver-bronze
# chipped highlights, soot shadows and dull umber rubs but remove baked orange.
y=.2126*base[:,:,0]+.7152*base[:,:,1]+.0722*base[:,:,2]
mask=soft(.04,.37,y)
patina=soft(-.035,.080,base[:,:,1]-base[:,:,0]+.045)*soft(.12,.29,y)
dust=soft(.31,.75,y)
bronze=np.stack((.111+.63*y,.099+.59*y,.083+.53*y),axis=2)
bronze+=dust[:,:,None]*np.array([.061,.047,.034])
bronze+=patina[:,:,None]*np.array([-.045,.025,.021])
old_amber=soft(.09,.25,base[:,:,0]-base[:,:,1])*(1-patina)
bronze=bronze*(1-old_amber[:,:,None]*.14)
bronze=np.clip(bronze,.020,.79)
orm=np.asarray(Image.open('orm-source.jpg').resize((512,512),Image.Resampling.LANCZOS).convert('RGB')).astype(float)/255.
orm[:,:,1]=np.clip(orm[:,:,1]*.55+.34,.48,.93)
orm[:,:,2]=np.clip(orm[:,:,2]*.70+.14,.14,.86)
raw_n=np.asarray(Image.open('normal-source.png').resize((512,512),Image.Resampling.LANCZOS).convert('RGB')).astype(float)/127.5-1
raw_n/=np.maximum(1e-8,np.linalg.norm(raw_n,axis=2))[:,:,None]
def image_data(rgb,mode):
 b=io.BytesIO();d=Image.fromarray(np.rint(np.clip(rgb,0,1)*255).astype(np.uint8))
 if mode=='PNG':d.save(b,format=mode,optimize=True)
 else:d.save(b,format=mode,quality=90,subsampling=0,optimize=True)
 return b.getvalue()

j={'asset':{'version':'2.0','generator':'LonelySail sea-oil-lantern reproducible V2'},'scenes':[{'nodes':[0]}],
    'scene':0,'nodes':[],'meshes':[],'samplers':[{'wrapS':33071,'wrapT':33071,'magFilter':9729,'minFilter':9987}],
    'textures':[],'images':[],'materials':[],'accessors':[],'bufferViews':[]}
data=bytearray()
def view(payload,target=None):
 data.extend(b'\0'*(-len(data)%4));d=dict(buffer=0,byteOffset=len(data),byteLength=len(payload))
 if target:d['target']=target
 j['bufferViews'].append(d);data.extend(payload);return len(j['bufferViews'])-1
def attr(axis,ctype,typ,target,limits=False):
 d=dict(bufferView=view(axis.tobytes(),target),componentType=ctype,count=len(axis),type=typ)
 if limits:d.update(min=axis.min(0).tolist(),max=axis.max(0).tolist())
 j['accessors'].append(d);return len(j['accessors'])-1
def mesh(name,P,N,F,mat,UV=None):
 idx=attr(F.reshape(-1).astype('<u2'),5123,'SCALAR',34963)
 d=dict(POSITION=attr(P.astype('<f4'),5126,'VEC3',34962,True),NORMAL=attr(N.astype('<f4'),5126,'VEC3',34962))
 if UV is not None:d['TEXCOORD_0']=attr(UV.astype('<f4'),5126,'VEC2',34962)
 j['meshes'].append(dict(name=name,primitives=[dict(attributes=d,indices=idx,material=mat)]));return len(j['meshes'])-1
def mesh_subset(name,F,mat):
 old,remap=np.unique(F.ravel(),return_inverse=True)
 assert np.array_equal(old[remap],F.ravel())
 i=mesh(name,p[old],norm[old],remap.reshape(-1,3),mat,uv[old] if mat==0 else None)
 if mat==1:
  x,y,z=p[old].T
  strips=.5+.22*np.sin(65*x+32*z+7*y)+.14*np.sin(96*x-119*z-.7*y)+.14*np.sin(21*x+29*z+13*y)
  chimney=.75+.25*soft(.027,.115,y)
  vapor=np.clip(.68+.22*strips+.095*soft(-.08,.08,y),.61,1)
  rgba=np.column_stack((vapor*.97,vapor,vapor*.94,chimney)).astype('<f4')
  j['meshes'][i]['primitives'][0]['attributes']['COLOR_0']=attr(rgba,5126,'VEC4',34962)
 return i
def tex(name,content,mime):
 j['images'].append(dict(name=name,bufferView=view(content),mimeType=mime))
 j['textures'].append(dict(source=len(j['images'])-1,sampler=0))
 return len(j['textures'])-1
albedo=tex('Storm bronze, soot, and rubbed binding',image_data(bronze,'JPEG'),'image/jpeg')
rough=tex('Aged metal and cloth ORM',image_data(orm,'JPEG'),'image/jpeg')
normal_map=tex('Retained source surface relief',image_data(raw_n*.5+.5,'PNG'),'image/png')
j['materials']=[
 dict(name='LanternHousing_AgedBronze',pbrMetallicRoughness=dict(baseColorTexture={'index':albedo},metallicRoughnessTexture={'index':rough},
                        baseColorFactor=[.87,.84,.79,1.],metallicFactor=.79,roughnessFactor=.96),
      normalTexture=dict(index=normal_map,scale=.72),emissiveFactor=[0.,0.,0.]),
 dict(name='LanternGlass_SmokyClear',pbrMetallicRoughness=dict(baseColorFactor=[.219,.234,.193,.37],metallicFactor=0,roughnessFactor=.26),
      alphaMode='BLEND',emissiveFactor=[0.,0.,0.]),
 dict(name='LanternWick_CharredCotton',pbrMetallicRoughness=dict(baseColorFactor=[.099,.059,.026,1.],metallicFactor=.25,roughnessFactor=.88),emissiveFactor=[0.,0.,0.]),
 dict(name='LanternFlame_Off',pbrMetallicRoughness=dict(baseColorFactor=[.83,.32,.084,0],metallicFactor=0,roughnessFactor=.9),
      alphaMode='BLEND',doubleSided=True,emissiveFactor=[0.,0.,0.]),
]
mat_names=['LanternHousing','LanternGlass','LanternWick','LanternFlame']
M=[mesh_subset(mat_names[0],shell_f,0),mesh_subset(mat_names[1],glass_f,1)]

def round_part(rings, nx, wiggle=False, fit=None):
 pts=[];F=[]
 for k,(yy,rx,rz,dx,dz) in enumerate(rings):
  for i in range(nx):
   a=i*2*np.pi/nx
   d=1+(.07*np.sin(3*a+.54*k)+.025*np.sin(7*a-.48*k) if wiggle else 0)
   if fit is not None:
    radius=fit(yy-.092,a)+.0012
    pts.append((np.cos(a)*radius,yy,np.sin(a)*radius))
   else:pts.append((dx+np.cos(a)*rx*d,yy,dz+np.sin(a)*rz*d))
 for k in range(len(rings)-1):
  for i in range(nx):
   a=k*nx+i;b=k*nx+(i+1)%nx
   F += [(a,a+nx,b+nx),(a,b+nx,b)]
 hi=len(pts)-nx
 for i in range(1,nx-1):
  F.extend([(0,i,i+1),(hi,hi+i+1,hi+i)])
 P=np.asarray(pts);F=np.asarray(F)
 # Base+top beveled normals from accumulated face normals.
 uvw=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
 n=np.zeros_like(P);[np.add.at(n,F[:,k],uvw) for k in range(3)]
 n/=np.linalg.norm(n,axis=1)[:,None]
 return P,n,F

# Fit a dark lower burner plate to the actual collar in two horizontal
# rings, behind the glass. The separate wick is seated, not floating
# over a hollow opaque source surface.
seedfaces=p[shell_f];aa=seedfaces[:,0];E=seedfaces[:,1]-aa;D=seedfaces[:,2]-aa
seats=[]
def collar(gy,ang):
 ray=np.array([np.cos(ang),0,np.sin(ang)])
 cc=np.cross(ray,D);det=(E*cc).sum(1);inv=np.where(abs(det)>1e-12,1./np.where(abs(det)>1e-12,det,1.),0.)
 dr=np.array([0,gy,0])-aa
 u=(dr*cc).sum(1)*inv;g=np.cross(dr,E);v=(ray*g).sum(1)*inv;s=(D*g).sum(1)*inv
 hit=(abs(det)>1e-12)&(s>.114)&(s<.207)&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
 if not hit.any():raise RuntimeError(('collar misses',gy,ang))
 result=float(s[hit].min());seats.append(result);return result
parts=[round_part([(-.071,.0,.0,0,0),(-.057,.0,.0,0,0)],36,fit=collar),
       round_part([(-.062,.092,.084,0.,0.),(-.037,.095,.087,0.,0.),(-.020,.082,.076,0.,0.),(-.013,.061,.054,0.,0.)],36),
       round_part([(-.017,.032,.031,0.,0.),(-.010,.040,.037,0.,0.),(-.001,.028,.025,0.,0.),(.002,.024,.022,0.,0.)],24),
       round_part([(-.001,.012,.009,0.,0.),(.006,.011,.008,0.,0.),(.019,.010,.008,.002,0.),(.021,.008,.007,.003,0.)],18)]
VP=[];VN=[];VF=[];s=0
for v,n,t in parts:VP.extend(v);VN.extend(n);VF.extend(t+s);s+=len(v)
M.append(mesh(mat_names[2],np.array(VP),np.array(VN),np.array(VF),2))
V,N,F=round_part([(.011,.0017,.0017,0,0),(.026,.013,.010,.001,0),(.041,.017,.014,.0018,.002),(.057,.014,.011,.002,.006),
                  (.071,.012,.008,.008,.007),(.086,.0075,.0045,.009,.008),(.101,.004,.0025,.014,.004),
                  (.117,.0008,.0008,.019,-.001)],28,True)
M.append(mesh(mat_names[3],V,N,F,3))
j['nodes']=[
 dict(name='SeaOilLantern',children=[1,2,3],extras={'defaultPower':0,'variant':'storm-oil-v2','units':'metres','orientation':'Y-up'}),
 dict(name=mat_names[0],mesh=M[0]),
 dict(name=mat_names[1],mesh=M[1]),
 dict(name='WickAnchor',translation=[0.,-.092,0.],children=[4,5],extras={'pointLightOffsetY':.054}),
 dict(name=mat_names[2],mesh=M[2]),
 dict(name=mat_names[3],mesh=M[3]),
]
while len(data)%4:data.append(0)
j['buffers']=[{'byteLength':len(data)}]
meta=json.dumps(j,separators=(',',':')).encode();meta+=b' '*(-len(meta)%4)
payload=struct.pack('<4sII',b'glTF',2,28+len(meta)+len(data))+struct.pack('<I4s',len(meta),b'JSON')+meta+struct.pack('<I4s',len(data),b'BIN\0')+data
Path(a.out).write_bytes(payload)
old,built=len(baseSrc),len(payload)
print(json.dumps({'source_sha256':SHA,'sha256':hashlib.sha256(payload).hexdigest(),'bytes':[old,built],'bytesSaved':old-built,
'sourceTriangles':len(f),'housingTriangles':len(shell_f),'glassTriangles':len(glass_f),'wickTriangles':len(VF),'flameTriangles':len(F),
'triangles':len(f)+len(VF)+len(F),'source_shell_positions_preserved':True,
'meshoptRequiredAfter':False,'workingTextureSizes':[1024,512,512],
'defaultOn':False,'namedNodes':mat_names+['WickAnchor'],'collarFitRayCount':len(seats),'collarRadiusRange':[min(seats),max(seats)],'sourceBounds':[p.min(0).tolist(),p.max(0).tolist()]},indent=2))
