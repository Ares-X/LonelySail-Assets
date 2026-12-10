"""Keep decoded geometry byte-exact while downsizing the three source texture maps."""
import argparse,io,json,struct
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('output',type=Path)
p.add_argument('--size',type=int,choices=(1024,),default=1024)
a=p.parse_args()
b=a.source.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);r=b[n+28:]
assert len(j['buffers'])==1 and not j.get('extensionsRequired') and len(j['images'])==3
iv={im['bufferView']:im for im in j['images']}
pieces=[];at=0
for i,bv in enumerate(j['bufferViews']):
 o=bv.get('byteOffset',0);q=r[o:o+bv['byteLength']]
 if i in iv:
  im=Image.open(io.BytesIO(q)).convert('RGB');im.thumbnail((a.size,a.size),Image.Resampling.LANCZOS)
  tmp=io.BytesIO()
  if iv[i]['name'].lower().startswith('normal'):
   im.save(tmp,'PNG',optimize=True);iv[i]['mimeType']='image/png'
  else:
   im.save(tmp,'JPEG',quality=92,subsampling=0,optimize=True);iv[i]['mimeType']='image/jpeg'
  q=tmp.getvalue()
 pad=(-len(q))%4;bv.update(byteOffset=at,byteLength=len(q));at+=len(q)+pad;pieces.extend((q,b'\0'*pad))
j['buffers'][0]['byteLength']=at
hdr=json.dumps(j,separators=(',',':')).encode();hdr+=b' '*((-len(hdr))%4)
a.output.write_bytes(b'glTF'+struct.pack('<III',2,28+len(hdr)+at,len(hdr))+b'JSON'+hdr+struct.pack('<I',at)+b'BIN\0'+b''.join(pieces))
