"""Create metadata.json and validation.json from final GLB files and passing browser evidence."""
import hashlib, io, json, struct, sys
from pathlib import Path
from PIL import Image
asset=Path(sys.argv[1]);report=json.loads(Path(sys.argv[2]).read_bytes())
assert report['errors']==[] and report['renderError']==0 and report['shadowPixels']>100
assert report['lifecycle']=={'preAborted':True,'midFetchAborted':True,'geometryReleased':1,'texturesReleased':3,'materialReleased':1,'objectDetached':True}
assert all(report['independent'].values())
assert len(report['manualMotion'])==8
for d in [report['nearMotion'],report['farMotion'],*report['manualMotion']]:
 assert d['finite'] and d['seamGap']<1e-5 and d['minEdge']>.62 and d['maxEdge']<1.38
result={'asset_id':'humpback-whale','version':'v2','candidate_only':True,'base_game_commit':'b270e3a6c52b9add60f51040ef9847a43adde294',
 'input':{'path':'art/studio/humpback-whale/v1/model.glb','sha256':'aa9b27eb682fbe79ef44c92007e4a514c6c86afa7c773eaa54fa9fa89d6a9266','triangles':18960,'bytes':7986108},
 'gltf_up':'+Y','forward':'+Z','units':'meters','rest_pose':'source surfacing arch, not a validated straight-cruise waterline','models':{}}
for key,name,expected in [('near','model.glb',18960),('far','lod-2.glb',4999)]:
 b=(asset/name).read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);raw=b[n+28:]
 prim=j['meshes'][0]['primitives'][0];p=j['accessors'][prim['attributes']['POSITION']];count=j['accessors'][prim['indices']]['count']//3
 assert count==expected and not j.get('extensionsRequired') and len(j['skins'][0]['joints'])==7
 images=[]
 for im in j['images']:
  v=j['bufferViews'][im['bufferView']];a=v.get('byteOffset',0)
  img=Image.open(io.BytesIO(raw[a:a+v['byteLength']]))
  images.append({'name':im['name'],'format':im['mimeType'],'resolution':img.size})
 result['models'][key]={'file':name,'primitives':1,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'triangles':count,'vertices':p['count'],
  'min_xyz_m':p['min'],'max_xyz_m':p['max'],'images':images,'animation':'Swim','duration_seconds':5.7,'joints':7}
(asset/'metadata.json').write_text(json.dumps(result,indent=2)+'\n')
(asset/'validation.json').write_text(json.dumps(report,indent=2)+'\n')

