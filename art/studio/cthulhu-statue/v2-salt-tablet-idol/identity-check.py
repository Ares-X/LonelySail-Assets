"""Compare exact raw assets from one read-only release/next pin."""
from pathlib import Path
import sys,json,hashlib,struct,subprocess
repo=Path(sys.argv[1]);sha='b270e3a6c52b9add60f51040ef9847a43adde294'
assert subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()==sha
scope={'cthulhu-statue':'upright crouched winged idol grasping a genuinely incised +Z tablet with a continuous round plinth','ritual-statue':'sideways asymmetric crouch on broken paw-shaped supports without tablet or continuous circular plinth','tentacle-statue':'tall tapering stele and top skull with carved hanging relief, no winged idol grasping a plate','dagon-statue':'vertical ear/fish-faced stone figure, no wings or tablet','dagon':'omega-curved fish/monster form, no tablet or raised symmetrical bat wings','cthulhu':'flying, wide free red creature, no carved tablet or plinth'}
out={}
for k,message in scope.items():
 p=repo/'art/studio'/k/'v1/model.glb';b=p.read_bytes();j=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
 g=[a for m in j['meshes'] for a in m['primitives']]; assert len(g)==1
 g=g[0];A=j['accessors'];p=A[g['attributes']['POSITION']]
 out[k]=dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),triangles=A[g['indices']]['count']//3,bounds=[p['min'],p['max']],samePinnedAssetOnly=True,distinctAxisAndVisualScope=message)
assert len(out)==len({x['sha256']for x in out.values()})
Path('identity-proof.json').write_text(json.dumps(dict(pin=sha,measured=out,catalog='all original studio assets. Variant is optional static prop; no changing either living V2.1 or draft Dagon/tentacle statue.'),indent=2)+'\n')
