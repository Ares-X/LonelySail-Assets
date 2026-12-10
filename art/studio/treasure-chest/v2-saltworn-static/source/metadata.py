"""Lock the acceptance evidence to exact GLB bytes, not an earlier candidate."""
from PIL import Image
from io import BytesIO
from pathlib import Path
import sys,json,struct,hashlib
dst=Path(sys.argv[1]);v=json.loads(Path(sys.argv[2]).read_bytes())
assert v['errors']==[] and v['gl']==0 and v['release']=={'geo':1,'mat':1,'tex':3}
assert all(r['near']['iou']>.983 and r['far']['iou']>.965 for r in v['views'].values())
o={'asset_id':'treasure-chest','version':'v2','static_candidate':True,'no_opening_animation':True,'gltf_up':'+Y','front':'+Z','units':'meters',
  'base_game_commit':'b270e3a6c52b9add60f51040ef9847a43adde294',
  'source':{'file':'art/studio/treasure-chest/v1/model.glb','sha256':'7b245f2896d61262487ce9bb23b07c0dfad89057384fe25694ad2e631f485b2b','bytes':14584108,'triangles':98762},'models':{}}
for slot,n in [('near','model.glb'),('far','lod-2.glb')]:
 a=(dst/n).read_bytes();l=struct.unpack_from('<I',a,12)[0];j=json.loads(a[20:20+l]);raw=a[l+28:]
 q=v['glb']['/'+n];assert len(a)==q['bytes'] and hashlib.sha256(a).hexdigest()==q['sha256']
 t=[]
 for im in j['images']:
  g=j['bufferViews'][im['bufferView']];x=g.get('byteOffset',0)
  t.append({'name':im['name'],'mime':im['mimeType'],'size':Image.open(BytesIO(raw[x:x+g['byteLength']])).size})
 lo=v['aabb'][slot][:3];hi=v['aabb'][slot][3:]
 o['models'][slot]={'file':n,**q,'material_primitives':1,'bounds_m':[lo,hi],'dimensions_xyz_m':[b-a for a,b in zip(lo,hi)],'textures':t}
(dst/'metadata.json').write_text(json.dumps(o,indent=2)+'\n')
(dst/'validation.json').write_text(json.dumps(v,indent=2)+'\n')

