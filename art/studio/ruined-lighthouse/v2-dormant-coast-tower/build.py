"""Rebuild the dark coastal material and native near/distance lighthouse GLBs."""
import json,io,math,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
SHA='dce822fec7892e698560493cbc06cea7edc7e0829491984db72117546d5e0dd6'
assert hashlib.sha256(Path('original.glb').read_bytes()).hexdigest()==SHA
N=1024
def open_glb(path):
 b=Path(path).read_bytes();l=struct.unpack_from('<I',b,12)[0]
 return json.loads(b[20:20+l]),b[28+l:]
def load(a,i,b,n):
 o=a['accessors'][i];v=a['bufferViews'][o['bufferView']];d=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[o['componentType']])
 return np.ndarray((o['count'],n),dtype=d,buffer=b,offset=v.get('byteOffset',0)+o.get('byteOffset',0),strides=(v.get('byteStride',n*d.itemsize),d.itemsize)).copy()
def geom(which):
 doc,blob=open_glb(which+'-geometry.glb');p=doc['meshes'][0]['primitives'][0];at=p['attributes']
 xyz,normal,uv=tuple(load(doc,at[k],blob,n)for k,n in [('POSITION',3),('NORMAL',3),('TEXCOORD_0',2)])
 assert all(np.isfinite(v).all()for v in [xyz,normal,uv]);t=load(doc,p['indices'],blob,1).reshape(-1,3)
 area=np.linalg.norm(np.cross(xyz[t[:,1]]-xyz[t[:,0]],xyz[t[:,2]]-xyz[t[:,0]]),axis=1)
 good=area>1e-11
 assert int((~good).sum())<130
 return xyz,normal,uv,t[good],int((~good).sum())
def smooth(a,b,x):
 q=np.clip((x-a)/(b-a),0.,1.);return q*q*(3-2*q)
def palette(p):
 x,y,z=np.moveaxis(p,-1,0)
 radius=np.hypot(x,z);az=np.arctan2(z,x)
 wave=np.sin(18*x+23*z)+.37*np.sin(41*x-33*z+12*y)
 wet=(1-smooth(-.475,-.225,y+.035*wave))*(.66+.34*smooth(-.6,.8,wave))
 wr=(.5+.5*np.sin(19*az+1.05*np.sin(14*y+4*az)))**9
 run=wr*smooth(-.34,-.19,y)*(1-smooth(.09,.245,y))*(.53+.47*np.cos(29*y+4*az)**2)
 salt=np.exp(-((y+.276+.029*wave)/.108)**2)*smooth(.17,1.24,wave)
 cap=smooth(.317,.334,y)*(1-smooth(.402,.435,y))*smooth(.065,.105,radius)
 drift=(np.sin(20*x-23*z+6*y)+.47*np.sin(51*y-11*x+12*z))
 return wet,run,salt,cap,drift
