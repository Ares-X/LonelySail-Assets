"""Rebuild the dark coastal material and native near/distance ruins GLBs."""
import json,io,math,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
SHA='5f676f2d1e3793c79d9727dd63d6a138aa6cedcc9d4be964f71b9f685d9c02ff'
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
 x,y,z=np.moveaxis(p,-1,0)
 ny=np.abs(n[...,1]);nz=np.abs(n[...,2]);nx=np.abs(n[...,0])
 vertical=(1-smooth(.12,.64,ny))
 turn=(.57+.21*np.sin(19*x-16*z)+.16*np.cos(32*x+21*z))
 tide=.026*np.sin(18*x+14*z)+.012*np.cos(39*z-23*x)
 wet=(1-smooth(-.472,-.279,y+tide))*(.68+.32*turn)
 angle=smooth(.28,.56,nz)*smooth(.36,.57,ny)*(1-smooth(.86,.97,ny))
 roof=angle*smooth(-.18,-.06,y)*(1-.73*vertical)*smooth(-.35,-.26,x)
 drip=(.51+.49*np.sin(52*x-39*z+.51*np.cos(31*z+8*x)))**12
 run=vertical*drip*(.54+.46*np.cos(29*y-11*x)**2)
 salt=smooth(-.424,-.281,y+tide)*(1-smooth(-.14,.09,y))*vertical*turn
 layer=np.sin(57*y+6.7*x+3.8*np.sin(9*x-4*z))+.4*np.cos(117*y-17*z)
 return wet,roof,run,salt,vertical,layer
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
 wet,roof,run,salt,vertical,layer=palette(w[...,:3],w[...,3:])
 rgb=np.asarray(Image.open('source-base.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)
 R,G,B=np.moveaxis(rgb,-1,0);Y=rgb@[.228,.696,.076]
 leaf=smooth(6,24,G-R)*smooth(13,44,G-B)
 vein=smooth(4,15,G-R)*smooth(6,24,G-B)
 dark=1-smooth(27,77,Y)
 pale=smooth(95,180,Y)*(1-.44*roof)
 gray=rgb*.28+.72*Y[...,None]
 rng=np.random.default_rng(176024)
 g=np.asarray(Image.fromarray(rng.integers(0,255,(520,520),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 g2=np.asarray(Image.fromarray(rng.integers(0,255,(171,171),dtype='u1')).resize((N,N),Image.Resampling.BILINEAR),np.float32)/127.5-1
 pits=smooth(.955,.996,rng.random((N,N),dtype=np.float32))
 # Deep joins use their original natural cast shadows; walls receive mineral
 # staining and the true pitched roof gets its own cool, nonmetallic finish.
 wear=(6*pale+15*salt-13*wet-8*roof-10*run+3.7*g+3.9*g2-10*pits+.85*layer*vertical)
 wear*=1-.7*leaf
 stone=gray+(wear*mask)[...,None]
 stone+=np.stack([-.8*salt-7*roof,2.8*salt+1.1*roof,2.7*salt+6.6*roof],-1)*mask[...,None]
 stone+=np.stack([3.4*dark,3.7*dark,6.1*dark],-1)*mask[...,None]
 moss=(.88*Y+8)[...,None]*np.array([.70,.82,.59])
 weight=np.clip(.88*leaf+.13*vein,0,.95)[...,None]
 color=stone*(1-weight)+moss*weight
 base=Image.fromarray(np.clip(color,8,231).astype('u1'))
 bl=np.asarray(Image.fromarray(Y.clip(0,255).astype('u1')).filter(ImageFilter.GaussianBlur(4.0)),dtype=np.float32)
 h=.012*np.tanh((Y-bl)*.060)+.006*g-.004*pits-.0045*run+.0017*vertical*layer
 dy,dx=np.gradient(h);d=np.stack([-10.4*dx,10.4*dy,np.ones_like(dx)],-1)
 d/=np.linalg.norm(d,axis=-1,keepdims=True)
 normal=Image.fromarray(np.uint8(np.clip(np.round((d*.5+.5)*255),0,255))).resize((768,768),Image.Resampling.LANCZOS)
 rough=np.where(mask,np.clip(.87+.043*salt-.157*wet-.079*roof+.018*g,.66,.96),.9)
 orm=Image.fromarray(np.uint8(np.clip(np.stack([np.ones_like(rough),rough,np.zeros_like(rough)],-1)*255,0,255))).resize((384,384),Image.Resampling.LANCZOS)
 return base,normal,orm,count
rawD,rawB=open_glb('source-geometry.glb');A=load(rawD,0,rawB,3);SEAT=[0.,-.50146484375,0.] # plan / contact verified separately
def pack(name,g,base,normal,orm):
 p,n,uv,t,reject=g;wet,roof,run,salt,vertical,layer=palette(p,n)
 shade=.99-.16*wet-.065*run+.014*salt-.077*roof+.015*layer
 color=np.uint8(np.round(np.clip(np.c_[shade*.984,shade*.996,shade*1.014,np.ones(len(p))],0,1)*255))
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 lo,hi=p.min(0).tolist(),p.max(0).tolist()
 pos=[]
 D={'asset':{'version':'2.0','generator':'LonelySail / lee chapel shell'},'scene':0,
 'scenes':[{'nodes':[0,1]}],'nodes':[{'name':'GothicChurchVisual','mesh':0},{'name':'GothicChurchSeat','translation':SEAT,'extras':{'anchor':'native substrate slab','notAWalkableFloor':True}}],
 'meshes':[{'name':'Pointed roof, buttresses, and open stone tracery','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Slate and bruised salt basalt | opaque dielectric','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.92}}],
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
 if normal:D['materials'][0]['normalTexture']={'index':1,'scale':.49}
 if orm:
  D['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':2}
 for im,tag,q in [(base,'Weathered roof and subdued mortar',91),(normal,'Stone pore and seam microrelief',84),(orm,'Differential slate and salt stone roughness',85)]:
  if not im:continue
  w=io.BytesIO();im.save(w,format='JPEG',quality=q,subsampling=0,optimize=True);i=len(D['images'])
  D['images'].append(dict(name=tag,mimeType='image/jpeg',bufferView=put(w.getvalue())))
  D['textures'].append(dict(source=i,sampler=0))
 bin.extend(bytes(-len(bin)%4));D['buffers']=[{'byteLength':len(bin)}]
 j=json.dumps(D,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin
 Path(name).write_bytes(out);return dict(triangles=len(t),vertices=len(p),bytes=len(out),bounds=[lo,hi],sha256=hashlib.sha256(out).hexdigest(),seat=SEAT,primitives=1,removedZeroArea=reject,opaque=True,lights=0)
def transfer_far_normals(near,far):
 p,n,uv,tr,total=near;q,n0,qu,_,_=far
 n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
 n0/=np.maximum(np.linalg.norm(n0,axis=1,keepdims=True),1e-9)
 # UV proximity distinguishes opposing faces and duplicated hard edges at the
 # same position. Reject large or reversed candidates instead of changing side.
 dist,idx=cKDTree(np.c_[p,uv*.76]).query(np.c_[q,qu*.76],k=4,workers=1)
 nn=n[idx];agree=np.sum(nn*n0[:,None,:],axis=-1)
 w=np.where((agree>.1)&(dist<.081),np.maximum(agree,.1)**1.2/(dist+.004)**2,0.)
 blended=(nn*w[...,None]).sum(axis=1)/np.maximum(w.sum(1,keepdims=True),1e-8)
 choose=w.sum(axis=1)>0
 n0[choose]=.22*n0[choose]+.78*blended[choose]
 n0/=np.maximum(np.linalg.norm(n0,axis=1,keepdims=True),1e-9)
 return dict(matchedFarNormals=int(choose.sum()),farVertices=len(choose),sourceAndUvNearest=True)
def roof_uv_coord(positions,name):
 # A regular world-plane chart only for the measured slates; z is folded per
 # nominated side, keeping the pitched surface one-to-one in horizontal XY.
 x,z=positions[...,0],abs(positions[...,2])
 return np.stack([(x+.257)/.514,
   (z+.015)/.233 if name=='nave roof' else (z-.184)/.285],-1)
def slate_tile(near,pick,img,name):
 p,n,uv,tr,r=near;Q=p[tr[pick]];Us=uv[tr[pick]];D=256
 q=roof_uv_coord(Q,name)*(D-8)+3.5
 U=np.zeros((D,D,2),np.float32);mask=np.zeros((D,D),bool)
 for (a,b,c),uvs in zip(q,Us):
  x0,y0=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
  x1,y1=np.minimum(D-1,np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
  if x0>x1 or y0>y1:continue
  ab,ac=b-a,c-a;d=ab[0]*ac[1]-ab[1]*ac[0]
  if abs(d)<1e-9:continue
  yy,xx=np.ogrid[y0:y1+1,x0:x1+1]
  u=((xx-a[0])*ac[1]-(yy-a[1])*ac[0])/d;v=((yy-a[1])*ab[0]-(xx-a[0])*ab[1])/d
  use=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
  U[y0:y1+1,x0:x1+1][use]=uvs[0]+u[use,None]*(uvs[1]-uvs[0])+v[use,None]*(uvs[2]-uvs[0])
  mask[y0:y1+1,x0:x1+1]|=use
 assert mask.sum()>10000
 nearest=distance_transform_edt(~mask,return_distances=False,return_indices=True)
 U=U[nearest[0],nearest[1]]
 a=np.asarray(img,np.float32);y,x=a.shape[:2];xy=U.clip(0,1)*[x-1,y-1]
 xx,yy=xy[...,0],xy[...,1];i,j=np.floor(xx).astype(int),np.floor(yy).astype(int)
 vx,vy=(xx-i)[...,None],(yy-j)[...,None]
 ii,jj=np.minimum(i+1,x-1),np.minimum(j+1,y-1)
 return Image.fromarray(np.round((1-vx)*(1-vy)*a[j,i]+vx*(1-vy)*a[j,ii]+(1-vx)*vy*a[jj,i]+vx*vy*a[jj,ii]).clip(0,255).astype('u1'))
def preserve_roof_planes(near,far,tex):
 def analyze(g):
  p,n,uv,tr,rej=g;Q=p[tr];c=Q.mean(1);norm=np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0])
  area=np.linalg.norm(norm,axis=1);norm/=np.maximum(area[:,None],1e-12)
  return c,norm,area
 ref,nref,aref=analyze(near);q,n,uv,t,r=far;cent,ngeom,_=analyze(far);t=t.copy();after=[]
 atlas=Image.new("RGB",(1024,512));atlas.paste(tex.resize((512,512),Image.Resampling.LANCZOS),(0,0))
 uv=uv.copy();uv[:,0]*=.5
 for name in ['nave roof','lower lean-to']:
  for sign in [-1,1]:
   def band(c,u):
    side=(c[:,2]*sign>0)&(u[:,2]*sign>.50)&(abs(u[:,0])<.16)
    if name=='nave roof':return side&(c[:,1]>.257)&(abs(c[:,0])<.228)&(abs(c[:,2])<.177)&(u[:,1]>.44)&(u[:,1]<.70)
    return side&(c[:,1]>-.100)&(c[:,1]<.159)&(abs(c[:,0])<.176)&(abs(c[:,2])>.225)&(abs(c[:,2])<.435)&(u[:,1]>.66)&(u[:,1]<.87)
   orig=band(ref,nref);sel=band(cent,ngeom);count=int(sel.sum())
   weights=aref[orig];plane=(nref[orig]*weights[:,None]).sum(0);plane/=np.linalg.norm(plane)
   assert count>10 and abs(plane[0])<.10
   # Duplicating only normal ownership for the measured slate portions keeps the
   # far winding and per-triangle positions bit-identical, while separating the
   # opposite-side, ridge and eaves normal derivatives which cause diagonal bands.
   ids=np.unique(t[sel]);nexti=np.arange(len(q),len(q)+len(ids),dtype=t.dtype)
   rem=np.arange(len(q),dtype=t.dtype);rem[ids]=nexti;t[sel]=rem[t[sel]]
   xoff,yoff=(512 if sign==-1 else 768),(0 if name=='nave roof' else 256)
   tile=slate_tile(near,orig,tex,name);atlas.paste(tile,(xoff,yoff))
   uvNew=(roof_uv_coord(q[ids],name).clip(0,1)*248+[xoff+4,yoff+4])/[1024,512]
   q=np.concatenate([q,q[ids].copy()]); uv=np.concatenate([uv,uvNew.astype(uv.dtype)])
   n=np.concatenate([n,np.tile(plane,(len(ids),1)).astype(n.dtype)])
   after.append(dict(name=name,side=sign,protectedFarFaces=count,sourceReferenceFaces=int(orig.sum()),nativeWeightedNormal=plane.tolist()))
 assert np.array_equal(q[t],far[0][far[3]])
 return (q,n,uv,t,r),after,atlas
a,b=geom('detail'),geom('distance');transfer=transfer_far_normals(a,b);tex,norm,orm,count=textures(a[0],a[1],a[2],a[3]);b,roof,farTex=preserve_roof_planes(a,b,tex)
s=dict(sourceSHA=SHA,uvTexelsBeforeGutter=count,farNormalTransfer=transfer,independentlyOwnedRoofPlaneNormals=roof,detail=pack('model.glb',a,tex,norm,orm),distance=pack('model-lod.glb',b,farTex,None,None))
Path('build-proof.json').write_text(json.dumps(s,indent=2)+'\n')
