"""Generate same-camera captures and delivery evidence from actual run outputs."""
import argparse,hashlib,io,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from data import extract
p=argparse.ArgumentParser();p.add_argument('results',type=Path);p.add_argument('package',type=Path);p.add_argument('--rebuild',type=Path)
a=p.parse_args();out=a.package
BG='#10212f';T='#eaf5fa';S='#a2c2d6';EDGE='#3c5669'
def font(n):
 try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
 except OSError:return ImageFont.load_default(size=n)
def tile(im,n,x,y,w,h):
 f=Image.open(a.results/f'{n}.png').convert('RGBA');f.thumbnail((w,h),Image.Resampling.LANCZOS)
 b=Image.new('RGBA',(w,h),'#070f18');b.alpha_composite(f,((w-f.width)//2,(h-f.height)//2))
 im.paste(b.convert('RGB'),(x,y));ImageDraw.Draw(im).rectangle((x,y,x+w-1,y+h-1),outline=EDGE)
def head(im,t,sub):
 d=ImageDraw.Draw(im);d.text((16,11),t,fill=T,font=font(22));d.text((16,43),sub,fill=S,font=font(14))
Image.open(a.results/'mounted.png').convert('RGB').save(out/'preview.webp',quality=92,method=6)
im=Image.new('RGB',(1085,1082),BG);d=ImageDraw.Draw(im)
head(im,"COPPER BAIL LANTERN   /   ORIGINAL AND BROWSER PACK","Identical geometry, cameras and lights. Only embedded texture resolution and encoding changed.")
for i,n in enumerate(('source','near')):
 x=16+i*529;d.text((x+4,76),('V1 ORIGINAL'if i==0 else'V2 DECODER-FREE')+'  /  10,340 TRI',fill=T,font=font(17))
 for j,v in enumerate(('quarter','front')):
  y=106+j*482;tile(im,f'{n}-{v}',x,y,519,473)
  if i==0:d.text((x+8,y+8),v.upper(),fill=S,font=font(14))
im.save(out/'preview-compare.webp',quality=92,method=6)
im=Image.new('RGB',(1244,709),BG);d=ImageDraw.Draw(im)
head(im,"COPPER BAIL LANTERN   /   STATIC PIN AND WALL BRACKET",
 "Actual WebGL screenshot. The original bail is intact; the demo wall post is not part of the model.")
for i,(name,txt)in enumerate((('mounted','WHOLE LANTERN ON PIN'),('mountedDetail','PIN THROUGH EXISTING BAIL; BRACE SEATED ON PLATE'))):
 x=16+i*616;d.text((x+6,75),txt,fill=T,font=font(16))
 tile(im,name,x,105,600,585)
im.save(out/'preview-mount.webp',quality=92,method=6)
v=json.loads((a.results/'verify.json').read_text());probe=json.loads((out/'mount-geometry.json').read_text())
asset=out/'model.glb';data=asset.read_bytes();sha=hashlib.sha256(data).hexdigest()
assert sha==probe['sha256']==v['assets']['/model.glb']['hash']
j,raw=extract(asset);tex=[]
for im in j['images']:
 bv=j['bufferViews'][im['bufferView']];o=bv.get('byteOffset',0)
 x=Image.open(io.BytesIO(raw[o:o+bv['byteLength']]))
 tex.append(dict(name=im['name'],width=x.width,height=x.height,format=x.format))
repeat=None
if a.rebuild:
 repeat=all((out/x).read_bytes()==(a.rebuild/x).read_bytes()for x in ['model.glb','mount-geometry.json'])
 assert repeat
source=dict(path='art/studio/copper-lantern/v1/model.glb',commit='b270e3a6c52b9add60f51040ef9847a43adde294',
    sha256='00a15a567338a64a2877253d12ae47d6e16ecaac4a740efc1e0d339b449f3b61',triangles=10340,vertices=7678,bytes=15907476)
metadata=dict(version='v2-bail-mount',source=source,triangles=10340,vertices=7678,faces=10340,bytes=len(data),sha256=sha,
 textured=True,maps=['base','normal','rough','metal'],images=tex,uv_layers=1,armatures=0,actions=0,
 gltf='Y-up, existing source origin in metres, static ordinary GLB',
 size_m=dict(width=probe['width'],height=probe['height'],depth=probe['depth']),materialPrimitives=1,
 optionalGeometryMount={'path':'source/mount.mjs','measuredSpec':'mount-geometry.json','parts':4,'bakedIntoLantern':False})
proof=dict(source=source,browser=v,staticMount=probe,fullReproductionIdentical=repeat,gameIntegrated=False,
 browserEnvironment='Chromium 158.0.8127.0 / Three r187 / ANGLE SwiftShader WebGL2, 768²',
 geometryTools='Blender 4.3.2 mathutils BVH; stock meshopt decoder used for immutable v1 comparison')
for k,q in [('metadata',metadata),('validation',proof)]:
 (out/f'{k}.json').write_text(json.dumps(q,indent=2,ensure_ascii=False)+'\n')
