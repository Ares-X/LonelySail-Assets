import json,struct,sys
from pathlib import Path
p,out=map(Path,sys.argv[1:])
b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);tail=b[20+n:]
assert len(j['meshes'])==len(j['materials'])==len(j['skins'])==1
for prim in j['meshes'][0]['primitives']:
 assert 'TANGENT'in prim['attributes']
 prim['attributes'].pop('TANGENT')
j['materials'][0].setdefault('extensions',{})['KHR_materials_ior']={'ior':1.5}
if 'KHR_materials_ior'not in j.setdefault('extensionsUsed',[]):j['extensionsUsed'].append('KHR_materials_ior')
d=json.dumps(j,separators=(',',':')).encode();d+=b' '*(-len(d)%4)
out.write_bytes(struct.pack('<4sIIII',b'glTF',2,20+len(d)+len(tail),len(d),0x4e4f534a)+d+tail)
