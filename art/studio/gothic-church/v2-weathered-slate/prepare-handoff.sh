#!/usr/bin/env bash
set -euo pipefail
p=handoff/art/studio/gothic-church/v2-weathered-slate
mkdir -p "$p"
copy=(README.md build.py decimate.py decode-source.cjs geometry-lib.py audit-source.py geometry-check.py measure-lod-photo.py preview-church.mjs qualify-church.cjs rebuild.sh prepare-handoff.sh placement-contract.json build-proof.json source-audit.json geometry-proof.json distance-photo-proof.json runtime-proof.json model.glb)
cp "${copy[@]}" "$p/"
cp model-lod.glb "$p/lod-distance.glb"
font=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
pair(){
 local left="$1" right="$2" frame="$3" titleL="$4" titleR="$5" file="$6"
 local thumb=730
 magick "$left" -crop "$frame" +repage -resize "${thumb}x" -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleL" "$p/_left.miff"
 magick "$right" -crop "$frame" +repage -resize "${thumb}x" -gravity North -background '#1d2528' -splice 0x42 -font "$font" -pointsize 17 -fill '#edf1f1' -annotate +0+10 "$titleR" "$p/_right.miff"
 magick "$p/_left.miff" "$p/_right.miff" +append -define webp:method=6 -quality 88 "$p/$file"
 rm "$p/_left.miff" "$p/_right.miff"
}
pair original-neutral.png detail-neutral.png 690x729+115+53 'ORIGINAL V1 / SAME CAMERA' 'WEATHERED SLATE V2 / NATIVE DETAIL' preview-ab.webp
pair original-fog.png detail-fog.png 680x649+121+100 'ORIGINAL V1 / SAME TEMPORARY SHORE' 'WEATHERED SLATE V2 / TEMPORARY SHORE' preview-fog-ab.webp
pair original-gable.png detail-gable.png 716x693+102+70 'ORIGINAL V1 / REAL TRACERY' 'WEATHERED SLATE V2 / REAL TRACERY' preview-gable-ab.webp
pair original-long.png detail-long.png 550x683+180+88 'ORIGINAL V1 / EXTERIOR WALL' 'WEATHERED SLATE V2 / EXTERIOR WALL' preview-side-ab.webp
pair detail-transition.png distance-transition.png 550x425+185+161 'V2 DETAIL / 9,887 TRIANGLES' 'V2 DISTANCE / 5,596 TRIANGLES' preview-lod-ab.webp
magick detail-neutral.png -crop 628x719+149+55 +repage -resize 780x -define webp:method=6 -quality 94 "$p/preview.webp"
python - <<'PY'
import json
from pathlib import Path
a=Path('handoff/art/studio/gothic-church/v2-weathered-slate')
b=json.load(open('build-proof.json')); d=b['detail']; f=b['distance']
r=dict(triangles=d['triangles'],vertices=d['vertices'],faces=d['triangles'],bytes=d['bytes'],sha256=d['sha256'],textured=True,
 maps=['base','normal','rough'],images=[dict(name='Slate and weathered gray seams',width=1280,height=1280,format='JPEG'),
 dict(name='Masonry and seam microrelief',width=768,height=768,format='JPEG'),
 dict(name='Tidal roughness',width=384,height=384,format='JPEG')],uv_layers=1,armatures=0,actions=0,
 size_m=dict(width=round(d['bounds'][1][0]-d['bounds'][0][0],6),depth=round(d['bounds'][1][2]-d['bounds'][0][2],6),height=round(d['bounds'][1][1]-d['bounds'][0][1],6),space='source glTF +Y local, no canon map scale'),
 gltf='Y-up, metres, standard GLB no external decoder',visualOnly=True,notes='optional non-walkable shore architecture. Stage shelf, ocean and fog are not in GLB.',
 lod=dict(file='lod-distance.glb',triangles=f['triangles'],vertices=f['vertices'],bytes=f['bytes'],sha256=f['sha256']))
(a/'metadata.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
c=dict(id='gothic-church',version='v2-weathered-slate',title='哥特教堂 · 岸雾礼拜堂',category='structures',status='待审核',publish=False,
 description='冷灰湿板岩和斑驳盐石的静态礼拜堂。保留原窗拱、近远两档和墙脚锚；不是可进入建筑或正式地标。',model='art/studio/gothic-church/v2-weathered-slate/model.glb',
 images=[dict(file=f'art/studio/gothic-church/v2-weathered-slate/{f}',label=s,kind='preview')for f,s in [
 ('preview.webp','独立渲染'),('preview-ab.webp','原版/新版本同机位'),('preview-gable-ab.webp','实有花窗和拱口对照'),('preview-fog-ab.webp','同一海岸测试布景'),('preview-side-ab.webp','原版/新版本侧壁'),('preview-lod-ab.webp','实景距近远两档对照')]])
Path('handoff/catalog-entry.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
PY
