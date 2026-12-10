#!/usr/bin/env bash
set -euo pipefail
p=handoff/art/studio/forgotten-ruins/v2-ebb-colonnade
mkdir -p "$p"
copy=(README.md build.py decimate.py decode-source.cjs geometry-check.py preview-ruins.mjs qualify-ruins.cjs rebuild.sh prepare-handoff.sh placement-contract.json build-proof.json geometry-proof.json runtime-proof.json model.glb)
cp "${copy[@]}" "$p/"
cp model-lod.glb "$p/lod-distance.glb"
font=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
pair(){
 local left="$1" right="$2" frame="$3" titleL="$4" titleR="$5" file="$6"
 local thumb=742
 magick "$left" -crop "$frame" +repage -resize "${thumb}x" -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleL" "$p/_left.miff"
 magick "$right" -crop "$frame" +repage -resize "${thumb}x" -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleR" "$p/_right.miff"
 magick "$p/_left.miff" "$p/_right.miff" +append -define webp:method=6 -quality 88 "$p/$file"
 rm "$p/_left.miff" "$p/_right.miff"
}
pair original-neutral.png detail-neutral.png 728x555+95+141 'ORIGINAL V1 / SAME CAMERA' 'EBB COLONNADE V2 / DETAIL' preview-ab.webp
pair original-grain.png detail-grain.png 795x651+87+82 'ORIGINAL V1 / STONE DETAIL' 'EBB COLONNADE V2 / STONE DETAIL' preview-grain-ab.webp
pair original-fog.png detail-fog.png 725x485+101+181 'ORIGINAL V1 / TEMPORARY SHORE FIXTURE' 'EBB COLONNADE V2 / SAME TEMPORARY FIXTURE' preview-fog-ab.webp
pair original-mount.png detail-mount.png 621x541+176+142 'ORIGINAL V1 / SAME TEMPORARY LEDGE' 'EBB COLONNADE V2 / ARCHED COURT & STEPS' preview-mount-ab.webp
pair detail-vista.png distance-vista.png 610x470+153+170 'V2 DETAIL / 76,000 TRIANGLES' 'V2 DISTANCE / 18,000 TRIANGLES' preview-lod-ab.webp
magick detail-neutral.png -crop 727x548+95+142 +repage -resize 920x -define webp:method=6 -quality 94 "$p/preview.webp"
python - <<'PY'
import json
from pathlib import Path
a=Path('handoff/art/studio/forgotten-ruins/v2-ebb-colonnade')
b=json.load(open('build-proof.json')); d=b['detail']; f=b['distance']
r=dict(triangles=d['triangles'],vertices=d['vertices'],faces=d['triangles'],bytes=d['bytes'],sha256=d['sha256'],textured=True,
 maps=['base','normal','rough','occlusion'],images=[dict(name='Salt slaked granite and slate',width=1536,height=1536,format='JPEG'),
 dict(name='Carved chips and retained stone creases',width=1536,height=1536,format='JPEG'),
 dict(name='Retained stone cavities and tidal roughness',width=768,height=768,format='JPEG')],uv_layers=1,armatures=0,actions=0,
 size_m=dict(width=round(d['bounds'][1][0]-d['bounds'][0][0],6),depth=round(d['bounds'][1][2]-d['bounds'][0][2],6),height=round(d['bounds'][1][1]-d['bounds'][0][1],6),space='glTF +Y local, no canon map scale'),
 gltf='Y-up, metres, standard GLB no external decoder',mount='shore-inset-only',visualOnly=True,notes='neutral art; gray headland and ocean in comparison only',
 lod=dict(file='lod-distance.glb',triangles=f['triangles'],vertices=f['vertices'],bytes=f['bytes'],sha256=f['sha256']))
(a/'metadata.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
c=dict(id='forgotten-ruins',version='v2-ebb-colonnade',title='遗忘废墟 · 退潮柱廊',category='structures',status='待审核',publish=False,
 description='嵌入岸岩的静态柱廊与石阶。含两档和独立锚点；非正式地标，不支持进入。',model='art/studio/forgotten-ruins/v2-ebb-colonnade/model.glb',
 images=[dict(file=f'art/studio/forgotten-ruins/v2-ebb-colonnade/{f}',label=s,kind='preview')for f,s in [
 ('preview.webp','独立渲染'),('preview-ab.webp','原版/新版本同机位'),('preview-mount-ab.webp','原版/新版本同一岸岩测试布景'),('preview-fog-ab.webp','海雾布景对照'),('preview-grain-ab.webp','近景柱纹对照'),('preview-lod-ab.webp','距离双档对照')]])
Path('handoff/catalog-entry.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
PY
