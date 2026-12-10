"""Resize exact studio humpback textures; geometry + UV buffers byte-preserved."""
import argparse, hashlib, io, json, struct
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser()
p.add_argument('source',type=Path)
p.add_argument('out',type=Path)
p.add_argument('--lod',choices=('near','far'),required=True)
a=p.parse_args()
b=a.source.read_bytes()
assert hashlib.sha256(b).hexdigest()=='aa9b27eb682fbe79ef44c92007e4a514c6c86afa7c773eaa54fa9fa89d6a9266'
n=struct.unpack_from('<I',b,12)[0]
j=json.loads(b[20:20+n]); raw=b[n+28:]
assert len(j['buffers'])==1 and not j['buffers'][0].get('uri') and not j.get('extensionsRequired')
assert not j.get('animations') and not j.get('skins')
replacements={'Color':(1536,94),'Normal':(1024,96),'ORM':(1024,None)} if a.lod=='near' else {'Color':(768,92),'Normal':(512,95),'ORM':(512,None)}
ims={x['bufferView']:x for x in j['images']}
buf=[];off=0; rec={}
for idx,v in enumerate(j['bufferViews']):
 start=v.get('byteOffset',0);old=raw[start:start+v['byteLength']];cur=old
 if idx in ims:
  ime=ims[idx];name=ime['name'];dim,q=replacements[name]
  im=Image.open(io.BytesIO(old))
  new=im.convert('RGB');new.thumbnail((dim,dim),Image.Resampling.LANCZOS)
  output=io.BytesIO()
  if q is None: new.save(output,format='PNG',optimize=True);ime['mimeType']='image/png'
  else: new.save(output,format='JPEG',quality=q,subsampling=0,optimize=True);ime['mimeType']='image/jpeg'
  cur=output.getvalue()
  rec[name]={'from':im.size,'to':new.size,'bytes':len(cur),'image':ime['mimeType']}
 v['byteLength']=len(cur);v['byteOffset']=off;pad=(-len(cur))%4
 buf.extend((cur,b'\0'*pad));off+=len(cur)+pad
j['buffers'][0]['byteLength']=off
jsonb=json.dumps(j,separators=(',',':')).encode();jsonb+=b' '*((-len(jsonb))%4)
a.out.write_bytes(b'glTF'+struct.pack('<III',2,28+len(jsonb)+off,len(jsonb))+b'JSON'+jsonb+struct.pack('<I',off)+b'BIN\0'+b''.join(buf))
print(json.dumps(rec,sort_keys=True))

