"""Deterministic UV-baked basalt for the pinned stone monolith source; no extra art input."""
import hashlib,json,struct,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
SOURCE='c8e8602933a90d50252ed13c3d6f0b9d063cea9c41eca7996adc72193c78ee69'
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
 beds=np.sin(11*x+8*z-5*y)+.58*np.sin(21*z+16*x+3*y)+.31*np.sin(42*y+14*z-17*x)
 # High-water splash is dark but dries broken; the upper face never gains a uniform moss tint.
 water_break=-.294+.036*np.sin(11*x+16*z)+.019*np.sin(25*x-25*z+1.7)
 wet=(1-sm(water_break-.052,water_break+.10,y))*(.71+.28*np.sin(6*x+11*z)**2)
 algae=np.exp(-((y-water_break+.029)/.071)**2)*sm(.23,1.19,beds)
 # Thin splitting of the volcanic beds, shoulder/planes continue between disparate UV islands.
 split=0*x;edge=0*x;layers=0*x
 for cy, tilt, r in [(-.420,.093,.051),(-.373,-.078,.083),(-.327,.112,-.049),(-.213,-.034,.095),(.168,.14,-.048)]:
  dy=y-cy+tilt*x+r*z+.009*np.sin(31*x+26*z)+.004*np.sin(73*x-43*z)
  f=.44+.56*sm(-.68,.89,np.sin(13*x+8*z+cy*17)+.39*np.sin(24*x+17*z))
  split+=np.exp(-(dy/.0034)**2)*f
  edge+=np.exp(-((dy-.0044)/.0067)**2)*f
  layers+=np.exp(-((dy-.017)/.018)**2)*f*(.2+.8*(cy<-.25))
 # Salt is exposed on windward scarp, not broad outline paint. Rain runs down discontinuously.
 bank=(.5+.5*np.sin(x*69-z*62+1.2*np.sin(y*11+z*8)))**8
 flake=(.5+.5*np.sin(x*85+z*82+1.4*np.sin(y*46+x*27)))**6
 runoff=bank*sm(-.25,.02,y)*(1-sm(.27,.48,y))*sm(-.6,.81,beds)
 crown=sm(.22,.46,y)*(.28+.72*sm(-.45,1.02,beds))*(.44+.56*flake)
 salt=np.clip(.61*crown+.59*np.exp(-((y-water_break-.05)/.086)**2)*sm(-.4,.96,beds)*(.1+.9*flake)+.41*runoff,0,1)
 return beds,wet,algae,np.minimum(split,1),np.minimum(edge,1),layers,runoff,salt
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
 world,covered,count=uv_space(p,u,tri)
 drift,wet,algae,fissure,edge,layers,runoff,salt=stone(world)
 scale=lambda f:Image.open(f).convert('RGB').resize((N,N),Image.Resampling.LANCZOS)
 ims=np.asarray(scale('source-base.jpg'),np.float32)
 raw=ims@[.305,.59,.105]
 blur=np.asarray(Image.fromarray(raw.astype('u1')).filter(ImageFilter.GaussianBlur(9)),np.float32)
 rng=np.random.default_rng(914715)
 grit=np.asarray(Image.fromarray(rng.integers(0,255,(380,380),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 chip=sm(.946,.999,rng.random((N,N),dtype=np.float32))*np.sign(rng.random((N,N),dtype=np.float32)-.79)
 l=198+25*np.tanh((raw-119)*.041)+25*np.tanh((raw-blur)*.086)+12*grit+25*chip
 rgb=l[...,None]*[.982,.989,1.]
 rgb+=np.where(covered,-46*fissure+31*edge+10*layers-6*runoff+4*drift-12*wet,0)[...,None]
 rgb+=np.where(covered[...,None],algae[...,None]*[13,21,-9]+salt[...,None]*[30,26,17],0)
 base=Image.fromarray(np.clip(rgb,90,245).astype('u1'))
 nn=np.asarray(scale('source-normal.jpg'),np.float32)/127.5-1
 dy,dx=np.gradient(.014*grit+.014*chip+(.054*fissure-.022*edge-.011*salt)*covered)
 n=np.stack([nn[...,0]*.99-dx*7,nn[...,1]*.99+dy*7,np.maximum(nn[...,2],.55)],axis=-1)
 n/=np.linalg.norm(n,axis=-1,keepdims=True)
 rough=np.where(covered,np.clip(.955-.29*wet+.02*algae+.025*salt,.57,.965),.91)
 orm=Image.fromarray(np.round(np.stack([np.ones((N,N)),rough,np.zeros((N,N))],-1)*255).astype('u1')).resize((512,512),Image.Resampling.LANCZOS)
 return base,Image.fromarray(np.round(np.clip(n*.5+.5,0,1)*255).astype('u1')),orm,count
raw_d,raw_b=read('source-geometry.glb');raw=arr(raw_d,raw_b,0)
# One stable exact source position, not two independent LOD minima.
seat=[0.0,float(raw[:,1].min()),0.0]
def encode(file,geom,base,normal,orm):
 p,n,u,t,degenerate=geom
 f,w,a,s,q,h,r,c=stone(p)
 edge_exposure=sm(.22,.83,np.abs(n[:,1]))*sm(-.30,-.19,p[:,1])*(1-sm(.26,.44,p[:,1]))
 value=.233+.016*f+.050*c-.103*w-.019*r-.025*s+.018*h+.037*edge_exposure
 v=np.round(np.c_[value*.933+a*.032,value*.996+a*.045,value*1.034+a*.009,np.ones(len(p))]*255).clip(0,255).astype('u1')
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
 doc={'asset':{'version':'2.0','generator':'LonelySail / Eroded navigation marker'},'scene':0,'scenes':[{'nodes':[0,1]}],
 'nodes':[{'name':'MonolithVisual','mesh':0},{'name':'MonolithSeat','translation':seat,'extras':{'role':'rock-seat','up':'+Y','static':True}}],
 'meshes':[{'name':'Stone Route Marker','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Weathered basalt | salt, chert, damp seams','pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.89,'baseColorFactor':[1,1,1,1],'baseColorTexture':{'index':0}}}],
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

