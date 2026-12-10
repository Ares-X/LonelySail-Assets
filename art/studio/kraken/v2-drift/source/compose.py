"""Create review plates from the exact WebGL captures and extract matching metadata."""
import argparse, hashlib, io, json, struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('results', type=Path)
ap.add_argument('package', type=Path)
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
hero.save(out/'preview.webp', format='WEBP', quality=92, method=6)

im = Image.new("RGB", (1216, 901), FILL)
d = ImageDraw.Draw(im)
d.text((18,12), "KRAKEN   /   MESH AND MATERIAL COMPARISON", font=font(24), fill=INK)
d.text((18,43), "Matched camera, size, lights and neutral pose  /  Independent WebGL preview", font=font(15), fill=SOFT)
for i, (prefix, title) in enumerate([("source","V1 SOURCE   /   1,000,044 TRI"), ("near","V2 NEAR   /   35,988 TRI"), ("far","V2 FAR   /   10,978 TRI")]):
    x = 18 + i * 398
    d.text((x+7,77), title, font=font(17), fill=WHITE)
    for j, camera in enumerate(["quarter","front"]):
        y=104+j*397
        put(im, f"{prefix}-{camera}", (x,y,384,384))
        d.rectangle((x,y,x+383,y+383), outline=EDGE)
        if i==0:
            d.text((x+9,y+9),camera.upper(),font=font(13),fill=SOFT)
im.save(out/'preview-compare.webp', format='WEBP', quality=91, method=6)

im = Image.new("RGB", (1264, 811), FILL)
d = ImageDraw.Draw(im)
d.text((17,12), "KRAKEN   /   DRIFT ANIMATION", font=font(24), fill=INK)
d.text((17,44), "Captured at four points in the 8-second loop  /  Full-near render and same pixels enlarged", font=font(15), fill=SOFT)
for i in range(4):
    x=16+i*310
    d.text((x+5,79), f"{2*i}.0 s",font=font(18),fill=WHITE)
    put(im,f"drift-{i}",(x,106,301,301))
    d.rectangle((x,106,x+300,406),outline=EDGE)
    d.rectangle((x+184,145,x+216,178),outline=WARM,width=2)
    d.rectangle((x+173,323,x+252,364),outline=WARM,width=2)
    put(im,f"drift-{i}",(x,440,301,140),(470,98,550,185))
    put(im,f"drift-{i}",(x,625,301,171),(438,555,650,660))
    d.rectangle((x,440,x+300,579),outline=EDGE)
    d.rectangle((x,625,x+300,795),outline=EDGE)
d.text((17,416),"UPPER CURL",font=font(15),fill=WARM)
d.text((17,597),"LOWER HOOK",font=font(15),fill=WARM)
im.save(out/'preview-motion.webp', format='WEBP', quality=91, method=6)

def read(path):
    return json.loads(path.read_text())

browser=read(src/'verify.json')
browser_assets=browser['assets']
origin={
    "path":"art/studio/kraken/v1/model.glb",
    "commit":"b270e3a6c52b9add60f51040ef9847a43adde294",
    "sha256":"80d6cb9ed83901f474e1e3c62cdc85a857bc4a581701d47cf71cf84d4bf56448",
    "bytes":6473800,"triangles":1000044
}
lods={}
evidence={}
for n in ['model','lod-2']:
    name=f'{n}.glb'
    path = out/name
    data=path.read_bytes()
    audit=read(out/f'{n}.export-audit.json')
    table=read(out/f'{n}.geometry-qa.json')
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
    evidence[name]={"exportedGLB":audit,"preExportGeometry":table}
assert all(v[f]['iou']>.96 for v in browser['metrics'].values() for f in ['near','far'])
base=lods['model.glb']
metadata=dict(version='v2-drift',source=origin,triangles=base['triangles'],vertices=base['vertices'],faces=base['triangles'],bytes=base['bytes'],sha256=base['sha256'],textured=True,maps=['base','metal','normal','rough'],images=base['images'],uv_layers=1,armatures=0,actions=1,gltf='Y-up, +Z forward, metres, self-contained; no decoder required',size_m={"width":1.000,"height":.938,"depth":.768,"space":"glTF Y-up"},motion={"clip":"Drift","loopSeconds":8,"morphs":["UpperCurl","LowerHook"],"nonAnimated":"face, eyes, mantle, other tentacles","lodPhaseCompatible":True},lods=lods)
validation=dict(source=origin,blender="4.3.2 / glTF I/O 4.3.47",browserEnvironment="Chromium 158.0.8127.0, Three r187, ANGLE SwiftShader software WebGL2, 768x768",gameIntegration=False,geometry=evidence,browser=browser)
for name,v in [('metadata',metadata),('validation',validation)]:
    (out/f'{name}.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
