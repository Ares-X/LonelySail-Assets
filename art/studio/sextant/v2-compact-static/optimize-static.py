"""Retains all original static position/normal/UV/index bytes; only map storage changes."""
import hashlib,io,json,struct,sys
from pathlib import Path
import numpy as np
from PIL import Image
src='d884664fca06516c16621aa20d56f9c80a059aa66e892ffee65c8e00035b72a0'
blob=Path('original.glb').read_bytes(); assert hashlib.sha256(blob).hexdigest()==src
l=struct.unpack_from('<I',blob,12)[0];d=json.loads(blob[20:20+l]);raw=blob[28+l:]
def old(a):
 x=a.get('byteOffset',0);return raw[x:x+a['byteLength']]
assert [x['name'] for x in d['images']]==['Normal','Color','ORM']
base,ns,orm=map(int,sys.argv[1:4]) if len(sys.argv)>1 else (2048,1024,512)
sizes=[ns,base,orm]
assert len(d['bufferViews'])==7 and len(d['accessors'])==4 and len(d['meshes'][0]['primitives'])==1
parts=[];stats={'sourceSHA':src,'unchangedGeometryBuffers':[],'images':[]}
ims={x['bufferView']:i for i,x in enumerate(d['images'])}
def resized_channels(x,sz):
 return np.stack([np.asarray(Image.fromarray(x[...,j].astype(np.float32)).resize((sz,sz),Image.Resampling.LANCZOS)) for j in range(x.shape[2])],axis=-1)
def image(i,b):
 f=Image.open(io.BytesIO(b)).convert('RGB')
 x=np.asarray(f,np.float32)/255.;sz=sizes[i]
 if i==0:
  # Normal maps are data, not gamma encoded. Renormalize the downsampled vector.
  x=resized_channels(x*2-1,sz)
  x=x/np.maximum(np.linalg.norm(x,axis=2,keepdims=True),1e-7)
  x=x*.5+.5
 elif i==1:
  lin=np.where(x>.04045,((x+.055)/1.055)**2.4,x/12.92)
  x=np.clip(resized_channels(lin,sz),0,1)
  x=np.where(x>.0031308,1.055*x**(1/2.4)-.055,12.92*x)
 else:x=resized_channels(x,sz)
 im=Image.fromarray(np.round(np.clip(x,0,1)*255).astype('u1'));out=io.BytesIO()
 fmt='PNG' if i==2 else 'JPEG'
 args={'optimize':True} if i==2 else {'quality':93 if i==0 else 91,'optimize':True,'subsampling':0}
 im.save(out,format=fmt,**args);ret=out.getvalue()
 stats['images'].append(dict(name=d['images'][i]['name'],before=list(f.size),after=list(im.size),beforeBytes=len(b),afterBytes=len(ret),format=fmt))
 return ret
buf=bytearray()
for i,v in enumerate(d['bufferViews']):
 b=old(v)
 if i in ims:b=image(ims[i],b)
 else:stats['unchangedGeometryBuffers'].append(dict(bufferView=i,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
 buf.extend(bytes(-len(buf)%4));v.update(byteOffset=len(buf),byteLength=len(b));buf.extend(b)
buf.extend(bytes(-len(buf)%4));d['buffers']=[dict(byteLength=len(buf))]
j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
name=Path(sys.argv[4] if len(sys.argv)>4 else 'model.glb');name.write_bytes(out)
stats.update(triangles=d['accessors'][3]['count']//3,meshes=len(d['meshes']),beforeBytes=len(blob),afterBytes=len(out),candidateSha256=hashlib.sha256(out).hexdigest())
name.with_suffix('.proof.json').write_text(json.dumps(stats,indent=2)+'\n')
print(name,stats['afterBytes'])
