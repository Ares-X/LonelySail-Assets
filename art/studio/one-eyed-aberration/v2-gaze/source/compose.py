"""Assemble same-camera evidence from actual rendered frames, plus binary-sourced metadata."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from build import extract, SOURCE_SHA

ap=argparse.ArgumentParser()
ap.add_argument('results',type=Path)
ap.add_argument('package',type=Path)
ap.add_argument('--rebuild', type=Path)
args=ap.parse_args()
r=args.results; out=args.package
BG='#0b1922'; LINE='#315368'; MAIN='#edf6fb'; SOFT='#9bc4d6'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(n):
    try:return ImageFont.truetype(FONT,n)
    except OSError:return ImageFont.load_default(size=n)

def tile(sheet,name,x,y,width,height):
    img=Image.open(r/f'{name}.png').convert('RGBA')
    img.thumbnail((width,height),Image.Resampling.LANCZOS)
    rgba=Image.new('RGBA',(width,height),'#050b12')
    rgba.alpha_composite(img,((width-img.width)//2,(height-img.height)//2))
    sheet.paste(rgba.convert('RGB'),(x,y))
    ImageDraw.Draw(sheet).rectangle((x,y,x+width-1,y+height-1),outline=LINE)

def heading(im,title,subtitle):
    d=ImageDraw.Draw(im)
    d.text((16,12),title,fill=MAIN,font=font(23))
    d.text((16,45),subtitle,fill=SOFT,font=font(14))

hero=Image.open(r/'hero.png').convert('RGB')
hero.save(out/'preview.webp',quality=92,method=6)

im=Image.new('RGB',(1120,1134),BG);d=ImageDraw.Draw(im)
heading(im,"ONE-EYED ABERRATION   /   ORIGINAL AND OPTIMIZED","Actual WebGL, locked camera and exposure. The gold tint and blue shell are from v1.")
for i,(n,l) in enumerate([('source','V1 ORIGINAL'),('near','V2 NEAR'),('far','V2 FAR')]):
    x=16+i*366
    d.text((x+4,81),l,fill=MAIN,font=font(17))
    for j,s in enumerate(['quarter','front','eye']):
        y=108+j*340
        tile(im,f'{n}-{s}',x,y,354,327)
        if s!='eye':
            d.text((x+10,y+10),s.upper(),fill=SOFT,font=font(12))
im.save(out/'preview-compare.webp',quality=90,method=6)

im=Image.new('RGB',(1340,423),BG);d=ImageDraw.Draw(im)
heading(im,"ONE-EYED ABERRATION   /   CORNEAL GAZE",
        "Actual actor-facing captures. The original tinted surface drifts inside the same fixed rim.")
for i,n in enumerate(['left','right','up','down']):
    x=16+i*330
    d.text((x+6,78),n.upper(),fill=MAIN,font=font(17))
    tile(im,f'track-{n}',x,105,318,304)
im.save(out/'preview-gaze.webp',quality=91,method=6)

db=json.loads((r/'verify.json').read_text())
source={'path':'art/studio/one-eyed-aberration/v1/model.glb','commit':'b270e3a6c52b9add60f51040ef9847a43adde294','sha256':SOURCE_SHA,'triangles':11986,'vertices':7832,'bytes':1891096}
lods={}; audits={}
for file in ('model.glb','lod-2.glb'):
    p=out/file;g,bin=extract(p);root=g['meshes'][0];prim=root['primitives'][0]
    ap=g['accessors'][prim['attributes']['POSITION']]
    audit=json.loads(p.with_suffix('.geometry-qa.json').read_text())
    sha=hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha==audit['SHA256']==db['assets'][f'/{file}']['hash']
    ims=[]
    for im in g['images']:
        view=g['bufferViews'][im['bufferView']];o=view['byteOffset']
        pix=Image.open(io.BytesIO(bin[o:o+view['byteLength']]))
        ims.append({'name':im['name'],'width':pix.width,'height':pix.height,'format':pix.format})
    lods[file]={'sha256':sha,'triangles':g['accessors'][prim['indices']]['count']//3,'vertices':ap['count'],
        'materialCount':len(g['materials']),'materialPrimitives':len(root['primitives']),'bytes':p.stat().st_size,
        'minXYZ':ap['min'],'maxXYZ':ap['max'],'images':ims}
    audits[file]=audit
repro=None
if args.rebuild is not None:
    repro=all((out/file).read_bytes()==(args.rebuild/file).read_bytes() for file in lods)
    assert repro, 'Independent repeated build differs'
base=lods['model.glb']
metadata=dict(version='v2-gaze',source=source,triangles=base['triangles'],vertices=base['vertices'],
    faces=base['triangles'],bytes=base['bytes'],sha256=base['sha256'],textured=True,
    maps=['base','metal','normal','rough'],images=base['images'],uv_layers=1,armatures=0,actions=1,
    gltf='Y-up, +Z forward, metres, decoder-free and self-contained',
    size_m={'width':.708,'height':.911,'depth':1.000,'space':'glTF Y-up'},
    motion={'clip':'Survey','loopSeconds':9,'morphTargets':['CorneaYaw','CorneaPitch'],'movedVerticesPerLOD':53,
        'kind':'original fused corneal patch; no separate eye, no eyelid/blink','identicalProtectedNearFarCap':True},
    lods=lods)
verification=dict(source=source,gameIntegrated=False,blender='4.3.2',browserEnvironment='Chromium 158.0.8127.0; Three r187; ANGLE SwiftShader WebGL2; 704×704',
    fullReproductionIdentical=repro,geometry=audits,browser=db)
for n,d in [('metadata',metadata),('validation',verification)]:
    (out/f'{n}.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
