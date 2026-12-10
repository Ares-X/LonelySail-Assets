"""Deterministic UV-baked basalt for the pinned stone monolith source; no extra art input."""
import hashlib,json,struct,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
SOURCE='0e48ba9b457198f3143dda0c3876538f1a079b34a5a384a02523fec270fdeee5'
assert hashlib.sha256(Path('original.glb').read_bytes()).hexdigest()==SOURCE
N=1024
def read(path):
 b=Path(path).read_bytes();l=struct.unpack_from('<I',b,12)[0]
 return json.loads(b[20:20+l]),b[28+l:]
def arr(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
 ty=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]);nc={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
 return np.ndarray((a['count'],nc),ty,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',nc*ty.itemsize),ty.itemsize)).copy()
def mesh(name):
 d,b=read(name+'-geometry.glb')
 m=d['meshes'][0]['primitives'][0];p,n,u=(arr(d,b,m['attributes'][k]) for k in ('POSITION','NORMAL','TEXCOORD_0'))
 tri=arr(d,b,m['indices']).reshape((-1,3))
 assert np.isfinite(p).all() and np.isfinite(n).all() and np.isfinite(u).all()
 ok=np.linalg.norm(np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]),axis=1)>1e-11
 assert (~ok).sum()<150
 return p,n,u,tri[ok],int((~ok).sum())
def sm(a,b,x):
 y=np.clip((x-a)/(b-a),0.,1.);return y*y*(3.-2.*y)
def stone(p):
 x,y,z=np.moveaxis(p,-1,0)
 exterior=np.maximum.reduce([-x-.4768,-z-.4555,z-.4564,-.6779*x-.7352*z-.4565])
 side=sm(-.023,.017,exterior)*(1-sm(.30,.51,x))
 flex=np.sin(11*x+8*z-5*y)+.58*np.sin(21*z+16*x+3*y)+.31*np.sin(42*y+14*z-17*x)
 surf=-.228+.035*np.sin(12*x+14*z)+.013*np.sin(34*x-26*z)
 cold=(1-sm(surf-.058,surf+.069,y))*(.79+.21*np.sin(7*x+12*z)**2)
 beds=y+.068*x-.047*z+.007*np.sin(27*x+17*z)
 u=beds*9.7-np.floor(beds*9.7)
 basalt_s=sm(.065,.24,u)*(1-sm(.73,.985,u))
 fringe=np.exp(-((y-surf-.027)/.066)**2)*sm(.23,1.19,flex)
 salt=sm(.12,.32,y)*sm(-.30,.83,flex)+.50*np.exp(-((y-surf-.068)/.046)**2)*sm(-.31,.7,flex)
 return side,flex,cold,basalt_s,fringe,salt
