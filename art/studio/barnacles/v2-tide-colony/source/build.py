"""Rebuild an attachment-sided barnacle colony after the pinned V1 orthographic view."""
import argparse, hashlib, io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image

SHA='86883fb06d693fe74f08589491e33fc23f77aa71da88449583d0a550354e825d'
args=argparse.ArgumentParser()
args.add_argument('--input',default='barnacles-v1.glb')
args.add_argument('--out',default='model.glb')
args.add_argument('--pos',default='pos.bin')
args.add_argument('--lod',choices=('close','far'),default='close')
a=args.parse_args()
src=Path(a.input).read_bytes();assert hashlib.sha256(src).hexdigest()==SHA
source=np.fromfile(a.pos,'<f4').reshape(-1,3);assert len(source)==513563
M=np.min(source,axis=0);P=np.max(source,axis=0)
AT=840
# Centers and average footprints hand-traced from the exact, aligned +X
# orthographic V1 view. Preserve its branching chevron rather than a grid.
# (pixel X, pixel Y, outer radius pixels, depth/valve mark)
STATIONS=[
 (78,566,28,'v'),(82,515,25,'v'),(119,595,17,'s'),(137,479,34,'v'),
 (166,555,32,'v'),(207,477,36,'v'),(200,412,37,'v'),(238,370,39,'v'),
 (229,303,22,'s'),(269,425,23,'s'),(300,434,37,'v'),(283,494,26,'v'),
 (344,397,31,'v'),(386,388,29,'v'),(417,452,41,'v'),(392,519,29,'s'),
 (372,324,33,'v'),(427,325,37,'o'),(326,253,42,'v'),(383,155,42,'v'),
 (428,211,35,'v'),(484,347,38,'o'),(503,398,39,'v'),(560,411,40,'v'),
 (547,487,42,'v'),(508,274,33,'o'),(551,241,34,'v'),(582,303,32,'v'),
 (615,347,26,'v'),(577,176,38,'v'),(653,180,46,'v'),(620,237,28,'v'),
 (651,271,20,'s'),(759,194,33,'v'),
]
rng=np.random.default_rng(191554)
DEF=[
 [(0,.83,.018),(.18,1.05,.158),(.43,1.00,.347),(.72,.90,.565),
  (.96,.761,.761),(1.,.58,.824),(.83,.421,.881),(.49,.305,.956)],
 [(0,.83,.030),(.24,1.03,.252),(.63,.90,.509),(.99,.662,.806),(.79,.417,.902),(.48,.302,.951)],
]
V=[];C=[];U=[];F=[];seams=[];names=[];depths=[]
def rgba(rgb):
 s=np.clip(rgb,.022,.93)
 return np.rint(np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)*255).astype(np.uint8)
def pt(pos,f,c):
 V.append(pos);U.append(f);C.append(c)
 return len(V)-1
def tri(a,b,c):
 if np.linalg.norm(np.cross(np.asarray(V[b])-V[a],np.asarray(V[c])-V[a]))<2.e-9:raise RuntimeError(('zero shell triangle',a,b,c))
 F.append((a,b,c))

