"""Rebuild the natural carved-stone surface for the exact static tablet statue."""
import json,io,math,hashlib,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt,gaussian_filter

SHA='ac436b49352344e2b8a3dfbc6ab364927cf25a1c1bec394b282b496050ed3bce'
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
 v=1-smooth(.13,.73,abs(n[...,1]))
 shore=y+.013*np.sin(31*x+16*z)+.009*np.sin(62*z-28*x)
 wet=(1-smooth(-.485,-.342,shore))*(.72+.28*np.sin(15*x+20*z)**2)
 salts=(smooth(-.48,-.425,shore)*(1-smooth(-.38,-.265,shore)))*(.41+.59*np.abs(np.sin(22*x+18*z+1.2*np.cos(24*z)))**3)
 runoff=(.5+.5*np.cos(51*x+41*z+1.4*np.sin(30*z)))**10*v*(.57+.43*np.sin(18*y+33*z)**2)
 layers=.60*np.sin(16*x-23*z+7*y)+.34*np.sin(39*x+22*z+13*y)
 return wet,salts,runoff,layers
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
 w,owned,texels=project(p,n,uv,tri)
 wet,salt,runoff,layers=palette(w[:,:,:3],w[:,:,3:])
 orig=Image.open('source-base.jpg').convert('RGB').resize((N,N),Image.Resampling.LANCZOS)
 rgb=np.asarray(orig,np.float32);Y=rgb@[.2126,.7152,.0722]
 mid=np.asarray(Image.fromarray(Y.clip(0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(4.8)),np.float32)
 rng=np.random.default_rng(208117)
 grain=[]
 for s in [193,599]:
  a=Image.fromarray(rng.integers(0,255,(s,s),dtype='uint8')).resize((N,N),Image.Resampling.BILINEAR)
  grain.append(np.asarray(a,np.float32)/127.5-1)
 med,fine=grain;pores=smooth(.977,.998,rng.random((N,N),dtype=np.float32))
 # Keep the source tonal relief and hand-carved plaque. Keep restrained olive
 # in pits/wet plinth, move highlight and body into cool neutral grey slate.
 chroma=rgb-Y[...,None]
 upper=smooth(-.30,.36,w[:,:,1])
 cold=np.stack([-1.4-2.4*upper,1.2+1.1*upper,3.3+4.*upper+3.8*wet],-1)
 relief=np.clip(Y-mid,-24,28)
 exposure=4.0+3.8*layers+9.2*salt-15.5*wet-4.6*runoff+3.9*med+3.5*fine-5.8*pores
 recolor=Y[...,None]*.97+.52*chroma+(exposure+.24*relief)[...,None]+cold
 color=np.where(owned[...,None],recolor,Y[...,None]+.60*chroma+[.1,1.2,4.])
 base=Image.fromarray(np.uint8(np.round(np.clip(color,9,231))))
 # Fine tangent surface only; engraved shapes and wing ribs remain geometry.
 H=.0032*med-.0024*pores+.0022*runoff
 dy,dx=np.gradient(H)
 normal=np.dstack([-11*dx,11*dy,np.ones_like(dx)]);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
 norm=Image.fromarray(np.uint8(np.round((normal*.5+.5)*255))).resize((1024,1024),Image.Resampling.LANCZOS)
 rough=np.where(owned,(.88+.022*med+.064*salt-.14*wet-.043*runoff).clip(.64,.98),.89)
 orm=Image.fromarray(np.uint8(np.round(np.stack([np.ones_like(rough),rough,np.zeros_like(rough)],-1)*255))).resize((384,384),Image.Resampling.LANCZOS)
 return base,norm,orm,texels
rawD,rawB=open_glb('source-geometry.glb');SEAT=[0.,-.4998,0.]
def pack(name,g,base,normal,orm):
 p,n,uv,t,reject=g;wet,salt,run,var=palette(p,n)
 shade=.985-.135*wet-.024*run+.017*salt+.014*var
 color=np.uint8(np.round(np.clip(np.c_[shade*.984,shade*.996,shade*1.014,np.ones(len(p))],0,1)*255))
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
 lo,hi=p.min(0).tolist(),p.max(0).tolist()
 pos=[]
 D={'asset':{'version':'2.0','generator':'LonelySail / compact coastal tablet idol'},'scene':0,
 'scenes':[{'nodes':[0,1]}],'nodes':[{'name':'TabletIdolVisual','mesh':0},{'name':'TabletIdolSeat','translation':SEAT,'extras':{'anchor':'native carved plinth underside reference','notAnInstalledCollider':True}}],
 'meshes':[{'name':'Single preserved idol, wings, tablet and carved plinth','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'COLOR_0':3},'indices':4,'material':0}]}],
 'materials':[{'name':'Slate relief with salt wear and dark tide lines','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.92}}],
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
 if normal:D['materials'][0]['normalTexture']={'index':1,'scale':.37}
 if orm:
  D['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':2}
 for im,tag,q in [(base,'Regraded native chisel marks and slate atlas',91),(normal,'Subtle stone pores, not displaced carvings',84),(orm,'Wet dark plinth and dry salt crystals',83)]:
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
def bilinear(im,uv):
 a=np.asarray(im,np.float32);H,W=a.shape[:2]
 xy=uv.clip(0,1)*[W-1,H-1];x,y=xy[...,0],xy[...,1]
 X,Y=np.floor(x).astype(int),np.floor(y).astype(int);dx,dy=(x-X)[...,None],(y-Y)[...,None]
 XX,YY=np.minimum(X+1,W-1),np.minimum(Y+1,H-1)
 return (a[Y,X]*(1-dx)*(1-dy)+a[Y,XX]*dx*(1-dy)+a[YY,X]*(1-dx)*dy+a[YY,XX]*dx*dy)
def desc(p,t):
 C=p[t].mean(1)
 return (C[:,0]>-.160)&(C[:,0]<.151)&(C[:,1]>-.405)&(C[:,1]<-.137)&(C[:,2]>.189)&(C[:,2]<.232)
def atlas(g,base,norm,orm):
 P,N,U,T,reject=g
 V=load(rawD,0,rawB,3);UV=load(rawD,2,rawB,2);F=load(rawD,3,rawB,1).reshape(-1,3)
 source=desc(V,F);cand=desc(P,T);G=F[source]
 W,H=1024,1536
 box=np.array([[-.179,-.093],[.170,-.434]])
 delta=box[1]-box[0];scale=np.array([1008.,1520.])
 def mapxy(p):
  return (p[...,:2]-box[0])/delta*scale+7.5
 def bake(xyz,UV,tri):
  Wpos=mapxy(xyz[tri]);depth=np.full((H,W),-1,'f4');orig=np.zeros((H,W,2),'f4')
  for (a,b,c),g in zip(Wpos,tri):
   x0,y0=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
   x1,y1=np.minimum([W-1,H-1],np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
   if x0>x1 or y0>y1:continue
   e,f=b-a,c-a;d=e[0]*f[1]-e[1]*f[0]
   if abs(d)<1e-10:continue
   y,x=np.ogrid[y0:y1+1,x0:x1+1]
   A=((x-a[0])*f[1]-(y-a[1])*f[0])/d;B=((y-a[1])*e[0]-(x-a[0])*e[1])/d
   ht=xyz[g[0],2]+A*(xyz[g[1],2]-xyz[g[0],2])+B*(xyz[g[2],2]-xyz[g[0],2])
   view=depth[y0:y1+1,x0:x1+1];ok=(A>=-1e-6)&(B>=-1e-6)&(A+B<=1.000001)&(ht>view)
   view[ok]=ht[ok]
   orig[y0:y1+1,x0:x1+1][ok]=UV[g[0]]+A[ok,None]*(UV[g[1]]-UV[g[0]])+B[ok,None]*(UV[g[2]]-UV[g[0]])
  hit=depth>0;idx=distance_transform_edt(~hit,return_distances=False,return_indices=True)
  return orig[idx[0],idx[1]],hit
 uv,hit=bake(V,UV,G)
 prior,chit=bake(P,U,T[cand])
 assert hit.sum()>700000 and source.sum()>18000 and cand.sum()>2950,(hit.sum(),source.sum(),cand.sum())
 # Within a narrow guard around the tile boundary, the EXACT previous
 # candidate UV remains for shade and pore continuity (not a black feather).
 X,Y=np.meshgrid(np.arange(W),np.arange(H))
 band=distance_transform_edt(chit)
 grid=np.stack([(X-7.5)/scale[0],(Y-7.5)/scale[1]],-1)*delta+box[0]
 x,y=grid[...,0],grid[...,1]
 fringe=smooth(12.,52.,band)*smooth(-.393,-.365,y)*(1-smooth(-.174,-.146,y))
 fringe*=smooth(-.159,-.132,x)*(1-smooth(.121,.149,x))
 fringe=fringe[...,None].astype('float32')
 native=Image.open('source-base.jpg').convert('RGB')
 rgb0=bilinear(native,uv);L=rgb0@[.2126,.7152,.0722]
 rgb=bilinear(base,uv)
 # Preserve true source detail from the high-res file. This is a chart
 # repair: no synthetic inscription and no vertex or face movement.
 dif=L-gaussian_filter(L,2.1)
 rgb+=np.clip(dif,-17,18)[...,None]*.40
 fix=Image.fromarray(np.uint8(np.round(((rgb*fringe)+bilinear(base,prior)*(1-fringe)).clip(0,255))))
 # The relief already has real geometry and inherited vertex normals.
 # Keep this patch's tangent normal neutral to avoid rotated old UV grain.
 flat=Image.fromarray(np.uint8(np.round((np.array([128,128,255])*fringe + bilinear(norm,prior)*(1-fringe)).clip(0,255))))
 rm=Image.fromarray(np.uint8(np.round((bilinear(orm,uv)*fringe+bilinear(orm,prior)*(1-fringe)).clip(0,255))))
 tex=[]
 for src,patch in [(base,fix),(norm,flat),(orm,rm)]:
  s=src.size[0];combined=Image.new('RGB',(s*5//3,s))
  combined.paste(src,(0,0)); combined.paste(patch.resize((s*2//3,s),Image.Resampling.LANCZOS),(s,0));tex.append(combined)
 j=T.copy();sel=np.unique(T[cand]);idx=np.arange(len(P));idx[sel]=np.arange(len(P),len(P)+len(sel));j[cand]=idx[T[cand]]
 nu=(mapxy(P[sel])+[1536.5,.5])/[2560.,1536.]
 q=np.concatenate([P,P[sel].copy()]);assert np.array_equal(P[T],q[j])
 oldUV=U.copy();oldUV[:,0]*=.60
 return (q,np.concatenate([N,N[sel].copy()]),np.concatenate([oldUV,nu.astype('f4')]),j,reject), tex, dict(sourceFaces=int(source.sum()),candidateFaces=int(cand.sum()),uniqueChartVertices=len(sel),actualSourceProjectedTexels=int(hit.sum()),baseAtlasWidth=2560,fadeToExactPriorUVAtBoundary=True,coordinatesExact=True)
g=geom('detail');matched=retain_source_normals(g);tex,norm,orm,n=textures(g[0],g[1],g[2],g[3]);g,atlasImages,chart=atlas(g,tex,norm,orm);b=pack('model.glb',g,*atlasImages)
Path('build-proof.json').write_text(json.dumps(dict(sourceSHA=SHA,sourceNormalTransfer=matched,uvTexels=n,frontTabletChart=chart,detail=b),indent=2)+'\n')