def uv_space(pos,uv,tri):
 out=np.zeros((N,N,3),np.float32);mask=np.zeros((N,N),bool)
 pm=np.clip(uv,0.,1.)*N-.5
 for aa,bb,cc in tri:
  a,b,c=pm[[aa,bb,cc]]
  xa,ya=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
  xb,yb=np.minimum(N-1,np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
  if xa>xb or ya>yb:continue
  ab=b-a;ac=c-a;det=ab[0]*ac[1]-ab[1]*ac[0]
  if abs(det)<1e-6:continue
  y,x=np.ogrid[ya:yb+1,xa:xb+1]
  s=((x-a[0])*ac[1]-(y-a[1])*ac[0])/det
  t=((y-a[1])*ab[0]-(x-a[0])*ab[1])/det
  ok=(s>=-1e-5)&(t>=-1e-5)&(s+t<=1.00001)
  out[ya:yb+1,xa:xb+1][ok]=pos[aa]+s[ok,None]*(pos[bb]-pos[aa])+t[ok,None]*(pos[cc]-pos[aa])
  mask[ya:yb+1,xa:xb+1]|=ok
 occupied=int(mask.sum())
 for _ in range(8):
  prior=mask.copy()
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   ok=np.roll(prior,(dx,dy),(0,1))&~mask
   if dx:ok[0 if dx==1 else -1]=False
   if dy:ok[:,0 if dy==1 else -1]=False
   out[ok]=np.roll(out,(dx,dy),(0,1))[ok];mask|=ok
 return out,mask,occupied
def maps(p,u,tri):
 world,gutter,count=uv_space(p,u,tri)
 side,flex,cold,bands,algae,salt=stone(world)
 src=Image.open('source-base.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS)
 q=np.asarray(src,np.float32);R,G,B=np.moveaxis(q,-1,0)
 l=q@[.298,.588,.114]
 l2=np.asarray(Image.fromarray(l.astype('u1')).filter(ImageFilter.GaussianBlur(5)),np.float32)
 g=sm(3.,16.,G-R)*sm(5.,18.,G-B)
 chert=sm(1.,18.,R-B)*sm(-2.,10.,R-G)*(1.-g)
 r=np.random.default_rng(5693381)
 fine=np.asarray(Image.fromarray(r.integers(0,255,(430,430),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 pit=sm(.956,.999,r.random((N,N),dtype=np.float32))*np.sign(r.random((N,N),dtype=np.float32)-.70)
 # Preserve the artwork's darkest vault shadows, moss and dressed-portal warmth.
 construction=159+57*np.tanh((l-33)*.036)+19*np.tanh((l-l2)*.087)+10*fine+17*pit
 color=construction[...,None]*[1.015,1.005,.971]
 color+=chert[...,None]*[9,3,-6]
 color=color*(1.-g[...,None]*.59)+g[...,None]*[29,59,35]
 # Continuous cooled slate across all newly exposed artificial cut sides.
 x,y,z=np.moveaxis(world,-1,0)
 gran=(np.sin(342*x+269*y-137*z)+.55*np.sin(511*x-719*y+341*z)+.42*np.sin(939*x+299*y+346*z))
 split=np.sin(126*x+73*z+.9*np.sin(59*y+26*z)+.44*np.sin(86*y-159*z))
 sharp=sm(.90,.995,split)*sm(-.33,.89,np.sin(19*y+17*x-21*z))
 slate=(173+23*bands+10*flex+19*fine+22*pit+7*gran-24*sharp)[...,None]*[1.007,.991,.965]
 k=np.where(gutter,side*.93,0)
 color=color*(1-k[...,None])+slate*k[...,None]
 color+=np.where(gutter,-14*cold+17*salt,0)[...,None]
 color+=np.where(gutter[...,None],algae[...,None]*[6,14,-9],0)
 base=Image.fromarray(np.clip(color,52,239).astype('u1'))
 dy,dx=np.gradient((.034*np.tanh((l-l2)*.033)*(1.-k)+.017*fine+.030*pit-.023*k*bands+.009*k*gran+.018*k*sharp))
 n=np.stack([-dx*8,dy*8,np.ones((N,N))],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
 rough=np.where(gutter,np.clip(.93-.28*cold+.04*salt+.04*g,.54,1),.9)
 orm=Image.fromarray(np.round(np.stack([np.ones((N,N)),rough,np.zeros((N,N))],-1)*255).astype('u1')).resize((512,512),Image.Resampling.LANCZOS)
 return base,Image.fromarray(np.round(np.clip(n*.5+.5,0.,1.)*255).astype('u1')),orm,count
raw_d,raw_b=read('source-geometry.glb');raw=arr(raw_d,raw_b,0)
# One stable exact source position, not two independent LOD minima.
seat=[0.0,float(raw[:,1].min()),0.0]
def encode(file,geom,base,normal,orm):
 p,n,u,t,degenerate=geom
 side,flex,cold,bands,algae,salt=stone(p)
 diffuse=.314+.033*flex-.113*cold+.039*salt+.012*bands
 pigment=np.asarray(Image.open('source-base.jpg').convert('RGB'))
 S=pigment.shape[0]
 pv=pigment[np.clip(np.floor(u[:,1]*S).astype(int),0,S-1),np.clip(np.floor(u[:,0]*S).astype(int),0,S-1)].astype(float)
 plant=sm(8.,24.,pv[:,1]-pv[:,0])*sm(10.,26.,pv[:,1]-pv[:,2])*(1.-side)
 warm=sm(5.,26.,pv[:,0]-pv[:,2])*(1.-plant)*(1.-side)
 v=np.round(np.c_[diffuse*.957+warm*.038-plant*.064,diffuse*.993+algae*.035,diffuse*1.024-warm*.038-plant*.061,np.ones(len(p))]*255).clip(0,255).astype('u1')
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 view=[];access=[];blob=bytearray()
 lo=p.min(0).tolist();hi=p.max(0).tolist()
 def put(data,target=None):
  blob.extend(bytes(-len(blob)%4));i=len(view);v={'buffer':0,'byteOffset':len(blob),'byteLength':len(data)}
  if target:v['target']=target
  view.append(v);blob.extend(data);return i
 def attr(a,x,ty,target,**extra):
  i=put(a.tobytes(),target);access.append(dict(bufferView=i,componentType=x,count=len(a),type=ty,**extra))
 attr(p.astype('<f4'),5126,'VEC3',34962,min=lo,max=hi)
 attr(n.astype('<f4'),5126,'VEC3',34962)
 attr(u.astype('<f4'),5126,'VEC2',34962)
 attr(v,5121,'VEC4',34962,normalized=True)
 attr(t.reshape(-1).astype('<u2' if len(p)<=65535 else '<u4'),5123 if len(p)<=65535 else 5125,'SCALAR',34963)
 doc={'asset':{'version':'2.0','generator':'LonelySail / Tidal Rill Shrine'},'scene':0,'scenes':[{'nodes':[0,1]}],
 'nodes':[{'name':'ShrineVisual','mesh':0},{'name':'ShrineSeat','translation':seat,'extras':{'role':'rock-seat','up':'+Y','static':True}}],
 'meshes':[{'name':'Rill Shrine','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Tidal cliff | wet slate, dressed stone, dark rooted foliage','pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.89,'baseColorFactor':[1,1,1,1],'baseColorTexture':{'index':0}}}],
 'accessors':access,'bufferViews':view,'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]}
 if normal:doc['materials'][0]['normalTexture']={'index':1,'scale':.93}
 if orm:doc['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':2}
 for img,nm,quality in ((base,'Weathered Basalt',91),(normal,'Chisel and Pores Normal',88),(orm,'Wet weather roughness',84)):
  if img is None:continue
  f=io.BytesIO();img.save(f,format='JPEG',quality=quality,subsampling=0,optimize=True)
  i=len(doc['images']);doc['images'].append({'name':nm,'mimeType':'image/jpeg','bufferView':put(f.getvalue())})
  doc['textures'].append({'sampler':0,'source':i})
 blob.extend(bytes(-len(blob)%4));doc['buffers']=[{'byteLength':len(blob)}]
 js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 packed=struct.pack('<4sII',b'glTF',2,28+len(js)+len(blob))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(blob),b'BIN\0')+blob
 Path(file).write_bytes(packed)
 return {'triangles':len(t),'vertices':len(p),'bytes':len(packed),'sha256':hashlib.sha256(packed).hexdigest(),'bounds':[lo,hi],'seat':seat,'primitives':1,'removedZeroArea':degenerate,'extensionsRequired':[],'maps':[base.size]+([normal.size] if normal else [])+([orm.size] if orm else [])}
near,far=mesh('detail'),mesh('distance')
texture,normal,orm,count=maps(near[0],near[2],near[3])
out={'sourceSHA':SOURCE,'uvCoveragePixelsBeforeGutter':count,'detail':encode('model.glb',near,texture,normal,orm),'distance':encode('model-lod.glb',far,texture.resize((512,512),Image.Resampling.LANCZOS),None,None)}
Path('build-proof.json').write_text(json.dumps(out,indent=2)+'\n')

