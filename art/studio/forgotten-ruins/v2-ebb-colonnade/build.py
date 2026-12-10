"""Rebuild the dark coastal material and native near/distance ruins GLBs."""
import json,io,math,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
SHA='073c8e7ddb820ad725e17ff75806b3444ce971926cfd2112962eb0fbad458117'
assert hashlib.sha256(Path('original.glb').read_bytes()).hexdigest()==SHA
N=1536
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
def palette(p,n):
 x,y,z=np.moveaxis(p,-1,0)
 v=smooth(.29,.82,1-abs(n[...,1]))
 tide=.024*np.sin(13*x+6*z)+.015*np.sin(26*z-7*x)+.007*np.cos(56*x+14*z)
 wet=(1-smooth(-.223,-.105,y+tide))*(.81+.19*smooth(-.5,1,np.sin(19*x-26*z)))
 drips=(.54+.46*np.sin(39*x+53*z+.39*np.sin(80*x+33*z)))**11
 run=v*drips*smooth(-.155,-.115,y)*(1-smooth(.075,.204,y))
 crust=(.5+.5*np.sin(19*x-37*z+5*np.sin(14*x+2*z)))**3
 salt=smooth(-.148,-.091,y+tide)*(1-smooth(-.02,.146,y))*crust
 strata=np.sin(58*y+4*x+2.8*np.sin(7*x-4*z))+.54*np.sin(117*y-18*z+.4*np.sin(11*x+12*z))
 return wet,run,salt,v,strata
def relief(p,n,t):
 # Native planar cuts only; move all corners at the same XYZ together to
 # preserve existing UV seams. No synthetic footing or stair geometry.
 before=p.copy(); normalBefore=n.copy();q=p[t];a=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);original=a.copy()
 a/=np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
 records=[]
 for axis,plane,sign in [(0,-.4899292,-1),(2,-.39489746,-1),(2,.39477539,1)]:
  key=2 if axis==0 else 0
  face=((abs(q[:,:,axis]-plane)<.00165).all(axis=1)&(a[:,axis]*sign>.94))
  ids={tuple(np.round(before[j,:],6))for j in np.unique(t[face])}
  indices=np.array([j for j in np.flatnonzero(abs(before[:,axis]-plane)<.00165) if tuple(np.round(before[j,:],6))in ids],dtype='i4')
  u,h=before[indices,key],before[indices,1]
  def depth(u,h):
   y=h+.016*np.sin(21*u)+.005*np.cos(49*u)
   layers=.5+.5*np.sin(58*y+.32*np.sin(14*u+2*h))
   fractured=.54+.28*np.cos(23*u+8*h)+.15*np.sin(41*u-9*h)
   uncut=smooth(-.205,-.170,h)*(1-smooth(.166,.235,h))
   return (.001+.018*(.24+.76*layers)*fractured)*uncut
  d=depth(u,h);p[indices,axis]-=sign*d
  wh=np.where(n[indices,axis]*sign>.87)[0];j=indices[wh];eps=.0004
  dh=(depth(u[wh],h[wh]+eps)-depth(u[wh],h[wh]-eps))/(2*eps)
  du=(depth(u[wh]+eps,h[wh])-depth(u[wh]-eps,h[wh]))/(2*eps)
  n[j,1]+=.60*dh;n[j,key]+=.60*du
  records.append(dict(axis=axis,plane=plane,selectedNativePlaneFaces=int(face.sum()),movedPositions=int((d>.00001).sum()),maxInset=float(d.max()),usedFaceNormal=True))
 veto=0
 for _ in range(14):
  xyz=p[t];w=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
  invalid=(np.sum(w*original,axis=1)<-1e-19)|(np.linalg.norm(w,axis=1)<1e-11)
  if not np.any(invalid):break
  bad={tuple(np.round(before[j],6))for j in np.unique(t[invalid])}
  ids=[j for j in np.flatnonzero(np.any(p!=before,axis=1)) if tuple(np.round(before[j],6))in bad]
  assert len(ids)>0,"source-invalid face or masking issue"
  veto+=len(ids);p[ids]=before[ids];n[ids]=normalBefore[ids]
 else:raise ValueError("stroke on crop plane could not preserve original face winding")
 return {'requestedPlanes':records,'protectedWindingVetoes':veto,
   'actuallyDisplaced':int(np.any(p!=before,axis=1).sum())}
