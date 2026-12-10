"""Create review plates from the exact WebGL captures and extract matching metadata."""
import argparse, hashlib, io, json, struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('results', type=Path)
ap.add_argument('package', type=Path)
ap.add_argument('--rebuild', type=Path)
app = ap.parse_args()
src, out = app.results, app.package
FILL = "#0c1822"
EDGE = "#234257"
INK = "#e5f4ff"
SOFT = "#8bb7ce"
WHITE = "#ffffff"
WARM = "#efbc7b"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except OSError:
        return ImageFont.load_default(size=sz)

def put(im, name, box, crop=None, background="#050b12"):
    x, y, w, h = box
    srcim = Image.open(src / f'{name}.png').convert("RGBA")
    if crop:
        srcim = srcim.crop(crop)
    fac = min(w / srcim.width, h / srcim.height)
    tile = srcim.resize(tuple(round(fac * d) for d in srcim.size), Image.Resampling.LANCZOS)
    temp = Image.new("RGBA", (w, h), background)
    temp.alpha_composite(tile, ((w - tile.width)//2,(h - tile.height)//2))
    im.paste(temp.convert("RGB"), (x, y))

hero = Image.open(src/'hero.png').convert('RGB')
hero.crop((72,174,704,590)).save(out/'preview.webp', format='WEBP', quality=92, method=6)

im=Image.new("RGB",(1200,710),FILL);d=ImageDraw.Draw(im)
d.text((16,12),"SYMMETRICAL WHALE   /   MESH AND COLOR COMPARISON",font=font(23),fill=INK)
d.text((16,42),"Matched scale, camera and lighting; each model uses its own embedded color atlas",font=font(14),fill=SOFT)
for i,(prefix,title)in enumerate([('source','V1 ORIGINAL   /   112,170 TRI'),('near','V2 NEAR   /   20,000 TRI'),('far','V2 FAR   /   7,200 TRI')]):
    x=16+i*394
    d.text((x+5,77),title,font=font(16),fill=WHITE)
    for j,(v,cr) in enumerate([('quarter',(75,177,704,574)),('side',(61,245,707,525))]):
        y=104+j*296
        put(im,f"{prefix}-{v}",(x,y,380,283),crop=cr)
        d.rectangle((x,y,x+379,y+282),outline=EDGE)
        if i==0:d.text((x+8,y+8),v.upper(),font=font(12),fill=SOFT)
im.save(out/'preview-compare.webp', format='WEBP',quality=92,method=6)

im=Image.new("RGB",(1264,760),FILL);d=ImageDraw.Draw(im)
d.text((16,12),"SYMMETRICAL WHALE   /   GLIDE TRIM",font=font(23),fill=INK)
d.text((16,43),"Actual exported morph playback. Fixed cameras show the original fluke and paired pectorals.",font=font(14),fill=SOFT)
for i,tx in enumerate(("0.0 s   COAST","3.55 s   PAIRED TRIM","5.75 s   BANK +","7.20 s   BANK −")):
    x=16+i*311
    d.text((x+5,77),tx,font=font(16),fill=WHITE)
    for y, h, cam, crop, text in [(103,230,'quarter',(80,177,696,570),'FULL MODEL'),
        (347,173,'side',(458,323,700,446),'FLUKE  /  SIDE'),
        (533,204,'under',(242,315,534,501),'PECTORALS  /  BELOW')]:
        put(im,f"trim-{cam}-{i}",(x,y,301,h),crop=crop)
        d.rectangle((x,y,x+300,y+h-1),outline=EDGE)
        if i==0:d.text((x+8,y+8),text,font=font(12),fill=SOFT)
im.save(out/'preview-trim.webp', format='WEBP',quality=92,method=6)

def read(path):
    return json.loads(path.read_text())

browser=read(src/'verify.json')
browser_assets=browser['assets']
origin={
    "path":"art/studio/symmetrical-whale/v1/model.glb",
    "commit":"b270e3a6c52b9add60f51040ef9847a43adde294",
    "sha256":"ac10ae45691a01a63305030a82cffd89244b827d28bfbaf6d58c23db2af24a9a",
    "bytes":1623716,"triangles":112170
}
lods={}
evidence={}
for n in ['model','lod-2']:
    name=f'{n}.glb'
    path = out/name
    data=path.read_bytes()
    audit=read(out/f'{n}.geometry-qa.json')
    digest=hashlib.sha256(data).hexdigest()
    assert browser_assets[f'/{name}']['hash']==digest==audit['SHA256']
    sz=struct.unpack_from('<I',data,12)[0]
    gltf=json.loads(data[20:20+sz])
    payload=data[28+sz:]
    primitive=gltf['meshes'][0]['primitives'][0]
    pos=gltf['accessors'][primitive['attributes']['POSITION']]
    imgs=[]
    for entry in gltf['images']:
        block=gltf['bufferViews'][entry['bufferView']]
        i=block.get('byteOffset',0)
        image=Image.open(io.BytesIO(payload[i:i+block['byteLength']]))
        imgs.append(dict(name=entry['name'],width=image.width,height=image.height,format=image.format))
    lods[name]=dict(sha256=digest,bytes=len(data),triangles=gltf['accessors'][primitive['indices']]['count']//3,vertices=pos['count'],materialPrimitives=1,materialCount=len(gltf['materials']),boundsMinXYZ=pos['min'],boundsMaxXYZ=pos['max'],images=imgs)
    evidence[name]={"exportedGLB":audit}
repeat=None
if app.rebuild:
    repeat=all((out/file).read_bytes()==(app.rebuild/file).read_bytes() for file in lods)
    assert repeat, 'Independent repeat differs'
base=lods['model.glb']
metadata=dict(version='v2-glide-trim',source=origin,triangles=base['triangles'],vertices=base['vertices'],
    faces=base['triangles'],bytes=base['bytes'],sha256=base['sha256'],textured=True,maps=['base'],
    images=base['images'],uv_layers=1,armatures=0,actions=1,
    gltf='Y-up, +Z forward, metres, self-contained; no decoder required',
    size_m={"width":.4,"height":.173,"depth":1.0,"space":"glTF Y-up"},
    motion={"clip":"GlideTrimDemo","durationSeconds":10,"morphs":["FlukePitch","PortTrim","StarboardTrim"],"nonAnimated":"head and ribcage","scope":"reactive glide trim; no propulsion, waterline, or surfacing","lodPhaseCompatible":True},
    lods=lods)
validation=dict(source=origin,blender="4.3.2 / glTF I/O 4.3.47",
    browserEnvironment="Chromium 158.0.8127.0, Three r187, ANGLE SwiftShader software WebGL2, 768x768",
    gameIntegration=False,fullReproductionIdentical=repeat,geometry=evidence,browser=browser)
for name,v in [('metadata',metadata),('validation',validation)]:
    (out/f'{name}.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
