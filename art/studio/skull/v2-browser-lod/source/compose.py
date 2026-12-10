"""Compose source-matched rendered thumbnails and extract per-LOD metadata."""
import argparse,hashlib,io,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from data import extract

P=argparse.ArgumentParser()
for n in ('results','package'):P.add_argument(n,type=Path)
P.add_argument('--rebuild',type=Path)
A=P.parse_args();out=A.package
BG="#0e1b26";INK="#e7f1f6";SOFT="#98bcce";EDGE="#315268"
def font(n):
    try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
    except OSError:return ImageFont.load_default(size=n)
def title(im,name,text):
    q=ImageDraw.Draw(im);q.text((16,12),name,fill=INK,font=font(23));q.text((16,43),text,fill=SOFT,font=font(14))
def tile(im,file,x,y,w,h,crop=None):
    img=Image.open(A.results/f'{file}.png').convert('RGBA')
    if crop:img=img.crop(crop)
    img.thumbnail((w,h),Image.Resampling.LANCZOS)
    c=Image.new('RGBA',(w,h),'#060e16');c.alpha_composite(img,((w-img.width)//2,(h-img.height)//2))
    im.paste(c.convert('RGB'),(x,y))
    ImageDraw.Draw(im).rectangle((x,y,x+w-1,y+h-1),outline=EDGE)
q=json.loads((out/'geometry-qa.json').read_text())
image_data=Image.open(A.results/'hero.png').convert('RGB')
image_data.crop((67,107,706,669)).save(out/'preview.webp',quality=91,method=6)

for name, detail, offsets in (
    ('preview-compare','Two full matched views. Original color, weathering and cracks are preserved.',
        [('quarter',None),('side',None)]),
    ('preview-apertures','Projected eye, nose and cheek recesses and undercuts; identical cameras and pixel crops.',
        [('front',(165,245,600,565)),('quarter',(179,245,624,609))])):
    im=Image.new('RGB',(1158,847),BG);d=ImageDraw.Draw(im)
    title(im,'SKULL RELIC   /   '+('APERTURES'if 'apertures'in name else 'SOURCE AND LODS'),detail)
    for i,(key,n,tri)in enumerate((('source','V1 ORIGINAL',q['original']['triangles']),
        ('near','V2 NEAR',q['results']['model.glb']['triangles']),
        ('far','V2 FAR',q['results']['lod-2.glb']['triangles']))):
        x=16+i*382;d.text((x+5,75),f'{n}   /   {tri:,} TRI',font=font(16),fill=INK)
        for j,(cam,cr)in enumerate(offsets):
            y=102+j*366;tile(im,f'{key}-{cam}',x,y,364,351,crop=cr)
            if i==0:d.text((x+8,y+9),cam.upper(),font=font(12),fill=SOFT)
    im.save(out/f'{name}.webp',quality=92,method=6)

base={"path":"art/studio/skull/v1/model.glb","commit":"b270e3a6c52b9add60f51040ef9847a43adde294",
 "sha256":"b54aafd9915c72cfb4aeafabaddecb1b5a58ffff61f32d7a7c6cbe5ce4bd100e","triangles":1001262,"bytes":7599088}
browser=json.loads((A.results/'verify.json').read_text())
lods={}
for n in ['model.glb','lod-2.glb']:
    p=out/n;g,b=extract(p);sha=hashlib.sha256(p.read_bytes()).hexdigest()
    assert q['results'][n]['sha256']==browser['assets']['/'+n]['hash']==sha
    m=g['meshes'][0]; pr=m['primitives'][0];X=g['accessors'][pr['attributes']['POSITION']]
    im=[]
    for u in g['images']:
        v=g['bufferViews'][u['bufferView']];z=v.get('byteOffset',0);f=Image.open(io.BytesIO(b[z:z+v['byteLength']]))
        im.append(dict(name=u['name'],width=f.width,height=f.height,format=f.format))
    lods[n]=dict(sha256=sha,triangles=g['accessors'][pr['indices']]['count']//3,
        vertices=X['count'],bytes=p.stat().st_size,materialPrimitives=1,materialCount=1,images=im,boundsMin=X['min'],boundsMax=X['max'])
rebuild=None
if A.rebuild:
    rebuild=all((out/n).read_bytes()==(A.rebuild/n).read_bytes()for n in lods)
    assert rebuild
n=lods['model.glb']
data=dict(version='v2-browser-lod',source=base,triangles=n['triangles'],vertices=n['vertices'],faces=n['triangles'],bytes=n['bytes'],
    sha256=n['sha256'],textured=True,maps=['base','normal','rough','metal'],images=n['images'],uv_layers=1,armatures=0,actions=0,
    gltf='Y-up, +X face forward, metres, static decoder-free standard GLB',
    size_m={'width':1.,'height':.76,'depth':.656,'space':'glTF Y-up; unchanged source origin'},material='original textures; resized and recompressed only',lods=lods)
proof=dict(original=base,geometry=q,browser=browser,gameIntegrated=False,fullReproductionIdentical=rebuild,
    browserEnvironment='Chromium 158.0.8127.0, Three r187, SwiftShader WebGL2, 768² independent test')
for name,x in [('metadata',data),('validation',proof)]:
    (out/f'{name}.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
