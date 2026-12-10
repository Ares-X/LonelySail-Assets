#!/usr/bin/env bash
set -euo pipefail
p=handoff/art/studio/stone-wood-dock/v2-brine-pile-landing
mkdir -p "$p"
copy=(README.md build.py decimate.py decode-source.cjs geometry-lib.py surface-audit.py geometry-check.py seam-proof.py placeholder-proof.py preview-dock.mjs qualify-dock.cjs rebuild.sh prepare-handoff.sh placement-contract.json build-proof.json source-audit.json geometry-proof.json runtime-proof.json seam-proof.json placeholder-proof.json model.glb)
cp "${copy[@]}" "$p/"
font=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
pair(){
 local left="$1" right="$2" frame="$3" titleL="$4" titleR="$5" file="$6"
 magick "$left" -crop "$frame" +repage -resize 725x -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleL" "$p/_left.miff"
 magick "$right" -crop "$frame" +repage -resize 725x -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleR" "$p/_right.miff"
 magick "$p/_left.miff" "$p/_right.miff" +append -define webp:method=6 -quality 88 "$p/$file"
 rm "$p/_left.miff" "$p/_right.miff"
}
pair original-neutral.png detail-neutral.png 793x606+61+124 'ORIGINAL V1 / SAME CAMERA' 'BRINE PILES V2 / SAME CAMERA' preview-ab.webp
pair original-top.png detail-top.png 672x737+126+6 'ORIGINAL V1 / BAKED METALLIC PLACEHOLDER' 'V2 / RETAINED BOARDS, RETEXTURED TIMBER' preview-top-ab.webp
pair original-fog.png detail-fog.png 842x545+28+174 'ORIGINAL V1 / SAME TEMPORARY SHORE' 'V2 / SAME TEMPORARY SHORE' preview-fog-ab.webp
pair original-seam.png detail-seam.png 656x558+131+78 'ORIGINAL V1 / NATIVE SEAM' 'V2 / SAME GAP AT NEAR VIEW' preview-seam-ab.webp
pair original-entry.png detail-entry.png 850x546+30+101 'ORIGINAL V1 / +X MOCK DOCK JOINT' 'V2 / SAME TEMPORARY MOUNT' preview-entry-ab.webp
magick detail-neutral.png -crop 793x606+61+124 +repage -resize 850x -define webp:method=6 -quality 93 "$p/preview.webp"
python - <<'PY'
from pathlib import Path
import json
p=Path('handoff/art/studio/stone-wood-dock/v2-brine-pile-landing')
d=json.load(open('build-proof.json'))['detail']
m=dict(triangles=d['triangles'],vertices=d['vertices'],faces=d['triangles'],bytes=d['bytes'],sha256=d['sha256'],textured=True,uv_layers=1,armatures=0,actions=0,primitives=1,
 maps=['base','normal','rough'],images=[dict(name='Salt-worn wood and damp native stone',width=2048,height=1024,format='JPEG'),dict(name='Retained relief',width=2048,height=1024,format='JPEG'),dict(name='Dry and tidal roughness',width=1024,height=512,format='JPEG')],
 gltf='standard local +Y no decoder required',visualOnly=True,notes='Eight real native stone feet. +X approach reference in mock shore only. No actor collision, navigation or map integration.')
(p/'metadata.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
c=dict(id='stone-wood-dock',version='v2-brine-pile-landing',title='石木码头 · 卤潮石墩登陆台',category='structures',status='待审核',publish=False,
 description='真实石脚的 L 形旧木登陆台。复原灰色占位木板材质，保留原支撑和窄缝；不是可行走碰撞体。',model='art/studio/stone-wood-dock/v2-brine-pile-landing/model.glb',
 images=[dict(file=f'art/studio/stone-wood-dock/v2-brine-pile-landing/{f}',label=s,kind='preview')for f,s in [
 ('preview.webp','独立渲染'),('preview-ab.webp','原版/新版本同机位'),('preview-top-ab.webp','原灰甲板对照'),('preview-fog-ab.webp','同一临时退潮岸岩布景'),('preview-entry-ab.webp','同一临时接岸座'),('preview-seam-ab.webp','细缝同机位近景')]])
Path('handoff/catalog-entry.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
PY
