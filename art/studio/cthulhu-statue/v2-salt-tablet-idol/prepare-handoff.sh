#!/usr/bin/env bash
set -euo pipefail
p=handoff/art/studio/cthulhu-statue/v2-salt-tablet-idol
mkdir -p "$p"
copy=(README.md build.py decimate.py decode-source.cjs geometry-lib.py geometry-check.py identity-check.py preview-tablet.mjs qualify-tablet.cjs rebuild.sh prepare-handoff.sh identity-proof.json build-proof.json geometry-proof.json runtime-proof.json rebuild-byte-proof.txt model.glb)
cp "${copy[@]}" "$p/"
font=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
pair(){
 local left="$1" right="$2" frame="$3" titleL="$4" titleR="$5" file="$6"
 magick "$left" -crop "$frame" +repage -resize 690x -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 16 -fill '#edf1f1' -annotate +0+10 "$titleL" "$p/_left.miff"
 magick "$right" -crop "$frame" +repage -resize 690x -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 16 -fill '#edf1f1' -annotate +0+10 "$titleR" "$p/_right.miff"
 magick "$p/_left.miff" "$p/_right.miff" +append -define webp:method=6 -quality 88 "$p/$file"
 rm "$p/_left.miff" "$p/_right.miff"
}
pair original-neutral.png detail-neutral.png 638x738+189+42 'ORIGINAL V1 / SAME CAMERA' 'SALT TABLET IDOL V2 / SAME CAMERA' preview-ab.webp
pair original-detail.png detail-detail.png 813x742+56+35 'ORIGINAL V1 / NATIVE TABLET' 'V2 / SAME INCISIONS AND CAMERA' preview-tablet-ab.webp
pair original-fog.png detail-fog.png 802x714+70+56 'ORIGINAL V1 / MOCK LOW TIDE' 'V2 / SAME MOCK LOW TIDE' preview-fog-ab.webp
magick detail-neutral.png -crop 638x738+189+42 +repage -resize 750x -define webp:method=6 -quality 93 "$p/preview.webp"
python - <<'PY'
from pathlib import Path
import json
slug='cthulhu-statue';version='v2-salt-tablet-idol';p=Path('handoff/art/studio')/slug/version
d=json.load(open('build-proof.json'))['detail']
core=dict(triangles=d['triangles'],faces=d['triangles'],vertices=d['vertices'],sha256=d['sha256'],bytes=d['bytes'],
 textured=True,primitives=1,uv_layers=1,armatures=0,actions=0,maps=['base','normal','rough'],
 images=[dict(name='Slate and native tablet',width=2560,height=1536,format='JPEG'),dict(name='Fine stone pore only',width=1706,height=1024,format='JPEG'),dict(name='Wet at low tide; dry statue',width=640,height=384,format='JPEG')],
 gltf='standard +Y-up local meters, stone tablet forward +Z, no required external decoder',visualOnly=True,
 notes='Static carved tablet and oval plinth prop. A nominal 1m node; no installation or collision advertised.')
(p/'metadata.json').write_text(json.dumps(core,ensure_ascii=False,indent=2)+'\n')
c=dict(id=slug,version=version,title='小克苏鲁雕像 · 潮痕石碑',category='props',status='待审核',publish=False,
 description='保留原石板凹刻、翼脊和环雕底座的轻量独立版；不是活动克苏鲁或触须柱，未接入游戏。',
 model=f'art/studio/{slug}/{version}/model.glb',
 images=[dict(file=f'art/studio/{slug}/{version}/{f}',label=n,kind='preview')for f,n in [
 ('preview.webp','独立同模型渲染'),('preview-ab.webp','原版/新版本同机位'),('preview-tablet-ab.webp','同一原刻石碑特写'),('preview-fog-ab.webp','同一海雾、地台工装')]])
Path('handoff/catalog-entry.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
PY
