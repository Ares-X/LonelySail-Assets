"""Bake subtle salt scatter and worn grain using the exact v1 mesh UV atlas."""
import argparse, hashlib, io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

def get(i,typ):
 a=j['accessors'][i];bv=j['bufferViews'][a['bufferView']]
 n={'VEC2':2,'VEC3':3,'SCALAR':1}[a['type']]
 return np.frombuffer(raw,typ,a['count']*n,bv.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)

def basis(dim):
 """World positions/normals at UV texels; leaves original pixels unchanged away from islands."""
 result=np.zeros((dim,dim,5),np.float32)
 count=0
 for ids in faces:
  xy=uv[ids]*dim-.5
  x0,y0=np.maximum(np.floor(xy.min(axis=0)),0).astype(np.int32)
  x1,y1=np.minimum(np.ceil(xy.max(axis=0))+1,dim).astype(np.int32)
  if x1<=x0 or y1<=y0:continue
  a,b,c=xy
  den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(den)<1e-8:continue
  y,x=np.ogrid[y0:y1,x0:x1]
  A=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
  B=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
  C=1-A-B
  inside=(A>=-1e-6)&(B>=-1e-6)&(C>=-1e-6)
  if not np.any(inside):continue
  w=np.stack((A[inside],B[inside],C[inside]),axis=1)
  r=result[y0:y1,x0:x1]
  r[inside,:3]=w@positions[ids];r[inside,3]=w@normals[ids,1];r[inside,4]=1
  count+=int(np.count_nonzero(inside))
 natural=result[:,:,4]>0
 d,where=distance_transform_edt(~natural,return_indices=True)
 rim=(~natural)&(d<=3.75)
 result[rim]=result[where[0][rim],where[1][rim]]
 coverage=np.where(natural,1.,np.clip((4.75-d)/3.75,0,1)).astype(np.float32)
 return result[:,:,:4],coverage,int(natural.sum()),count

def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1)
 return t*t*(3-2*t)

def masks(geo):
 x,y,z,ny=np.moveaxis(geo,-1,0)
 # Body-bottom salt evaporation, quieter crown bled by spray, drier recesses.
 slow=.48+.19*np.sin(11.1*z+9.3*x)+.16*np.sin(28*z-19*y)+.12*np.cos(34*x+18*z)
 granular=.53+.18*np.sin(131*x+77*y+53*z)+.16*np.cos(219*z-89*x+31*y)+.12*np.sin(327*z+211*x-184*y)
 foot=(1-smooth(-.272,-.108,y))*(.30+.70*smooth(.34,.8,slow))*(.25+.75*smooth(.30,.78,granular))
 rim=np.exp(-((y-.061)/.034)**2)*smooth(.50,.78,slow)*smooth(.52,.80,granular)
 crown=smooth(.62,.96,ny)*smooth(.3,.71,slow)*smooth(.36,.79,granular)*smooth(.135,.29,y)
 darkHollow=(1-smooth(-.8,-.10,ny))*smooth(.29,.66,slow)
 return np.clip(.82*foot+.36*rim+.45*crown,0,1),np.clip(darkHollow,0,1)

p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('output',type=Path)
p.add_argument('--lod',choices=('near','far'),required=True);a=p.parse_args()
b=a.source.read_bytes()
assert hashlib.sha256(b).hexdigest()=='7b245f2896d61262487ce9bb23b07c0dfad89057384fe25694ad2e631f485b2b'
n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:n+20]);raw=b[n+28:]
assert len(j['buffers'])==1 and not j.get('extensionsRequired')
positions=get(0,'<f4');normals=get(1,'<f4');uv=get(2,'<f4');faces=get(3,'<u4').reshape(-1,3)
assert len(faces)==98762
views={i['name']:i for i in j['images']}
def image(name):
 t=j['bufferViews'][views[name]['bufferView']];o=t.get('byteOffset',0)
 return Image.open(io.BytesIO(raw[o:o+t['byteLength']])).convert('RGB')
dims=(1536,1024,1024) if a.lod=='near' else (768,512,512)
csize,nsize,osize=dims
field,cov,visible,assignments=basis(csize)
s,h=masks(field)
origCol=image('Color')
color=np.asarray(origCol.resize((csize,csize),Image.Resampling.LANCZOS),np.float32)/255
R,G,B=np.moveaxis(color,-1,0)
wood=smooth(.025,.095,R-G)*smooth(.019,.112,R-B)
luma=.2126*R+.7152*G+.0722*B
neutral=np.stack((luma*1.05,luma*.99,luma*.94),axis=-1)
weak=np.minimum(.16,.12*wood+.035)*(1-.36*s)
muted=color*(1-weak[...,None])+neutral*weak[...,None]
# A subtle ivory-gray residue, never a global pale wash; keep source rivets and brown grain.
deposit=np.array([.64,.63,.581],np.float32)
salter=(.121+.049*(1-wood))*s
warm=np.stack((.011*(1-wood)*s,.006*(1-wood)*s,.004*(1-wood)*s),axis=-1)
pat=(muted*(1-salter[...,None])+deposit*salter[...,None]+warm)*(1-(.045*h)[...,None])
color=np.uint8(np.clip(np.rint((color+(pat-color)*cov[...,None])*255),0,255))
orm=np.asarray(image('ORM').resize((osize,osize),Image.Resampling.LANCZOS),np.float32)/255
def shrink(q):
 im=Image.fromarray(q.astype(np.float32))
 return np.asarray(im.resize((osize,osize),Image.Resampling.BILINEAR),np.float32)
ss,bb,woodLo=(shrink(q)for q in (s*cov,h*cov,wood*cov))
orm[:,:,1]=np.clip(orm[:,:,1]+.10*ss-.023*bb,0,1)
orm[:,:,2]=np.clip(orm[:,:,2]*(1-.16*woodLo),0,1)
normal=image('Normal').resize((nsize,nsize),Image.Resampling.LANCZOS)
pics={'Color':(Image.fromarray(color),94),'Normal':(normal,97),'ORM':(Image.fromarray(np.uint8(np.rint(orm*255))),None)}
chunks=[];oi=0;meta={}
byView={v['bufferView']:v for v in j['images']}
for i,v in enumerate(j['bufferViews']):
 o=v.get('byteOffset',0);out=raw[o:o+v['byteLength']]
 if i in byView:
  im=byView[i];pic,q=pics[im['name']];ioo=io.BytesIO()
  if q:
   pic.save(ioo,'JPEG',quality=q,subsampling=0,optimize=True);im['mimeType']='image/jpeg'
  else:
   pic.save(ioo,'PNG',optimize=True);im['mimeType']='image/png'
  out=ioo.getvalue();meta[im['name']]={'size':pic.size,'bytes':len(out),'mime':im['mimeType']}
 pad=(-len(out))%4;v.update(byteOffset=oi,byteLength=len(out));oi+=len(out)+pad;chunks.extend((out,b'\0'*pad))
j['buffers'][0]['byteLength']=oi
hdr=json.dumps(j,separators=(',',':')).encode();hdr+=b' '*((-len(hdr))%4)
a.output.write_bytes(b'glTF'+struct.pack('<III',2,28+len(hdr)+oi,len(hdr))+b'JSON'+hdr+struct.pack('<I',oi)+b'BIN\0'+b''.join(chunks))
print(json.dumps({'maps':meta,'coveredTexels':visible,'triangleTexelAssignments':assignments,'outputBytes':a.output.stat().st_size},sort_keys=True))