for idx,(px,py,rpx,mode) in enumerate(STATIONS):
 y=(360-py)*(.57/420);z=(420-px)*(.57/420);r=rpx*(.57/420)
 near=(source[:,1]-y)**2+(source[:,2]-z)**2<(r*.80)**2
 assert near.sum()>250
 top=np.quantile(source[near,0],.935)
 h=np.clip(top-M[0],.027,r*rng.uniform(1.13,1.85)+( .028 if rpx>=41 else 0.))
 j=rng.uniform(-.5,.5)
 rotation=rng.uniform(-np.pi,np.pi)
 lean=r*rng.uniform(.035,.34);angleL=rng.uniform(-np.pi,np.pi)
 ell=rng.uniform(.78,1.17);fr=rng.uniform(.91,1.10)
 giant=rpx>=36
 rings=(DEF[0][:2]+DEF[0][3:]) if giant else DEF[1]
 n=(15 if rpx>=41 else 12) if giant else (8 if rpx<=29 else 9)
 if a.lod=='far':
  n=7 if giant else 6
  rings=[(0,.83,.018),(.24,1.04,.252),(.91,.78,.753),(1.,.62,.818),(.57,.36,.955)]
 # Limit the branch footprint near the source edge and vary size enough
 # to give naturally irregular YZ outline, never independent uniform cones.
 r=min(r,(min(P[1]-y,y-M[1],P[2]-z,z-M[2])+.005)/1.12)
 if mode=='o':ell*=1.06
 centerX=float(M[0])
 tone=rng.uniform(-.037,.059);ochre=rng.uniform(-.065,.06);shade=rng.uniform(-1,1)
 dark=np.array([.32+tone*.7,.35+tone*.6,.314+tone*.60])
 light=np.array([.716+tone+ochre*.47,.682+tone,.584+tone-ochre*.73])
 wet=dark*.77+np.array([.015,.021,.011])
 rib_phase=.30+idx*.19
 def warp(x,y0,z0):
  return (x,y+y0,z+z0)
 def shell(t,s,q):
  ob=np.sin(6*q+rib_phase)
  tooth=np.sin(3*q+.23+rotation)*.045 + np.cos(5*q+rotation*.59)*.033
  split=(0.95+.09*ob+.032*np.sin(11.0*q+rotation)+tooth)
  s *= split*fr
  yy=(np.cos(q)*s*r*ell+np.cos(angleL)*lean*t)
  zz=(np.sin(q)*s*r/ell+np.sin(angleL)*lean*t)
  asym=t*.052*np.cos(q+rotation)+t*t*.073*np.sin(2*q-.54+rotation)+t*t*.034*np.cos(4*q+rotation)
  pearl=h*(t+asym)
  return (centerX+pearl, y+yy,z+zz)
 group=[];startF=len(F)
 for k,(t,rscale,v) in enumerate(rings):
  row=[]
  for i in range(n+1):
   raw=i/n*2*np.pi
   q=(raw+rotation)
   t0=t
   if t==0:t0=0.
   p=shell(t0,rscale,q)
   if i==n:p=V[row[0]]
   hull=(1-np.exp(-2.8*t))*(.89+.11*np.sin(q+.62+shade))
   col=wet*(1-hull)+light*hull
   if k==len(rings)-1:col=np.array([.145,.119,.078])*(1+.28*tone)+.016*np.sin(3*q)
   elif k==len(rings)-2:col=(col*.38+np.array([.235,.201,.128])*.62)
   elif t>.87:col*=(1.14+.08*np.sin(q*5+rotation))
   col += .055*np.cos(q*6+idx*.57)*(1 if t>.30 else .3)
   col+=np.array([.03,.046,.014])*np.clip((1-t)*(.47+.67*np.sin(4*q+idx*.17)),0.,1.)
   if a.lod=='far' and k<len(rings)-2:col*=1.10
   row.append(pt(p,(i/n,v),col))
  seams.append((row[0],row[-1]));group.append(row)
 for k in range(len(group)-1):
  A,B=group[k],group[k+1]
  for i in range(n):
   tri(A[i],A[i+1],B[i+1]);tri(A[i],B[i+1],B[i])
 bottom=pt((centerX,y,z),(.18,.019),wet*.6)
 inside=pt((centerX+h*.471,y+np.cos(angleL)*lean*.51,z+np.sin(angleL)*lean*.51),(.69,.968),(.070,.049,.024))
 for i in range(n):
  tri(bottom,group[0][i+1],group[0][i]);tri(inside,group[-1][i],group[-1][i+1])
 if mode!='o':
  # Two separate convex opercular plates leave a true shadow slot along
  # the center; old shells are slightly more parted, not a texture cutout.
  if True:
   fr0=rng.uniform(.426,.51);gap=rng.uniform(.038,.084)
   axis=rotation+.55
   for sign in ((-1,1) if a.lod=='close' or giant else ()):
    patches=[
      (sign*gap,-.72,.90),(sign*.40,-.76,.94),(sign*.91,-.25,.97),
      (sign*.89,.37,.95),(sign*.48,.74,.92),(sign*gap,.68,.87)]
    rim=[]
    def valve(Y,Z,t):
     Y*=r*fr0; Z*=r*fr0
     pp=h*t
     return (centerX+pp,y+np.cos(axis)*Y-np.sin(axis)*Z+np.cos(angleL)*lean*t,
         z+np.sin(axis)*Y+np.cos(axis)*Z+np.sin(angleL)*lean*t)
    for j,(Y,Z,t) in enumerate(patches):
     m=(.52+.23*np.sin(j*1.4+rotation))
     rim.append(pt(valve(Y,Z,t),((.04+idx*.171+j*.114)%1.,.32+.056*j),light*m))
    top=pt(valve(sign*.39,.04,1.035),(.32,.71),light*(.81+.12*np.sin(rotation)))
    for j in range(6):
     i0,i1=rim[j],rim[(j+1)%6]
     tri(top,i0,i1) if sign>0 else tri(top,i1,i0)
 depths.append(float(h))
 names.append(dict(station=idx,pixel=[px,py],variant=mode,height=float(h),tris=len(F)-startF))