def project(p,n,u,t):
 w=np.zeros((N,N,6),np.float32);mask=np.zeros((N,N),bool)
 p=np.c_[p,n];q=np.clip(u,0,1)*N-.5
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
def textures(p,n,uv,tri):
 w,mask,count=project(p,n,uv,tri);wet,run,salt,v,strata=palette(w[...,:3],w[...,3:])
 old=np.asarray(Image.open('source-base.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),np.float32)
 oldN=np.asarray(Image.open('source-normal.png').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),np.float32)/127.5-1
 raworm=np.asarray(Image.open('source-orm.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),np.float32)/255.
 # Preserve carved joints and physically directional wear, not broad painted bands.
 Y=old@[.232,.688,.080];R,G,B=np.moveaxis(old,-1,0)
 stone=old*.72+Y[...,None]*.28
 cold=old*.34+Y[...,None]*.66
 stone=stone*(1-(.24+.54*wet)[...,None])+cold*(.24+.54*wet)[...,None]
 ochre=smooth(13,45,R-B)*smooth(1,18,R-G)
 lit=smooth(69,173,Y)
 shadow=(1-smooth(30,100,Y))
 rng=np.random.default_rng(572519)
 gsmall=np.asarray(Image.fromarray(rng.integers(0,255,(1148,1148),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 gmed=np.asarray(Image.fromarray(rng.integers(0,255,(286,286),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 pores=smooth(.949,.998,rng.random((N,N),dtype=np.float32))
 mottled=4.8*gsmall+4.6*gmed-14*pores+v*(1-lit)*2.45*strata
 lift=(1-wet)*(4+25*v)*smooth(12,41,Y)*(1-.64*smooth(80,153,Y))
 da=11*lit+6*shadow+lift-18*wet-10*run+12*salt*(.29+.71*(1-v))+mottled
 base=stone+np.where(mask,da,0)[...,None]
 base+=np.stack([-3.2*wet-3.3*ochre-.07*lift,3.9*wet-1.5*ochre+.08*lift,6.1*wet+1.7*ochre+.22*lift],-1)*mask[...,None]
 base+=np.stack([2.4*salt,1.1*salt,-.4*salt],-1)*mask[...,None]
 bright=smooth(69,178,Y)*(1-v)*(1-wet)*smooth(.25,.69,gmed)
 base+=np.stack([8*bright,6*bright,4*bright],-1)*mask[...,None]
 base=Image.fromarray(np.clip(base,14,226).astype('u1'))
 dh=.0051*gmed-.0037*pores+.0035*strata*v
 dy,dx=np.gradient(dh);d=oldN.copy()
 d[...,:2]=.91*d[...,:2]+np.stack([-dx*8,dy*8],-1)*mask[...,None]
 d[...,2]=np.maximum(d[...,2],.12);d/=np.maximum(np.linalg.norm(d,axis=-1,keepdims=True),1e-13)
 normal=Image.fromarray(np.round((d*.5+.5)*255).clip(0,255).astype('u1'))
 rough=np.where(mask,np.clip(.79+.12*raworm[...,1]+.049*salt-.17*wet-.09*run+.04*gmed,.64,.99),.92)
 ao=np.clip(raworm[...,0]*.69+.31,.61,1)
 orm=Image.fromarray(np.uint8(np.clip(np.stack([ao,rough,np.zeros_like(rough)],-1)*255,0,255))).resize((768,768),Image.Resampling.LANCZOS)
 return base,normal,orm,count
rawD,rawB=open_glb('source-geometry.glb');A=load(rawD,0,rawB,3);SEAT=[0.,-.2072601318359375,0.] # actual center slab datum, not the lowest detached stone
def pack(name,g,base,normal,orm):
 p,n,uv,t,reject=g;edits=relief(p,n,t);wet,run,salt,vertical,strata=palette(p,n)
 shade=.99-.13*wet-.08*run+.007*salt+.020*strata
 color=np.uint8(np.round(np.clip(np.c_[shade*.984,shade*.996,shade*1.014,np.ones(len(p))],0,1)*255))
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 lo,hi=p.min(0).tolist(),p.max(0).tolist()
 pos=[]
 D={'asset':{'version':'2.0','generator':'LonelySail / leeward colonnade'},'scene':0,
 'scenes':[{'nodes':[0,1]}],'nodes':[{'name':'ForgottenRuinsVisual','mesh':0},{'name':'ForgottenRuinsSeat','translation':SEAT,'extras':{'anchor':'native substrate slab','notAWalkableFloor':True}}],
 'meshes':[{'name':'Colonnade stone, steps and native substrate','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Salt granite and drowned slate | opaque dielectric','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.92}}],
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
 if normal:D['materials'][0]['normalTexture']={'index':1,'scale':.84}
 if orm:
  D['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':2}
  D['materials'][0]['occlusionTexture']={'index':2,'strength':.64}
 for im,tag,q in [(base,'Cold salt stone, dry joints, and wet tide marks',91),(normal,'Carved source creases and rebalanced pore detail',88),(orm,'Stone ambient occlusion and patina roughness',85)]:
  if not im:continue
  w=io.BytesIO();im.save(w,format='JPEG',quality=q,subsampling=0,optimize=True);i=len(D['images'])
  D['images'].append(dict(name=tag,mimeType='image/jpeg',bufferView=put(w.getvalue())))
  D['textures'].append(dict(source=i,sampler=0))
 bin.extend(bytes(-len(bin)%4));D['buffers']=[{'byteLength':len(bin)}]
 j=json.dumps(D,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin
 Path(name).write_bytes(out);return dict(triangles=len(t),vertices=len(p),bytes=len(out),bounds=[lo,hi],sha256=hashlib.sha256(out).hexdigest(),seat=SEAT,primitives=1,removedZeroArea=reject,opaque=True,lights=0,strictContourCropWeathering=edits)
a,b=geom('detail'),geom('distance');tex,norm,orm,count=textures(a[0],a[1],a[2],a[3])
s=dict(sourceSHA=SHA,uvTexelsBeforeGutter=count,detail=pack('model.glb',a,tex,norm,orm),distance=pack('model-lod.glb',b,tex.resize((768,768),Image.Resampling.LANCZOS),None,None))
Path('build-proof.json').write_text(json.dumps(s,indent=2)+'\n')
