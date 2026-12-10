"""Deterministic UV-baked basalt for the pinned Dagon source; no extra art input."""
import hashlib,json,struct,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
SOURCE='aaaf6758e31d012a67668a985177d915472708ed58d49fc288815186a3ab41e1'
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
 # The legacy source had visually detached paired droplets below the
 # open jaw. Remove only the mapped slender matched chip sites, not teeth.
 q=p[tri]
 jaw=(q[:,:,0]>.408)&(q[:,:,0]<.454)&(q[:,:,1]>.110)&(q[:,:,1]<.151)&(np.abs(q[:,:,2])>.014)&(np.abs(q[:,:,2])<.020)
 floating=np.all(jaw,axis=1)
 assert 0<floating.sum()<100
 sel=tri[ok&~floating]
 used, inverse = np.unique(sel,return_inverse=True)
 return p[used],n[used],u[used],inverse.reshape(-1,3),int((~ok).sum()),int(floating.sum())
def sm(a,b,x):
 y=np.clip((x-a)/(b-a),0.,1.);return y*y*(3.-2.*y)
def stone(p):
 x,y,z=np.moveaxis(p,-1,0)
 f=np.sin(13*x+4*z+2*y)+.58*np.sin(28*z+14*x)+.32*np.sin(41*y+16*z-13*x)
 wet=(1-sm(-.40,-.095,y+.036*f))*(.77+.19*np.sin(6*x-3*z)**2)
 algae=np.exp(-((y+.225+.032*f)/.071)**2)*sm(.31,1.18,f)
 seam=0*x;quartz=0*x
 for cy,gx,gz in [(.27,.18,-.12),(-.043,.26,.115),(-.269,.13,-.227)]:
  a=y-cy+gx*x+gz*z+.018*np.sin(24*x+17*z)+.009*np.sin(42*z-28*x)
  t=.21+.79*sm(-.9,1,np.sin(13*x-8*z+cy*17)+.30*np.sin(27*y+19*z))
  seam+=np.exp(-(a/.0044)**2)*t
  quartz+=np.exp(-((a-.0074)/.0079)**2)*t
 run=(.5+.5*np.sin(83*x+61*z+1.64*np.sin(7*y+16*z)))**12
 run*=np.sin(7*x+8*z)**2*sm(-.25,-.13,y)*(1-sm(.24,.48,y))
 cap=sm(.09,.34,y)*sm(-.62,.77,f)
 return f,wet,algae,np.minimum(seam,1),np.minimum(quartz,1),run,cap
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
def cheek_chisel(world):
 x,y,z=np.moveaxis(world,-1,0)
 z=np.abs(z)
 cheek=np.exp(-(((x-.457)/.051)**2+((y-.278)/.047)**2+((z-.081)/.036)**2))
 line=y-.268-.31*(x-.452)+.006*np.sin((x-.41)*94+z*21)+.0035*np.sin(z*147+x*231)
 torn=np.exp(-(line/.0048)**2)
 shelf=np.exp(-((line+.0049)/.007)**2)
 fork=y-.29+.28*(x-.47)-.004*np.sin(z*117+x*109)
 seam=torn+.46*np.exp(-(fork/.0035)**2)*sm(.423,.461,x)
 chatter=(.5+.5*np.sin(318*x+271*y-119*z+1.38*np.sin(139*y+47*z)))**6
 return cheek*np.clip(seam,0.,1.),cheek*shelf*(.42+.58*chatter),cheek
