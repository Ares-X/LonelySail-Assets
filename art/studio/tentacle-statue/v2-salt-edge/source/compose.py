"""Compose true matching simulator renders; metadata extracted from exact verified GLBs."""
import argparse, hashlib, io, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from data import extract
from finish import PIN,tex_views

p=argparse.ArgumentParser()
for n in ('results','paint','package'):p.add_argument(n,type=Path)
p.add_argument('--rebuild',type=Path)
a=p.parse_args()
out=a.package
BG='#14252f';T='#e8f5f6';D='#9fbccc';EDGE='#345261'
def font(s):
    try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',s)
    except OSError:return ImageFont.load_default(size=s)
def frame(canvas,n,x,y,w,h,crop=None):
    im=Image.open(a.results/f'{n}.png').convert('RGBA')
    if crop:im=im.crop(crop)
    im.thumbnail((w,h),Image.Resampling.LANCZOS)
    bg=Image.new('RGBA',(w,h),'#070f17');bg.alpha_composite(im,((w-im.width)//2,(h-im.height)//2))
    canvas.paste(bg.convert('RGB'),(x,y));ImageDraw.Draw(canvas).rectangle((x,y,x+w-1,y+h-1),outline=EDGE)
def heading(s,line,detail):
    d=ImageDraw.Draw(s)
    d.text((20,15),line,font=font(24),fill=T)
    d.text((20,46),detail,font=font(14),fill=D)
Image.open(a.results/'hero.png').convert('RGB').crop((116,48,651,729)).save(out/'preview.webp',quality=92,method=6)

im=Image.new('RGB',(1170,873),BG);d=ImageDraw.Draw(im)
heading(im,"TENTACLE OBELISK   /   STUDIO COMPARISON",
    "Same orthographic camera, scale and lights. The source's relief, moss and profile are retained.")
for i,(n,tx)in enumerate([('source','V1 ORIGINAL   /   37,219 TRI'),('near','V2 NEAR   /   24,000 TRI'),('far','V2 FAR   /   9,200 TRI')]):
    x=18+i*382;d.text((x+6,80),tx,font=font(16),fill=T)
    for j,cam in enumerate(('quarter','front')):
        y=109+j*375
        frame(im,f'{n}-{cam}',x,y,365,360)
        if i==0:d.text((x+9,y+10),cam.upper(),font=font(12),fill=D)
im.save(out/'preview-compare.webp',quality=92,method=6)

im=Image.new('RGB',(1172,773),BG);d=ImageDraw.Draw(im)
heading(im,"TENTACLE OBELISK   /   SALT EDGE AND RAIN TRAILS",
    "Both columns are the same optimized mesh; only the mapped surface finish changes.")
for i,(word,label)in enumerate([('neutral','NEUTRAL COMPRESSION CONTROL'),('finished','LOCAL COASTAL FINISH')]):
    x=19+i*575;d.text((x+6,75),label,font=font(16),fill=T)
    frame(im,word+'Quarter',x,103,552,345)
    frame(im,word+'Front',x,480,277,267,(241,427,527,688))
    frame(im,word+'Quarter',x+289,480,263,267,(212,608,551,738))
    if i==0:
        d.text((x+6,490),"RELIEF  /  RUNOFF EDGES",font=font(12),fill=D)
        d.text((x+300,490),"OUTER PLINTH LIPS",font=font(12),fill=D)
im.save(out/'preview-finish.webp',quality=92,method=6)

base={"path":"art/studio/tentacle-statue/v1/model.glb","commit":"b270e3a6c52b9add60f51040ef9847a43adde294","sha256":PIN,"triangles":37219,"bytes":5290864}
browser=json.loads((a.results/'verify.json').read_text())
audit=json.loads((out/'geometry-qa.json').read_text())
paint=json.loads(a.paint.read_text())
lods={}
for i, n in enumerate(['model.glb','lod-2.glb'],1):
    f=out/n; data=f.read_bytes();j,d=extract(f);sha=hashlib.sha256(data).hexdigest()
    assert sha==browser['assets']['/'+n]['hash']==audit[i]['sha256']
    prim=j['meshes'][0]['primitives'][0]
    pos=j['accessors'][prim['attributes']['POSITION']]
    imgs=[]
    for label,(im,v)in tex_views(j).items():
        at=v.get('byteOffset',0)
        map=Image.open(io.BytesIO(d[at:at+v['byteLength']]))
        imgs.append({'name':label,'width':map.width,'height':map.height,'format':map.format})
    lods[n]=dict(sha256=sha,bytes=len(data),triangles=j['accessors'][prim['indices']]['count']//3,vertices=pos['count'],
        materialPrimitives=1,materialCount=len(j['materials']),boundsMinXYZ=pos['min'],boundsMaxXYZ=pos['max'],images=imgs)
repeat=None
if a.rebuild is not None:
    repeat=all((out/n).read_bytes()==(a.rebuild/n).read_bytes()for n in lods)
    assert repeat
b=lods['model.glb']
data=dict(version='v2-salt-edge',source=base,triangles=b['triangles'],vertices=b['vertices'],faces=b['triangles'],
    bytes=b['bytes'],sha256=b['sha256'],textured=True,images=b['images'],maps=['base','normal','rough','metal'],uv_layers=1,
    armatures=0,actions=0,gltf='Y-up, +X relief front, metres, decoder-free, static',
    size_m={'width':.539,'height':1.0,'depth':.543,'space':'glTF Y-up, original datum'},
    materialFinish='localized plinth salt and outer runoff; no animation',lods=lods)
v=dict(source=base,gameIntegration=False,geometry=audit,authoredMaterial=paint,browser=browser,
   browserEnvironment='Chromium 158.0.8127.0 / Three r187 / ANGLE SwiftShader software WebGL2 at 768²',
   authoringVersions='Blender 4.3.2 / glTF I/O 4.3.47 / Pillow 13.0.0',fullReproductionIdentical=repeat)
for n,x in [('metadata',data),('validation',v)]:
 (out/f'{n}.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
