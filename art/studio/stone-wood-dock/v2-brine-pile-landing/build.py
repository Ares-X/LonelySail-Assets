"""Rebuild the dark coastal material and native near/distance ruins GLBs."""
import json,io,math,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import distance_transform_edt,gaussian_filter

SHA='0505e882902681139b23bb8ae9f7b073a182eb9fa929cd87a1d2fca72381bb53'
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
 x,y,z=np.moveaxis(p,-1,0);ny=np.abs(n[...,1])
 rock=1-smooth(-.108,-.071,y+.008*np.sin(35*x+29*z))
 wrack=(1-smooth(-.084,-.022,y+.009*np.sin(29*x-39*z)))*(.7+.3*np.cos(19*x+13*z)**2)
 drip=(.54+.46*np.sin(33*x+40*z+.55*np.cos(89*x+38*z)))**11
 flow=drip*(1-smooth(.24,.9,ny))*smooth(-.10,-.015,y)*(1-smooth(.042,.114,y))
 top=smooth(.53,.93,ny)*smooth(.010,.038,y)*(1-smooth(.068,.091,y))
 salt=smooth(-.109,-.072,y)*(1-smooth(-.043,.035,y))*(.5+.5*np.sin(27*z+13*x))**3
 grain=np.sin(182*z+2.9*np.sin(8*x)+.48*np.sin(29*x+11*z))+.31*np.cos(357*z+24*x)
 return rock,wrack,flow,top,salt,grain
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
 rock,wrack,flow,top,salt,grain=palette(w[:,:,:3],w[:,:,3:])
 orig=np.asarray(Image.open('source-base.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)
 srcnorm=np.asarray(Image.open('source-normal.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)/127.5-1
 srcorm=np.asarray(Image.open('source-orm.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)/255.
 R,G,B=np.moveaxis(orig,-1,0);Y=orig@[.229,.691,.080];warm=smooth(7,36,(R-B))*smooth(2,17,R-G)
 moss=smooth(5,21,G-R)*smooth(11,41,G-B)
 rng=np.random.default_rng(54713)
 small=np.asarray(Image.fromarray(rng.integers(0,255,(676,676),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 mid=np.asarray(Image.fromarray(rng.integers(0,255,(202,202),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 pits=smooth(.976,.997,rng.random((N,N),dtype=np.float32))
 stonemix=(.22+.58*rock)*(1-.50*moss)
 aged=orig*(1-stonemix[...,None])+Y[...,None]*stonemix[...,None]
 # 3D patch masks respect the old boards and stone pads. No dark paint
 # across the whole asset: floor stays scuffed and shows original board seams.
 delta=5.4*top+12*salt-14*wrack-6*flow+5.0*mid+2.6*small-14*pits+2.8*top*grain
 aged+=(delta*mask)[...,None]
 aged+=np.stack([-4.8*rock+3.5*warm*top,-.3*rock+.4*warm*top,5.8*rock-5.5*warm*top],-1)*mask[...,None]
 # The broad "silver" patch is a confirmed uniform placeholder atlas region
 # (RGB ~130, G rough ~122, B metallic ~128), despite physical plank relief.
 # Correct only near-horizontal timber there, with along-grain authored streaks.
 X,Yw,Z=np.moveaxis(w[:,:,:3],-1,0)
 patch=smooth(.07,.35,srcorm[...,2])*(1-smooth(7,23,np.maximum.reduce([R,G,B])-np.minimum.reduce([R,G,B])))
 patch*=smooth(.58,.84,np.maximum(w[:,:,4],0))*smooth(.025,.037,Yw)*(1-smooth(.061,.076,Yw))*mask
 axial=X+.0017*np.sin(29*Z+13*X)+.0009*np.sin(68*Z)
 thread=(np.sin(1450*axial+.38*np.cos(27*Z))+.52*np.sin(725*axial+.7*np.sin(17*Z)))
 wash=np.sin(141*axial+1.3*np.sin(13*Z))+.45*np.cos(223*axial+7.2*Z)
 shallow=8.1*wash+3.0*thread+4.8*mid+4.1*small-9.3*pits
 nativeEdge=2.2*np.sin(32*X-8*Z)+2.1*np.cos(45*Z-20*X)
 aged=aged*(1-patch[...,None])+([121.,105.,91.]+(shallow+nativeEdge+4.4*top)[...,None])*patch[...,None]

 base=Image.fromarray(np.clip(aged,9,230).astype('u1'))
 h=.006*mid-.0038*pits+.0032*top*grain+.0012*patch*thread
 dy,dx=np.gradient(h)
 normal=srcnorm.copy();normal[...,:2]=.95*normal[...,:2]+np.stack([-8*dx,8*dy],-1)*mask[...,None]
 normal[...,2]=np.maximum(normal[...,2],.13);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
 normal=Image.fromarray(np.uint8(np.clip(np.round((normal*.5+.5)*255),0,255))).resize((1024,1024),Image.Resampling.LANCZOS)
 rough=np.where(mask,(.82+.09*srcorm[...,1]+.037*salt-.22*wrack-.076*flow+.022*mid).clip(.60,.98),.92)
 ao=(.3+.7*srcorm[...,0]).clip(.60,1.)
 orm=Image.fromarray(np.uint8(np.clip(np.stack([ao,rough,np.zeros_like(rough)],-1)*255,0,255))).resize((512,512),Image.Resampling.LANCZOS)
 return base,normal,orm,count
rawD,rawB=open_glb('source-geometry.glb');A=load(rawD,0,rawB,3);SEAT=[.458,.043,.135] # plan / contact verified separately
def pack(name,g,base,normal,orm):
 p,n,uv,t,reject=g;stone,wet,run,top,salt,layer=palette(p,n)
 shade=.99-.17*wet-.049*run+.023*salt+.022*top+.007*layer*top
 color=np.uint8(np.round(np.clip(np.c_[shade*.984,shade*.996,shade*1.014,np.ones(len(p))],0,1)*255))
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 lo,hi=p.min(0).tolist(),p.max(0).tolist()
 pos=[]
 D={'asset':{'version':'2.0','generator':'LonelySail / stone foot L landing'},'scene':0,
 'scenes':[{'nodes':[0,1]}],'nodes':[{'name':'StoneWoodDockVisual','mesh':0},{'name':'StoneWoodDockShoreEntry','translation':SEAT,'extras':{'anchor':'actual +X landing approach reference','notAnInstalledCollider':True}}],
 'meshes':[{'name':'Original L landing, rails, braces, and eight native stone feet','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Aged timber and shore-stained stone','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.92}}],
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
 if normal:D['materials'][0]['normalTexture']={'index':1,'scale':.78}
 if orm:
  D['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':2}
 for im,tag,q in [(base,'Brine worn boards and stone pads',91),(normal,'Retained plank fiber and stone pore',84),(orm,'Dry tops and wet lower assembly',85)]:
  if not im:continue
  w=io.BytesIO();im.save(w,format='JPEG',quality=q,subsampling=0,optimize=True);i=len(D['images'])
  D['images'].append(dict(name=tag,mimeType='image/jpeg',bufferView=put(w.getvalue())))
  D['textures'].append(dict(source=i,sampler=0))
 bin.extend(bytes(-len(bin)%4));D['buffers']=[{'byteLength':len(bin)}]
 j=json.dumps(D,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin
 Path(name).write_bytes(out);return dict(triangles=len(t),vertices=len(p),bytes=len(out),bounds=[lo,hi],sha256=hashlib.sha256(out).hexdigest(),seat=SEAT,primitives=1,removedZeroArea=reject,opaque=True,lights=0)
def top_deck_mask(p,t):
 Q=p[t];c=Q.mean(1);N=np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0])
 norm=np.linalg.norm(N,axis=1)
 return (c[:,1]>.024)&(c[:,1]<.073)&(Q[:,:,1].min(1)>.010)&(Q[:,:,1].max(1)<.091)&(N[:,1]>.45*norm)
def world_chart(q):
 return (q[...,[0,2]]-np.array([-.509,-.340]))/np.array([1.018,.681])
def bilinear(im,u):
 a=np.asarray(im,np.float32);H,W=a.shape[:2]
 xy=u.clip(0,1)*[W-1,H-1];x,y=xy[...,0],xy[...,1]
 X,Y=np.floor(x).astype(int),np.floor(y).astype(int);dx,dy=(x-X)[...,None],(y-Y)[...,None]
 XX,YY=np.minimum(X+1,W-1),np.minimum(Y+1,H-1)
 return (a[Y,X]*(1-dx)*(1-dy)+a[Y,XX]*dx*(1-dy)+a[YY,X]*(1-dx)*dy+a[YY,XX]*dx*dy)
def deck_atlas(g,base,normal,orm):
 P,N,U,T,rej=g
 R=load(rawD,0,rawB,3);V=load(rawD,2,rawB,2);S=load(rawD,3,rawB,1).reshape(-1,3)
 DM=1024;MS=1012
 keep=top_deck_mask(R,S);tris=S[keep];w=world_chart(R[tris])*MS+5.5
 colorUV=np.zeros((DM,DM,2),'f4');h=np.full((DM,DM),-2,'f4')
 for (a,b,c),t in zip(w,tris):
  x0,y0=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
  x1,y1=np.minimum(DM-1,np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
  if x0>x1 or y0>y1:continue
  e,f=b-a,c-a;d=e[0]*f[1]-e[1]*f[0]
  if abs(d)<1e-10:continue
  y,x=np.ogrid[y0:y1+1,x0:x1+1]
  A=((x-a[0])*f[1]-(y-a[1])*f[0])/d
  B=((y-a[1])*e[0]-(x-a[0])*e[1])/d
  ht=R[t[0],1]+A*(R[t[1],1]-R[t[0],1])+B*(R[t[2],1]-R[t[0],1])
  yv=h[y0:y1+1,x0:x1+1]
  ok=(A>=-1e-6)&(B>=-1e-6)&(A+B<=1.000001)&(ht>yv)
  yv[ok]=ht[ok]
  colorUV[y0:y1+1,x0:x1+1][ok]=V[t[0]]+A[ok,None]*(V[t[1]]-V[t[0]])+B[ok,None]*(V[t[2]]-V[t[0]])
 hits=h>-1;assert hits.sum()>140000
 nearest=distance_transform_edt(~hits,return_distances=False,return_indices=True)
 UV=colorUV[nearest[0],nearest[1]]
 trueBoard=Image.fromarray(np.uint8(np.clip(np.round(bilinear(base,UV)),0,255)))
 trueOrm=Image.fromarray(np.uint8(np.clip(np.round(bilinear(orm,UV)),0,255)))
 dh=h[nearest[0],nearest[1]]
 y,x=np.gradient(gaussian_filter(dh,1.60))
 normalBoard=np.stack([-.12*x*(MS/1.018),.12*y*(MS/.681),np.ones_like(x)],-1)
 normalBoard/=np.linalg.norm(normalBoard,axis=2,keepdims=True)
 normalBoard=Image.fromarray(np.uint8(np.clip(np.round((normalBoard*.5+.5)*255),0,255)))
 atlases=[]
 for im,deck,q in [(base,trueBoard,1024),(normal,normalBoard,1024),(orm,trueOrm,512)]:
  a=Image.new('RGB',(2*q,q));a.paste(im.resize((q,q),Image.Resampling.LANCZOS),(0,0))
  a.paste(deck.resize((q,q),Image.Resampling.LANCZOS),(q,0));atlases.append(a)
 chosen=top_deck_mask(P,T);ids=np.unique(T[chosen]);i=np.arange(len(P),dtype='i4')
 remap=i.copy();remap[ids]=np.arange(len(P),len(P)+len(ids));tt=T.copy();tt[chosen]=remap[T[chosen]]
 previous=U.copy();previous[:,0]*=.5
 new=(world_chart(P[ids]).clip(0,1)*MS+[1024+6,6])/[2048,1024]
 Q=np.concatenate([P,P[ids].copy()]);Qn=np.concatenate([N,N[ids].copy()]);QU=np.concatenate([previous,new.astype('f4')])
 assert np.array_equal(P[T],Q[tt]) # no change to any face, winding, or geometry.
 return (Q,Qn,QU,tt,rej),atlases,dict(sourcePlanarDeckFaces=int(keep.sum()),candidateRemappedFaces=int(chosen.sum()),newUvSeamVertices=len(ids),copiedFaceVerticesUnchanged=True,topSourceCoverageTexels=int(hits.sum()),atlasDimensions=[[2048,1024],[2048,1024],[1024,512]])
a=geom('detail');tex,norm,orm,count=textures(a[0],a[1],a[2],a[3]);a,texturesPack,deck=deck_atlas(a,tex,norm,orm)
s=dict(sourceSHA=SHA,uvTexelsBeforeGutter=count,scopedPlaceholderToTimber=True,retainedDeckProjection=deck,detail=pack('model.glb',a,*texturesPack))
Path('build-proof.json').write_text(json.dumps(s,indent=2)+'\n')