v=np.asarray(V,dtype='<f4');f=np.asarray(F)
N=np.zeros_like(v)
n0=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
for k in range(3):np.add.at(N,f[:,k],n0)
for i,j in seams:
 s=N[i]+N[j];N[i]=s;N[j]=s
N/=np.maximum(np.linalg.norm(N,axis=1),1.e-8)[:,None]
assert np.count_nonzero(np.linalg.norm(N,axis=1)<.98)==0
assert len(f)<=5000, len(f)
assert v.shape[0]<65535
# Check +X attachment footprint and a flat datum without rescaling the colony.
assert abs(v[:,0].min()-M[0])<.0001 and abs(v[:,0].max()-P[0])<.072
assert np.max(np.abs(v.min(axis=0)[1:]-M[1:]))<.061
assert np.max(np.abs(v.max(axis=0)[1:]-P[1:]))<.061

# Shared mineral atlas: sinusoidal, non-rectangular growth bands and
# radial ribs. All geometry/tints/seams are native and texture remains
# a multiplicative microtexture, not fake cavity/shell silhouette.
W=H=512 if a.lod=='close' else 256
Y,X=np.mgrid[0:H,0:W]
th=2*np.pi*X/W;t=Y/(H-1)
lam=2*np.pi*(13*t+.102*np.sin(7*th+t*7)+.048*np.cos(19*th-t*16))
wedge=.5+.5*np.sin(th*6+.47*np.sin(2*np.pi*t))
lowtex=.026*np.cos(3*th-.71*np.cos(t*13))+.018*np.sin(X*.132+Y*.071)
grain=.028*np.sin(th*96+2.2*np.sin(t*98+th*15))+.021*(rng.uniform(size=t.shape)-.5)
cut=np.exp(-((np.mod(lam/(2*np.pi),1)-.17)/.118)**2)
peel=np.maximum(0,np.sin(th*32+t*111)*np.sin(th*11-t*38)-.22)
wear=.071*np.sin(th*11.8+7*t+1.6*np.sin(3*th-t*17))*np.cos(5.7*th-t*31.)
salt=.087*np.maximum(0,np.sin(19*th-35*t)*np.cos(4*th+t*24)-.18)
value=np.clip(.863-.09*cut+.075*wedge+.065*peel+lowtex+grain+wear+salt,.60,.999)
rgb=np.stack((value*.995,value,value*.986),2)
hi=.0047*wedge-.0025*cut+.0011*peel+.00055*grain
dy,dx=np.gradient(hi)
n=np.stack((-dx*W*3.,dy*W*3.,np.ones_like(hi)),2)
n/=np.linalg.norm(n,axis=2)[:,:,None]

