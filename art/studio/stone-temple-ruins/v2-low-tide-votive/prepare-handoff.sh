#!/usr/bin/env bash
set -euo pipefail
p=handoff/art/studio/stone-temple-ruins/v2-low-tide-votive
mkdir -p "$p"
copy=(README.md build.py decimate.py decode-source.cjs geometry-lib.py geometry-check.py portal-photo-check.py preview-temple.mjs qualify-temple.cjs rebuild.sh prepare-handoff.sh identity-proof.json build-proof.json geometry-proof.json runtime-proof.json portal-photo-proof.json model.glb)
cp "${copy[@]}" "$p/"
font=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
pair(){
 local left="$1" right="$2" frame="$3" titleL="$4" titleR="$5" file="$6"
 magick "$left" -crop "$frame" +repage -resize 725x -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleL" "$p/_left.miff"
 magick "$right" -crop "$frame" +repage -resize 725x -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleR" "$p/_right.miff"
 magick "$p/_left.miff" "$p/_right.miff" +append -define webp:method=6 -quality 87 "$p/$file"
 rm "$p/_left.miff" "$p/_right.miff"
}
pair original-neutral.png detail-neutral.png 766x715+43+62 'ORIGINAL V1 / SAME CAMERA' 'LOW TIDE VOTIVE V2 / SAME CAMERA' preview-ab.webp
pair original-entry.png detail-entry.png 754x652+82+111 'ORIGINAL V1 / BACKED RECESS' 'V2 / SAME BACKED RECESS' preview-portal-ab.webp
pair original-fog.png detail-fog.png 749x584+62+158 'ORIGINAL V1 / TEMPORARY SHORE' 'V2 / SAME TEMPORARY SHORE' preview-fog-ab.webp
magick detail-neutral.png -crop 766x715+43+62 +repage -resize 850x -define webp:method=6 -quality 92 "$p/preview.webp"
python - <<'PY'
from pathlib import Path
import json
p=Path('handoff/art/studio/stone-temple-ruins/v2-low-tide-votive')
d=json.load(open('build-proof.json'))['detail']
core=dict(triangles=d['triangles'],faces=d['triangles'],vertices=d['vertices'],sha256=d['sha256'],bytes=d['bytes'],
 textured=True,primitives=1,uv_layers=1,armatures=0,actions=0,
 maps=['base','normal','rough'],images=[dict(name='Stone and original vine colors',width=2048,height=1024,format='JPEG'),dict(name='Native stone joints and relief',width=2048,height=1024,format='JPEG'),dict(name='Tide-dark feet and damp sun-worn copings',width=1024,height=512,format='JPEG')],
 gltf='standard +Y-up local meters, no required external decoder',visualOnly=True,
 notes='Static compact roofed recess; fixed backing, existing stairs, no route/collision, no official geographical role.')
(p/'metadata.json').write_text(json.dumps(core,ensure_ascii=False,indent=2)+'\n')
c=dict(id='stone-temple-ruins',version='v2-low-tide-votive',title='石庙废墟 · 低潮小龛',category='structures',status='待审核',publish=False,
 description='独立有顶藤蔓石庙，真实向外的背墙凹龛，无贯通路线；非其他现有遗址替换。',model='art/studio/stone-temple-ruins/v2-low-tide-votive/model.glb',
 images=[dict(file=f'art/studio/stone-temple-ruins/v2-low-tide-votive/{f}',label=n,kind='preview')for f,n in [
 ('preview.webp','独立同模型渲染'),('preview-ab.webp','原版/新版本同机位'),('preview-portal-ab.webp','原门龛背墙与浮雕'),('preview-fog-ab.webp','同一退潮工装和海雾')]])
Path('handoff/catalog-entry.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
PY
