"""Record exact final GLB statistics after browser and animation checks pass."""
import hashlib, io, json, struct, sys
from pathlib import Path
from PIL import Image
directory=Path(sys.argv[1])
verified_path=Path(sys.argv[2])
verification=json.loads(verified_path.read_bytes())
assert not verification['errors'] and verification['rendererErrors']==0
assert len(verification['compare'])==3
assert all(s['near']['iou']>.955 and s['low']['iou']>.925 for s in verification['compare'].values())
assert verification['independent']['uniqueBones'] and verification['independent']['bAliveAfterAReleased']
out={'base_game_commit':'b270e3a6c52b9add60f51040ef9847a43adde294','asset_id':'deep-sea-fish','version':'v2','candidate_only':True,
     'original_input':{'path':'art/studio/deep-sea-fish/v1/model.glb','sha256':'aeb919dab6b6f11b9906e28c01911bce93200b85393c1410cd6b848ffe9ac99f','triangles':1955296,'bytes':23834188},'gltf_up':'+Y','forward':'+Z','units':'meters','models':{}}
for level,name,target,motion in [('near','model.glb',24000,'nearMotion'),('low','lod-2.glb',7000,'lowMotion')]:
 fish=verification[motion]
 assert fish['boundsFinite'] and fish['headDrift']<1e-5 and .04<fish['tailDelta']<.21
 assert .008<fish['finDelta']<.04 and .62<fish['minEdgeStretch'] and fish['maxEdgeStretch']<1.38
 assert fish['maxSeamGap']<1e-6 and fish['seamPairs']>0
 b=(directory/name).read_bytes()
 n=struct.unpack_from('<I',b,12)[0]
 j=json.loads(b[20:n+20]);data=b[n+28:];mesh,=j['meshes'];prim,=mesh['primitives'];p=j['accessors'][prim['attributes']['POSITION']]
 assert j['accessors'][prim['indices']]['count']==target*3
 assert not j.get('extensionsRequired')
 images=[]
 for im in j['images']:
  v=j['bufferViews'][im['bufferView']];a=v.get('byteOffset',0);c=data[a:a+v['byteLength']]
  images.append({'name':im['name'],'format':im['mimeType'],'resolution':Image.open(io.BytesIO(c)).size})
 out['models'][level]={'file':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
     'triangles':target,'vertices':p['count'],'material_primitives':1,'textures':images,
     'size_xyz_m':[h-l for h,l in zip(p['max'],p['min'])],'skin_bones':len(j['skins'][0]['joints']),
     'animation':['Swim'],'duration_seconds':2}
 if level=='near':out['jpeg_repacked']=all(im['format']=='image/jpeg' for im in images if im['name'] in ('Color','ORM'))
(directory/'metadata.json').write_text(json.dumps(out,indent=2)+'\n')
(directory/'validation.json').write_text(json.dumps(verification,indent=2)+'\n')

