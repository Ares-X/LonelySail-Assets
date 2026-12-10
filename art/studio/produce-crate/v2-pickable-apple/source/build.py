"""Extract only an already welded top apple, preserving byte-identical vertex/texture streams."""
import json,struct,copy,hashlib,sys
from pathlib import Path
D=Path(__file__).parent
source,destination=map(Path,sys.argv[1:])
assert hashlib.sha256(source.read_bytes()).hexdigest()=='7e687d439d983855039a85d9ac88675d63735ee1c3e5c050aab2bfd6432c8875', 'Wrong stock GLB'
def read(name):
 b=Path(name).read_bytes();mg,ver,total,n,jt=struct.unpack_from('<5I',b);assert (mg,ver,total,jt)==(0x46546c67,2,len(b),0x4e4f534a)
 return json.loads(b[20:20+n]),bytearray(b[28+n:])
def acc(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
 f={5123:'H',5126:'f'}[a['componentType']]
 f='<'+f*{'SCALAR':1,'VEC3':3}[a['type']]
 off=v.get('byteOffset',0)+a.get('byteOffset',0);s=v.get('byteStride',struct.calcsize(f))
 return [struct.unpack_from(f,b,off+i*s)for i in range(a['count'])]
def tri(j,b,p):
 q=[x[0]for x in acc(j,b,p['indices'])]
 return [tuple(q[i:i+3])for i in range(0,len(q),3)]
j,b=read(source);before=bytes(b)
p=j['meshes'][0]['primitives'][0]
alltri=tri(j,b,p)
selected=set(json.loads((D/'apple-triangles.json').read_text()))
assert len(selected)==50 and min(selected)>=0 and max(selected)<len(alltri)
rest=[t for i,t in enumerate(alltri) if i not in selected]
pick=[t for i,t in enumerate(alltri) if i in selected]
assert len(rest)==1886 and len(pick)==50
idx=j['accessors'][p['indices']];view=j['bufferViews'][idx['bufferView']];off=view.get('byteOffset',0)+idx.get('byteOffset',0)
stream=[i for t in [*rest,*pick] for i in t]
struct.pack_into('<'+'H'*len(stream),b,off,*stream)
assert b[:off]==before[:off] and b[off+2*len(stream):]==before[off+2*len(stream):]
p2=copy.deepcopy(p);p2['indices']=len(j['accessors'])
j['accessors'].append({**idx,'count':len(pick)*3,'byteOffset':idx.get('byteOffset',0)+len(rest)*6})
idx['count']=len(rest)*3
j['meshes'][0]['name']='ProduceCrate_OtherFruitAndBoards'
j['meshes'].append({'name':'ProduceCrate_TopApple','primitives':[p2]})
j['nodes'][0]['name']='ProduceCrate_OtherFruitAndBoards'
j['nodes'][1]['children'].append(len(j['nodes']))
j['nodes'].append({**j['nodes'][0],'name':'ProduceCrate_TopApple','mesh':1})
s=json.dumps(j,separators=(',',':')).encode();s+=b' '*((-len(s))%4)
out=struct.pack('<5I',0x46546c67,2,28+len(s)+len(b),len(s),0x4e4f534a)+s+struct.pack('<2I',len(b),0x004e4942)+b
destination.write_bytes(out)
print('Byte-preserved textures and all original vertex streams, separate 1886 / 50 indexed triangles:',hashlib.sha256(out).hexdigest())
