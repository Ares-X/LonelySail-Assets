"""Rebuild the dark coastal material and native near/distance ruins GLBs."""
import json,io,math,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt,gaussian_filter

SHA='c4f5e3e9854dbe138e1086a0120da767491d4f90c73a1439fea14b592b03b097'
assert hashlib.sha256(Path('original.glb').read_bytes()).hexdigest()==SHA
N=1280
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
 x,y,z=np.moveaxis(p,-1,0);vert=1-smooth(.14,.65,abs(n[...,1]))
 wet=(1-smooth(-.381,-.165,y+.016*np.sin(21*x+12*z)+.011*np.cos(36*z-17*x)))*(.7+.3*np.sin(13*x+29*z)**2)
 stipple=(.54+.46*np.sin(19*x-29*z+1.83*np.cos(13*x+21*z)))**3
 salt=smooth(-.34,-.22,y)*(1-smooth(-.135,.025,y))*stipple
 run=(.50+.50*np.cos(52*x+14*z+.64*np.sin(27*z)))**10*vert*(.66+.34*np.cos(25*y-3.7*z)**2)
 variance=.59*np.sin(18*x-24*z+9*y)+.38*np.sin(38*x+23*z+19*y)
 cap=smooth(.115,.301,y)*(1-vert)
 return wet,salt,run,variance,cap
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
 w,mask,count=project(p,n,uv,tri)
 wet,salt,run,variance,cap=palette(w[:,:,:3],w[:,:,3:])
 rgb=np.asarray(Image.open('source-base.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)
 sourceN=np.asarray(Image.open('source-normal.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)/127.5-1
 origORM=np.asarray(Image.open('source-orm.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)/255.
 R,G,B=np.moveaxis(rgb,-1,0);Y=rgb@[.229,.692,.079]
 greener=smooth(6,23,G-R)*smooth(13,45,G-B);olive=smooth(3,14,G-R)*smooth(7,28,G-B)
 foliage=np.clip(.85*greener+.32*olive,0,1)
 shade=np.asarray(Image.fromarray(Y.clip(0,255).astype('u1')).filter(ImageFilter.GaussianBlur(4.4)),dtype=np.float32)
 rng=np.random.default_rng(721113)
 fine=np.asarray(Image.fromarray(rng.integers(0,255,(525,525),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 med=np.asarray(Image.fromarray(rng.integers(0,255,(169,169),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 pits=smooth(.956,.994,rng.random((N,N),dtype=np.float32))
 # Source clefts and sculpted frieze remain. Avoid making the whole roof black
 # or replacing the authored climbing vines with color on a smooth wall.
 cool=rgb*.42+Y[...,None]*.58
 mod=(5.4*variance+11.5*salt-17.5*wet-6.8*run-9.0*cap+6*med+4.5*fine-10.5*pits)*(1-.82*foliage)
 color=cool+np.where(mask,mod,0)[...,None]
 color+=mask[...,None]*np.stack([-4*wet-3*cap,1.2*salt+1.1*wet,4.9*wet+3.1*cap],-1)
 depth=(Y*.80+3)[...,None]*np.array([.69,.85,.64])
 color=color*(1-foliage[...,None])+depth*foliage[...,None]
 base=Image.fromarray(np.uint8(np.clip(color,10,235)))
 height=.0058*med-.0034*pits+.0022*run+.0035*np.tanh((Y-shade)*.048)
 dy,dx=np.gradient(height)
 sourceN[...,:2]=.92*sourceN[...,:2]+np.stack([-8.0*dx,8.0*dy],-1)*mask[...,None]
 sourceN[...,2]=np.maximum(sourceN[...,2],.12);sourceN/=np.maximum(np.linalg.norm(sourceN,axis=-1,keepdims=True),1e-9)
 norm=Image.fromarray(np.uint8(np.clip(np.round((sourceN*.5+.5)*255),0,255))).resize((1024,1024),Image.Resampling.LANCZOS)
 rough=np.where(mask,(.78+.13*origORM[...,1]+.058*salt-.170*wet-.065*run+.031*foliage+.018*med).clip(.61,.99),.91)
 ao=(.27+.73*origORM[...,0]).clip(.61,1)
 orm=Image.fromarray(np.uint8(np.clip(np.stack([ao,rough,np.zeros_like(rough)],-1)*255,0,255))).resize((512,512),Image.Resampling.LANCZOS)
 return base,norm,orm,count
rawD,rawB=open_glb('source-geometry.glb');A=load(rawD,0,rawB,3);SEAT=[0.,-.390289306640625,0.] # plan / contact verified separately
def pack(name,g,base,normal,orm):
 p,n,uv,t,reject=g;wet,salt,run,var,cap=palette(p,n)
 shade=.99-.19*wet-.035*run+.021*salt-.026*cap+.014*var
 color=np.uint8(np.round(np.clip(np.c_[shade*.984,shade*.996,shade*1.014,np.ones(len(p))],0,1)*255))
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 lo,hi=p.min(0).tolist(),p.max(0).tolist()
 pos=[]
 D={'asset':{'version':'2.0','generator':'LonelySail / compact tidal stone shrine'},'scene':0,
 'scenes':[{'nodes':[0,1]}],'nodes':[{'name':'StoneGableShrineVisual','mesh':0},{'name':'StoneGableShrineSeat','translation':SEAT,'extras':{'anchor':'native masonry underside reference','notAnInstalledCollider':True}}],
 'meshes':[{'name':'Single preserved gabled shrine and backed portal','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Damp basalt, dressed coping, and olive vines','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.92}}],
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
 if normal:D['materials'][0]['normalTexture']={'index':1,'scale':.63}
 if orm:
  D['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':2}
 for im,tag,q in [(base,'Quiet stone and original foliage atlas',91),(normal,'Native masonry joints and stone micro pore',84),(orm,'Wet tide-dark foot and dry limestone crest',85)]:
  if not im:continue
  w=io.BytesIO();im.save(w,format='JPEG',quality=q,subsampling=0,optimize=True);i=len(D['images'])
  D['images'].append(dict(name=tag,mimeType='image/jpeg',bufferView=put(w.getvalue())))
  D['textures'].append(dict(source=i,sampler=0))
 bin.extend(bytes(-len(bin)%4));D['buffers']=[{'byteLength':len(bin)}]
 j=json.dumps(D,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin
 Path(name).write_bytes(out);return dict(triangles=len(t),vertices=len(p),bytes=len(out),bounds=[lo,hi],sha256=hashlib.sha256(out).hexdigest(),seat=SEAT,primitives=1,removedZeroArea=reject,opaque=True,lights=0)
def retain_source_normals(q):
 P,N,U,T,_=q
 p=load(rawD,0,rawB,3);n=load(rawD,1,rawB,3);uv=load(rawD,2,rawB,2)
 norm=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 old=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-8)
 dist,ids=cKDTree(np.c_[p,uv*.94]).query(np.c_[P,U*.94],k=8,workers=1)
 z=norm[ids];similar=np.sum(z*old[:,None,:],axis=-1)
 W=np.where((similar>.38)&(dist<.045),(np.maximum(similar+.04,0)**1.2)/(dist+.0025)**2,0.)
 sumw=W.sum(1,keepdims=True)
 avg=(z*W[...,None]).sum(1)/np.maximum(sumw,1e-12)
 inside=sumw[:,0]>0
 N[inside]=.15*old[inside]+.85*avg[inside]
 N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-8)
 return dict(picked=int(inside.sum()),candidateVertices=len(N),matchOriginalXyzAndUvCharts=True)
def portal_mask(P,T,kind):
 t=P[T];C=t.mean(1);N=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);L=np.linalg.norm(N,axis=1)
 if kind=='ornate outer jamb':
  return (C[:,0]>.061)&(C[:,0]<.201)&(C[:,1]>-.264)&(C[:,1]<.234)&(abs(C[:,2])<.121)&(N[:,0]>.52*L)
 return (C[:,0]>-.260)&(C[:,0]<-.244)&(C[:,1]>-.237)&(C[:,1]<.061)&(abs(C[:,2])<.093)&(N[:,0]>.55*L)
def coords(P,tag):
 bounds=((-0.143,-.281),(.143,.252))if tag=='ornate outer jamb'else((-.107,-.254),(.107,.073))
 lo,hi=map(np.asarray,bounds)
 return (P[...,[2,1]]-lo)/(hi-lo)
def bilinear(im,uv):
 a=np.asarray(im,np.float32);H,W=a.shape[:2]
 xy=uv.clip(0,1)*[W-1,H-1];x,y=xy[...,0],xy[...,1]
 X,Y=np.floor(x).astype(int),np.floor(y).astype(int);dx,dy=(x-X)[...,None],(y-Y)[...,None]
 XX,YY=np.minimum(X+1,W-1),np.minimum(Y+1,H-1)
 return (a[Y,X]*(1-dx)*(1-dy)+a[Y,XX]*dx*(1-dy)+a[YY,X]*(1-dx)*dy+a[YY,XX]*dx*dy)
def front_atlas(geom,base,normal,orm):
 P,N,U,T,rej=geom
 R=load(rawD,0,rawB,3);V=load(rawD,2,rawB,2);S=load(rawD,3,rawB,1).reshape(-1,3)
 Td=T.copy();orig=P.copy();
 U=U.copy();U[:,0]*=.5
 atlas=[]
 for im,q in [(base,1024),(normal,1024),(orm,512)]:
  a=Image.new('RGB',(q*2,q));a.paste(im.resize((q,q),Image.Resampling.LANCZOS),(0,0));atlas.append(a)
 results=[];tileWidth=512;tileHeight=1024;scale=np.array([500,1012])
 for u,tag in enumerate(['ornate outer jamb','true inner recess backing']):
  raw=portal_mask(R,S,tag);take=portal_mask(orig,T,tag)
  assert raw.sum()>450 and take.sum()>55
  GT=S[raw];W=coords(R[GT],tag)*scale+[5.5,5.5]
  depth=np.full((tileHeight,tileWidth),-2,dtype='f4');UV=np.zeros((tileHeight,tileWidth,2),dtype='f4')
  for (a,b,c),g in zip(W,GT):
   x0,y0=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
   x1,y1=np.minimum([tileWidth-1,tileHeight-1],np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
   if x0>x1 or y0>y1:continue
   e,f=b-a,c-a;d=e[0]*f[1]-e[1]*f[0]
   if abs(d)<1e-10:continue
   y,x=np.ogrid[y0:y1+1,x0:x1+1]
   A=((x-a[0])*f[1]-(y-a[1])*f[0])/d;B=((y-a[1])*e[0]-(x-a[0])*e[1])/d
   ht=R[g[0],0]+A*(R[g[1],0]-R[g[0],0])+B*(R[g[2],0]-R[g[0],0])
   view=depth[y0:y1+1,x0:x1+1];valid=(A>=-1e-6)&(B>=-1e-6)&(A+B<=1.000001)&(ht>view)
   view[valid]=ht[valid]
   UV[y0:y1+1,x0:x1+1][valid]=V[g[0]]+A[valid,None]*(V[g[1]]-V[g[0]])+B[valid,None]*(V[g[2]]-V[g[0]])
  hit=depth>-1;assert hit.sum()>26000
  ne=distance_transform_edt(~hit,return_distances=False,return_indices=True)
  XY=UV[ne[0],ne[1]]
  A=Image.fromarray(np.uint8(np.round(bilinear(base,XY)).clip(0,255)))
  G=Image.fromarray(np.uint8(np.round(bilinear(orm,XY)).clip(0,255)))
  # Direct X-height gradients in the new YZ chart rather than rotating a
  # source chart tangent across seams on the visible carved blocks.
  dy,dz=np.gradient(gaussian_filter(depth[ne[0],ne[1]],1.38))
  nat=np.stack([-.14*dz*(500/.286),.14*dy*(1012/.533),np.ones_like(dy)],-1)
  nat/=np.maximum(np.linalg.norm(nat,axis=-1,keepdims=True),1e-12)
  B=Image.fromarray(np.uint8(np.round((nat*.5+.5)*255).clip(0,255)))
  off=1024+512*u
  for j,(im,dim)in enumerate([(A,1024),(B,1024),(G,512)]):
   atlas[j].paste(im.resize((dim//2,dim),Image.Resampling.LANCZOS),(off*dim//1024,0))
  sel=np.unique(T[take]);r=np.arange(len(orig),dtype='i4');r[sel]=np.arange(len(P),len(P)+len(sel));Td[take]=r[T[take]]
  new=(coords(orig[sel],tag).clip(0,1)*scale+[off+6,6])/[2048,1024]
  P=np.concatenate([P,orig[sel]],axis=0);N=np.concatenate([N,N[sel].copy()],axis=0);U=np.concatenate([U,new.astype('f4')],axis=0)
  results.append(dict(chart=tag,rawFaces=int(raw.sum()),affectedFaces=int(take.sum()),nativeProjectionTexels=int(hit.sum())))
 assert np.array_equal(orig[T],P[Td])
 return (P,N,U,Td,rej),atlas,results
a=geom('detail');found=retain_source_normals(a);tex,norm,orm,count=textures(a[0],a[1],a[2],a[3]);a,atlas,front=front_atlas(a,tex,norm,orm)
s=dict(sourceSHA=SHA,uvTexelsBeforeGutter=count,sourceNormalTransfer=found,reprojectedPortalCharts=front,identicalPerTriangleCoordinatesAfterProjection=True,detail=pack('model.glb',a,*atlas))
Path('build-proof.json').write_text(json.dumps(s,indent=2)+'\n')