def project(p,u,t):
 w=np.zeros((N,N,3),np.float32);mask=np.zeros((N,N),bool)
 q=np.clip(u,0,1)*N-.5
 for i,j,k in t:
  a,b,c=q[[i,j,k]]
  x0,y0=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
  x1,y1=np.minimum(N-1,np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
  if x0>x1 or y0>y1:continue
  ab,ac=b-a,c-a;D=ab[0]*ac[1]-ab[1]*ac[0]
  if abs(D)<1e-7:continue
  y,x=np.ogrid[y0:y1+1,x0:x1+1]
  v=((x-a[0])*ac[1]-(y-a[1])*ac[0])/D;f=((y-a[1])*ab[0]-(x-a[0])*ab[1])/D
  use=(v>=-1e-5)&(f>=-1e-5)&(v+f<=1.00001)
  w[y0:y1+1,x0:x1+1][use]=p[i]+v[use,None]*(p[j]-p[i])+f[use,None]*(p[k]-p[i])
  mask[y0:y1+1,x0:x1+1]|=use
 population=int(mask.sum())
 for _ in range(8):
  old=mask.copy()
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   q=np.roll(old,(dx,dy),(0,1))&~mask
   if dx:q[0 if dx>0 else -1]=False
   if dy:q[:,0 if dy>0 else -1]=False
   w[q]=np.roll(w,(dx,dy),(0,1))[q];mask|=q
 return w,mask,population
def textures(p,uv,tri):
 w,mask,count=project(p,uv,tri);wet,run,salt,cap,drift=palette(w)
 old=np.asarray(Image.open('source-base.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),np.float32)
 Y=old@[.299,.587,.114];R,G,B=np.moveaxis(old,-1,0)
 muted=old*.69+Y[...,None]*.31
 rust=smooth(12,41,R-B)*smooth(6,16,R-G)
 foliage=smooth(2,16,G-R)*smooth(4,32,G-B)
 chalk=smooth(79,162,Y)*(1-rust)*(1-foliage)
 dirt=np.asarray(Image.fromarray(Y.astype('u1')).filter(ImageFilter.GaussianBlur(4)),np.float32)
 rng=np.random.default_rng(377401)
 micropores=smooth(.968,.999,rng.random((N,N),dtype=np.float32))*np.sign(rng.random((N,N),dtype=np.float32)-.73)
 grain=np.asarray(Image.fromarray(rng.integers(0,255,(382,382),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 mod=4*drift+10*salt-17*wet-11*run+11*grain+19*micropores
 muted+=np.where(mask,mod,0)[...,None];muted+=chalk[...,None]*[-3,1,3]
 muted+=rust[...,None]*[-6,-3,1];muted+=foliage[...,None]*[-6,1,-3]
 # Salt-grimed unlit panels, never an emissive substitute. Keep iron mullions
 # and red rust visually independent via the source pigment masks.
 cold=cap*(1-rust)*smooth(58,112,Y)*.30*mask
 coolgray=(Y*.78+13)[...,None]*np.array([.88,.98,1.07])
 color=muted*(1-cold[...,None])+coolgray*cold[...,None]
 base=Image.fromarray(np.clip(color,13,242).astype('u1'))
 h=.023*np.tanh((Y-dirt)*.059)+.013*grain+.017*micropores+.004*run*mask
 dy,dx=np.gradient(h);d=np.stack([-dx*7,dy*7,np.ones((N,N))],axis=-1);d/=np.linalg.norm(d,axis=-1,keepdims=True)
 ns=Image.fromarray(np.round((d*.5+.5)*255).clip(0,255).astype('u1'))
 rough=np.where(mask,np.clip(.89+.042*salt+.045*rust-.19*wet-.09*cap,.58,.97),.88)
 orm=Image.fromarray(np.uint8(np.clip(np.stack([np.ones_like(rough),rough,np.zeros_like(rough)],-1)*255,0,255))).resize((512,512),Image.Resampling.LANCZOS)
 return base,ns,orm,count
rawD,rawB=open_glb('source-geometry.glb');A=load(rawD,0,rawB,3);SEAT=[0.,float(A[:,1].min()),0.]
def pack(name,g,base,normal,orm):
 p,n,uv,t,reject=g;wet,run,salt,cap,drift=palette(p)
 shade=.92-.23*wet-.05*run+.021*salt+.029*drift
 color=np.uint8(np.round(np.clip(np.c_[shade*.965,shade*.993,shade*1.018,np.ones(len(p))],0,1)*255))
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 lo,hi=p.min(0).tolist(),p.max(0).tolist()
 pos=[]
 D={'asset':{'version':'2.0','generator':'LonelySail / lee shore derelict lighthouse'},'scene':0,
 'scenes':[{'nodes':[0,1]}],'nodes':[{'name':'RuinedLighthouseVisual','mesh':0},{'name':'RuinedLighthouseSeat','translation':SEAT,'extras':{'anchor':'floor plane','unlit':True}}],
 'meshes':[{'name':'Capped watch post','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Weathered coastal brick | dormant opaque housing','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.92}}],
 'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':[],
 'samplers':[{'minFilter':9987,'magFilter':9729,'wrapS':33071,'wrapT':33071}]}
 bin=bytearray()
 def put(v,target=None):
  bin.extend(bytes(-len(bin)%4));i=len(D['bufferViews']);r=dict(buffer=0,byteOffset=len(bin),byteLength=len(v))
  if target:r['target']=target
  D['bufferViews'].append(r);bin.extend(v);return i
 def attr(a,typ,k,target,**extra):
  D['accessors'].append(dict(bufferView=put(a.tobytes(),target),type=typ,componentType=k,count=len(a),**extra))
 attr(p.astype('<f4'),'VEC3',5126,34962,min=lo,max=hi);attr(n.astype('<f4'),'VEC3',5126,34962)
 attr(uv.astype('<f4'),'VEC2',5126,34962);attr(color,'VEC4',5121,34962,normalized=True)
 attr(t.ravel().astype('<u2'if len(p)<=65535 else '<u4'),'SCALAR',5123 if len(p)<=65535 else 5125,34963)
 if normal:D['materials'][0]['normalTexture']={'index':1,'scale':.62}
 if orm:D['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':2}
 for im,tag,q in [(base,'Salt washed brick and opaque lantern glazing',91),(normal,'Chalk pores normal',88),(orm,'Wet rubble roughness',85)]:
  if not im:continue
  w=io.BytesIO();im.save(w,format='JPEG',quality=q,subsampling=0,optimize=True);i=len(D['images'])
  D['images'].append(dict(name=tag,mimeType='image/jpeg',bufferView=put(w.getvalue())))
  D['textures'].append(dict(source=i,sampler=0))
 bin.extend(bytes(-len(bin)%4));D['buffers']=[{'byteLength':len(bin)}]
 j=json.dumps(D,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin
 Path(name).write_bytes(out);return dict(triangles=len(t),vertices=len(p),bytes=len(out),bounds=[lo,hi],sha256=hashlib.sha256(out).hexdigest(),seat=SEAT,primitives=1,removedZeroArea=reject,opaque=True,lights=0)
a,b=geom('detail'),geom('distance');tex,norm,orm,count=textures(a[0],a[2],a[3])
s=dict(sourceSHA=SHA,uvTexelsBeforeGutter=count,detail=pack('model.glb',a,tex,norm,orm),distance=pack('model-lod.glb',b,tex.resize((512,512),Image.Resampling.LANCZOS),None,None))
Path('build-proof.json').write_text(json.dumps(s,indent=2)+'\n')
