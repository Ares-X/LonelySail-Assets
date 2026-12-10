"""Keep exact geometry/animation/normal maps, re-encode original-type Color/ORM as high-quality 4:4:4 JPEG."""
import argparse, io, json, struct
from pathlib import Path
from PIL import Image

def compact(source, output):
 b=source.read_bytes()
 assert b[:8]==b'glTF\x02\0\0\0'
 jl=int.from_bytes(b[12:16],'little')
 doc=json.loads(b[20:20+jl]);raw=b[28+jl:]
 assert len(doc['buffers'])==1 and not doc['buffers'][0].get('uri')
 assert not doc.get('extensionsRequired')
 views={x['bufferView']:x for x in doc['images']}
 chunks=[]; offset=0; report={}
 for i,v in enumerate(doc['bufferViews']):
  assert v['buffer']==0 and not v.get('extensions')
  start=v.get('byteOffset',0)
  old=raw[start:start+v['byteLength']]
  data=old
  im=views.get(i)
  if im and im.get('name') in ('Color','ORM'):
   image=Image.open(io.BytesIO(old))
   if 'A' in image.getbands(): assert image.getchannel('A').getextrema()==(255,255)
   image=image.convert('RGB')
   stream=io.BytesIO()
   image.save(stream,'JPEG',quality=93 if im['name']=='Color' else 95,subsampling=0,optimize=True)
   data=stream.getvalue();im['mimeType']='image/jpeg'
   report[im['name']]=[len(old),len(data)]
  v.update(byteOffset=offset,byteLength=len(data))
  pad=(-len(data))%4;chunks.extend((data,b'\0'*pad));offset+=len(data)+pad
 assert set(report)=={'Color','ORM'}
 doc['buffers'][0]['byteLength']=offset
 s=json.dumps(doc,separators=(',',':')).encode();s+=b' '*((-len(s))%4)
 out=b'glTF'+struct.pack('<III',2,28+len(s)+offset,len(s))+b'JSON'+s+struct.pack('<I',offset)+b'BIN\0'+b''.join(chunks)
 output.write_bytes(out)
 print(json.dumps({'fromBytes':len(b),'toBytes':len(out),'textureBytes':report}))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('runtime_blender_glb',type=Path)
 p.add_argument('optimized_glb',type=Path)
 q=p.parse_args();assert q.runtime_blender_glb.resolve()!=q.optimized_glb.resolve()
 compact(q.runtime_blender_glb,q.optimized_glb)