def maps(p,u,tri):
 world,covered,count=uv_space(p,u,tri)
 f,w,a,s,q,r,c=stone(world)
 split,faceShelf,face=cheek_chisel(world)
 scale=lambda f:Image.open(f).convert('RGB').resize((N,N),Image.Resampling.LANCZOS)
 raw=np.asarray(scale('source-base.jpg'),np.float32)@[.299,.587,.114]
 blur=np.asarray(Image.fromarray(raw.astype('u1')).filter(ImageFilter.GaussianBlur(8)),np.float32)
 rng=np.random.default_rng(66513)
 grit=np.asarray(Image.fromarray(rng.integers(0,255,(350,350),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 pit=sm(.968,.998,rng.random((N,N),dtype=np.float32))*np.sign(rng.random((N,N),dtype=np.float32)-.74)
 l=204+20*np.tanh((raw-57)*.028)+22*np.tanh((raw-blur)*.055)+15*grit+22*pit
 rgb=l[...,None]*np.array([.966,.988,1.]);rgb+=np.where(covered,-48*s+28*q-9*r+15*c+4*f-10*w,0)[...,None]
 rgb+=np.where(covered[...,None],a[...,None]*[12,16,0]+c[...,None]*[7,3,-1]+faceShelf[...,None]*[22,19,14],0)
 rgb+=np.where(covered,-38*split+7*face*grit,0)[...,None]
 base=Image.fromarray(np.clip(rgb,117,237).astype('u1'))
 n=np.asarray(scale('source-normal.jpg'),np.float32)/127.5-1
 dy,dx=np.gradient(.012*grit+.016*pit+(.036*s-.011*q+.025*split-.014*faceShelf)*covered)
 n=np.stack([n[...,0]*.63-dx*8,n[...,1]*.63+dy*8,np.maximum(n[...,2],.55)],axis=-1)
 n/=np.linalg.norm(n,axis=-1,keepdims=True)
 return base,Image.fromarray(np.round(np.clip(n*.5+.5,0,1)*255).astype('u1')),count
raw_d,raw_b=read('source-geometry.glb');raw=arr(raw_d,raw_b,0)
# One stable exact source position, not two independent LOD minima.
seat=raw[np.argmin(raw[:,1])].tolist()
def encode(file,geom,base,normal):
 p,n,u,t,degenerate,floating=geom
 f,w,a,s,q,r,c=stone(p)
 value=.222+.022*f+.023*c-.088*w-.016*r-.019*s
 v=np.round(np.c_[value*.865+a*.023,value*.988+a*.034,value*1.037+a*.009,np.ones(len(p))]*255).clip(0,255).astype('u1')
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
 doc={'asset':{'version':'2.0','generator':'LonelySail / Blender + Tideworn basalt atlas'},'scene':0,'scenes':[{'nodes':[0,1]}],
 'nodes':[{'name':'DagonStoneVisual','mesh':0},{'name':'DagonSeat','translation':seat,'extras':{'role':'rock-seat','up':'+Y','static':True}}],
 'meshes':[{'name':'Dagon Stone','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Cold basalt | salt scour, split veins, algae','pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.89,'baseColorFactor':[1,1,1,1],'baseColorTexture':{'index':0}}}],
 'accessors':access,'bufferViews':view,'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]}
 if normal:doc['materials'][0]['normalTexture']={'index':1,'scale':.71}
 for img,nm,quality in ((base,'Weathered Basalt',90),(normal,'Chisel and Pores Normal',89)):
  if img is None:continue
  f=io.BytesIO();img.save(f,format='JPEG',quality=quality,subsampling=0,optimize=True)
  i=len(doc['images']);doc['images'].append({'name':nm,'mimeType':'image/jpeg','bufferView':put(f.getvalue())})
  doc['textures'].append({'sampler':0,'source':i})
 blob.extend(bytes(-len(blob)%4));doc['buffers']=[{'byteLength':len(blob)}]
 js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 packed=struct.pack('<4sII',b'glTF',2,28+len(js)+len(blob))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(blob),b'BIN\0')+blob
 Path(file).write_bytes(packed)
 return {'triangles':len(t),'vertices':len(p),'bytes':len(packed),'sha256':hashlib.sha256(packed).hexdigest(),'bounds':[lo,hi],'seat':seat,'primitives':1,'removedZeroArea':degenerate,'legacyDetachedMouthFragmentsRemoved':floating,'extensionsRequired':[],'maps':[base.size]+([normal.size] if normal else [])}
near,far=mesh('detail'),mesh('distance')
texture,normal,count=maps(near[0],near[2],near[3])
out={'sourceSHA':SOURCE,'uvCoveragePixelsBeforeGutter':count,'detail':encode('model.glb',near,texture,normal),'distance':encode('model-lod.glb',far,texture.resize((512,512),Image.Resampling.LANCZOS),None)}
Path('build-proof.json').write_text(json.dumps(out,indent=2)+'\n')

