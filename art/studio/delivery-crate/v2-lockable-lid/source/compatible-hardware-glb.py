"""Give the untextured opaque iron its white vertex multiplier and metric UVs.
This picks the existing colourUv variant without touching shaders or embedded maps.
"""
from pathlib import Path
from struct import unpack_from,pack,pack_into
import sys,json,array
source,target=map(Path,sys.argv[1:])
b=source.read_bytes();n=unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);data=bytearray(b[28+n:])
materials={'Weathered low-gloss forged iron','Blackened retaining pin'}
picked=0
def append(payload,arity,count):
 at=len(data);assert at%4==0
 data.extend(payload)
 view=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=at,byteLength=len(payload),target=34962))
 acc=len(j['accessors']);j['accessors'].append(dict(bufferView=view,componentType=5126,count=count,type=f'VEC{arity}'))
 return acc
for m in j['meshes']:
 for p in m['primitives']:
  if j['materials'][p['material']]['name']not in materials:continue
  attrs=p['attributes'];assert 'COLOR_0' not in attrs
  pos=j['accessors'][attrs['POSITION']]
  v=j['bufferViews'][pos['bufferView']]
  assert pos['type']=='VEC3'and pos['componentType']==5126 and v.get('byteStride',12)==12
  count=pos['count'];start=v.get('byteOffset',0)+pos.get('byteOffset',0)
  xyz=[unpack_from('<3f',data,start+12*i) for i in range(count)]
  attrs['COLOR_0']=append(pack('<3f',1,1,1)*count,3,count)
  if 'TEXCOORD_0'not in attrs:
   attrs['TEXCOORD_0']=append(b''.join(pack('<2f',x,y)for x,y,z in xyz),2,count)
  picked+=1
assert picked>20
j['buffers'][0]['byteLength']=len(data)
d=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode('utf-8');d+=b' '*(-len(d)%4)
target.write_bytes(pack('<4sIIII',b'glTF',2,28+len(d)+len(data),len(d),0x4e4f534a)+d+pack('<II',len(data),0x004e4942)+data)
print('WebGPU COLOR_0/UV',picked)
