"""Compose real same-camera near and distant images from the exact optimized vessel."""
import argparse,hashlib,io,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from data import extract
p=argparse.ArgumentParser()
p.add_argument('results',type=Path);p.add_argument('package',type=Path);p.add_argument('--rebuild',type=Path)
a=p.parse_args();out=a.package
BG='#10202f';T='#edf5fc';S='#a3c3d4';EDGE='#34556a'
def font(v):
 try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',v)
 except OSError:return ImageFont.load_default(size=v)
def title(im,l,k):
 d=ImageDraw.Draw(im);d.text((18,13),l,fill=T,font=font(22));d.text((18,45),k,fill=S,font=font(14))
def tile(im,n,x,y,w,h,crop=None):
 f=Image.open(a.results/f'{n}.png').convert('RGBA')
 if crop:f=f.crop(crop)
 f.thumbnail((w,h),Image.Resampling.LANCZOS)
 b=Image.new('RGBA',(w,h),'#07101a');b.alpha_composite(f,((w-f.width)//2,(h-f.height)//2))
 im.paste(b.convert('RGB'),(x,y));ImageDraw.Draw(im).rectangle((x,y,x+w-1,y+h-1),outline=EDGE)
Image.open(a.results/'hero.png').convert('RGB').save(out/'preview.webp',quality=92,method=6)
im=Image.new('RGB',(1130,1020),BG);d=ImageDraw.Draw(im)
title(im,"PALE-SAIL THREE-MAST SHIP   /   STATIC EXTERIOR","Matched pose and lighting; original color atlas resized. Independent render, not game integration.")
for i,(n,label)in enumerate([('source','V1 ORIGINAL'),('near','V2 EXTERIOR')]):
 x=16+553*i;d.text((x+6,75),label,fill=T,font=font(17))
 tile(im,n+'-quarter',x,108,541,448)
 tile(im,n+'-side',x,567,541,436,(121,91,664,520))
 if i==0:d.text((x+8,576),"CLOSE-CROPPED STOCK SPARS AND PALE CANVAS",fill=S,font=font(12))
im.save(out/'preview-compare.webp',quality=92,method=6)
im=Image.new('RGB',(1224,691),BG);d=ImageDraw.Draw(im)
title(im,"PALE-SAIL THREE-MAST SHIP   /   DISTANT CHECK","Matched reduced screen size and atmospheric preview lighting. No in-game camera or atmosphere is assumed.")
for i,(k,txt)in enumerate([('source','V1 ORIGINAL'),('near','V2 EXTERIOR')]):
 x=16+604*i;d.text((x+4,75),txt,fill=T,font=font(17));tile(im,k+'-distance',x,104,597,570)
im.save(out/'preview-distance.webp',quality=92,method=6)

browser=json.loads((a.results/'verify.json').read_text())
geometry=json.loads((out/'geometry-qa.json').read_text())
build=json.loads((out/'model.build.json').read_text())
asset=out/'model.glb';glb=asset.read_bytes();sha=hashlib.sha256(glb).hexdigest()
assert sha==browser['assets']['/model.glb']['hash']==geometry['candidateSha256']
g,b=extract(asset);pr=g['meshes'][0]['primitives'][0];pos=g['accessors'][pr['attributes']['POSITION']]
j=g['images'][0];view=g['bufferViews'][j['bufferView']];off=view.get('byteOffset',0)
img=Image.open(io.BytesIO(b[off:off+view['byteLength']]))
textures=[dict(name=j['name'],width=img.width,height=img.height,format=img.format)]
source=dict(path='art/studio/three-mast-ship/v1/model.glb',commit='b270e3a6c52b9add60f51040ef9847a43adde294',
    sha256='005c9995e1b887e28f6833788c4504734e3da9c9ddfcd3fc400941b9080d5058',bytes=6462284,triangles=931450)
rep=None
if a.rebuild:
 rep=(out/'model.glb').read_bytes()==(a.rebuild/'model.glb').read_bytes()
 assert rep
size=[b-a for a,b in zip(pos['min'],pos['max'])]
meta=dict(version='v2-static-exterior',source=source,triangles=geometry['triangles'],faces=geometry['triangles'],vertices=pos['count'],bytes=len(glb),
    sha256=sha,textured=True,maps=['base'],images=textures,uv_layers=1,armatures=0,actions=0,
    gltf='Y-up, +Z bow, unchanged source origin, metres, decoder-free static GLB',size_m=dict(width=size[0],height=size[1],length=size[2]),
    materialPrimitives=1,roles='ambient exterior reference; no canon ship, accessible areas, rig, waterline or gameplay')
validation=dict(source=source,lockedSourceExterior=build,geometry=geometry,browser=browser,fullReproductionIdentical=rep,gameIntegrated=False,
    browserEnvironment='Chromium 158.0.8127.0 / Three r187 / ANGLE SwiftShader software WebGL2, 768²')
for n,q in [('metadata',meta),('validation',validation)]:
 (out/f'{n}.json').write_text(json.dumps(q,indent=2,ensure_ascii=False)+'\n')
