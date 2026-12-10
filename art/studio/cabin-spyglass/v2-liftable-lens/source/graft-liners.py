from pathlib import Path
import copy,hashlib,struct,json,os
P=Path(os.environ['SPYGLASS_OUT'])
def read(p):
 b=p.read_bytes();n,=struct.unpack_from('<I',b,12);j=json.loads(b[20:20+n]);return j,bytearray(b[28+n:])
a,raw=read(P/'spyglass-seat-grafted.glb'); old=bytes(raw)
b,cut=read(P/'fitted-leather-liners.glb')
materials={m['name']:i for i,m in enumerate(a['materials'])}
accessors={}
views={}
def graft(i):
 if i in accessors:return accessors[i]
 x=copy.deepcopy(b['accessors'][i]);v=x['bufferView']
 if v not in views:
  o=copy.deepcopy(b['bufferViews'][v]); off=o.get('byteOffset',0);length=o['byteLength']
  raw.extend(bytes((-len(raw))%4));o['byteOffset']=len(raw);raw.extend(cut[off:off+length])
  views[v]=len(a['bufferViews']);a['bufferViews'].append(o)
 x['bufferView']=views[v];u=len(a['accessors']);a['accessors'].append(x);accessors[i]=u;return u
cradle=a['meshes'][0]
assert cradle['name']=='Spyglass_Cradle' and len(b['meshes'])==2
for child in b['meshes']:
 for primitive in child['primitives']:
  p=copy.deepcopy(primitive)
  p['indices']=graft(p['indices']);p['material']=materials[b['materials'][p['material']]['name']]
  p['attributes']={key:graft(i) for key,i in p['attributes'].items()}
  assert 'targets' not in p
  cradle['primitives'].append(p)
a['buffers'][0]['byteLength']=len(raw);raw+=bytes((-len(raw))%4)
assert raw[:len(old)]==old
s=json.dumps(a,separators=(',',':')).encode();s+=b' '*((-len(s))%4)
out=struct.pack('<5I',0x46546c67,2,28+len(s)+len(raw),len(s),0x4e4f534a)+s+struct.pack('<2I',len(raw),0x004e4942)+raw
(P/'spyglass-seat-fitted.glb').write_bytes(out);print(hashlib.sha256(out).hexdigest())