def image_data(array,mode):
 mem=io.BytesIO();im=Image.fromarray(np.rint(np.clip(array,0,1)*255).astype(np.uint8))
 opts=dict(quality=91,subsampling=0,optimize=True) if mode=='JPEG' else dict(optimize=True)
 im.save(mem,format=mode,**opts)
 return mem.getvalue()
j={'asset':{'version':'2.0','generator':'LonelySail barnacle tide-colony V2'},'scene':0,'scenes':[{'nodes':[0]}],
 'nodes':[{'name':'BarnacleCluster_PositiveX','mesh':0,'extras':{'mountAxis':'+X','mountPlaneX':float(M[0]),'colonyCount':len(STATIONS)}}],
 'meshes':[],'materials':[],'accessors':[],'bufferViews':[],'images':[],'textures':[],'samplers':[{'wrapS':10497,'wrapT':33071,'magFilter':9729,'minFilter':9987}]}
data=bytearray()
def view(payload,target=None,stride=None):
 data.extend(b'\0'*(-len(data)%4))
 e=dict(buffer=0,byteOffset=len(data),byteLength=len(payload))
 if target:e['target']=target
 if stride:e['byteStride']=stride
 j['bufferViews'].append(e);data.extend(payload);return len(j['bufferViews'])-1
def attr(ar,ty,n,mode,limits=False,normalized=False,stride=None):
 jv=dict(bufferView=view(ar.tobytes(),mode,stride),componentType=n,type=ty,count=len(ar))
 if limits:jv.update(min=ar.min(axis=0).tolist(),max=ar.max(axis=0).tolist())
 if normalized:jv['normalized']=True
 j['accessors'].append(jv);return len(j['accessors'])-1
col=np.column_stack((rgba(np.asarray(C)),np.full(len(C),255,dtype=np.uint8)))
j['meshes']=[{'name':'BarnacleColonyCalcite','primitives':[{'attributes':{
  'POSITION':attr(v,'VEC3',5126,34962,True),'NORMAL':attr(N.astype('<f4'),'VEC3',5126,34962),
  'TEXCOORD_0':attr(np.rint(np.asarray(U)*65535).astype('<u2'),'VEC2',5123,34962,normalized=True,stride=4),
  'COLOR_0':attr(col,'VEC4',5121,34962,normalized=True,stride=4)},
'indices':attr(f.reshape(-1).astype('<u2'),'SCALAR',5123,34963),'material':0}]}]
maps=[('Calcite growth bands',rgb,'JPEG','image/jpeg')]
if a.lod=='close':maps.append(('Plate ridges and weather pits',n*.5+.5,'PNG','image/png'))
for name,image,fmt,mime in maps:
 j['images'].append(dict(name=name,bufferView=view(image_data(image,fmt)),mimeType=mime))
 j['textures'].append(dict(source=len(j['images'])-1,sampler=0))
j['materials']=[{'name':'Chalky tide shells, dark occluded cavities and lichen','pbrMetallicRoughness':{
'baseColorTexture':{'index':0},'baseColorFactor':[1,1,1,1],'metallicFactor':0,'roughnessFactor':.85},
**({'normalTexture':{'index':1,'scale':.54}} if a.lod=='close' else {})}]
while len(data)%4:data.append(0)
j['buffers']=[dict(byteLength=len(data))]
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(data))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data
Path(a.out).write_bytes(out)
print(json.dumps(dict(source_sha256=SHA,output_sha256=hashlib.sha256(out).hexdigest(),sourceBytes=len(src),bytes=len(out),
sourceTriangles=989908,triangles=len(f),vertices=len(v),primitive=1,textureSize=W,lod=a.lod,sourceBounds=[M.tolist(),P.tolist()],
targetBounds=[v.min(axis=0).tolist(),v.max(axis=0).tolist()],stations=names),indent=2))
