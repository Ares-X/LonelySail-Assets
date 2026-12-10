import io,json,struct,sys
from pathlib import Path
from PIL import Image
source,dest=map(Path,sys.argv[1:])
b=source.read_bytes();n,kind=struct.unpack_from('<II',b,12);assert kind==0x4e4f534a
j=json.loads(b[20:20+n]);bl,tag=struct.unpack_from('<II',b,20+n);assert tag==0x004e4942
data=bytearray(b[28+n:28+n+bl])
attr=j['meshes'][0]['primitives'][0]['attributes']
a=j['accessors'][attr['COLOR_0']]; v=j['bufferViews'][a['bufferView']]
assert a['type']=='VEC4' and a['componentType']==5121 and a['normalized'] and v['byteStride']==4
start=v.get('byteOffset',0)+a.get('byteOffset',0)
assert set(data[start+3:start+4*a['count']:4])=={255}
# Same interleaved stream and stride, but the original opaque alpha is not a shader input.
attr['COLOR_0']=len(j['accessors']); j['accessors'].append(dict(a,type='VEC3'))
m,=j['materials']; assert m['doubleSided'] and 'normalTexture' not in m and 'occlusionTexture' not in m
def tex(rgb,label):
 f=io.BytesIO();Image.new('RGB',(2,2),rgb).save(f,format='PNG')
 raw=f.getvalue();data.extend(b'\0'*(-len(data)%4))
 off=len(data);data.extend(raw)
 v=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(raw)})
 i=len(j['images']);j['images'].append({'name':label,'bufferView':v,'mimeType':'image/png'})
 t=len(j['textures']);j['textures'].append({'source':i})
 return t
m['occlusionTexture']={'index':tex((255,255,255),'Neutral occlusion')}
m['normalTexture']={'index':tex((128,128,255),'Neutral tangent-space normal'),'scale':0}
m.setdefault('extensions',{})['KHR_materials_ior']={'ior':1.5}
j.setdefault('extensionsUsed',[]).append('KHR_materials_ior')
data.extend(b'\0'*(-len(data)%4));j['buffers'][0]['byteLength']=len(data)
h=json.dumps(j,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
dest.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(h)+len(data),len(h),0x4e4f534a)+h+struct.pack('<II',len(data),0x004e4942)+data)
