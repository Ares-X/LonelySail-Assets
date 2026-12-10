from pathlib import Path
import json,hashlib,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_erosion
if len(sys.argv)!=2: raise SystemExit("Usage: python compare.py <render-output-directory>")
D=Path(sys.argv[1]).resolve()
proof=json.loads((D/'browser-proof.json').read_text())
try: ImageFont.truetype('DejaVuSans.ttf',18); font='DejaVuSans.ttf'
except OSError: font=None
def im(t,i):
 return Image.open(D/(t+'--'+('lod' if i else 'full')+'.png')).convert('RGBA')
def vals(t):
 aa,bb=[np.array(im(t,i)).astype(np.int16) for i in range(2)]
 buf=[a[...,3]>=128 for a in (aa,bb)];common=buf[0]&buf[1];union=buf[0]|buf[1];interior=binary_erosion(common,iterations=3)
 diff=abs(aa[...,:3]-bb[...,:3])
 y,x=np.where(union)
 return {'silhouettePixels':[int(a.sum()) for a in buf],'iou':float(common.sum()/union.sum()),
  'cropBox':[int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)],'interiorMeanAbsoluteRGB8':float(diff[interior].mean()),
  'interiorP90AbsRGB8':float(np.percentile(diff[interior].max(-1),90)),'edgeXorPixels':int((buf[0]^buf[1]).sum()),
  'rgbP90overUnion':float(np.percentile(diff[union].max(-1),90))}
rows={t:vals(t) for t in ('day-near','day-far','day-rear-far','night-near-off','night-near-on','night-far-off','night-far-on')}
lampDiff={}
for v in ('near','far'):
 lampDiff[v]=[]
 for i in range(2):
  a,b=[np.array(im('night-'+v+'-'+mode,i)).astype(np.int16) for mode in ('off','on')]
  a0=a[...,3]>14;b0=b[...,3]>14
  stem=(b[...,0]-a[...,0]>24)&(b[...,0]-b[...,2]>15)&b0
  y,x=np.where(stem)
  lampDiff[v].append({'warmBrightenedPixels':len(y),'outsideOriginalVeryLowAlphaPixels':int((stem&~a0).sum()),
   'warmBox':[int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)] if len(y) else None,'imageDifference':int(np.any(a!=b,axis=-1).sum())})
print(json.dumps({'views':rows,'stateDifference':lampDiff},indent=2))
out=Image.new('RGB',(924,853),'#162129');d=ImageDraw.Draw(out)
def label(x,y,text,s=19,color='#e8f0f0'):
 d.text((x,y),text,fill=color,font=ImageFont.truetype(font,s) if font else ImageFont.load_default(size=s))
def paste(t,i,to,size=None):
 off,bg=to
 a=im(t,i);b=rows[t]['cropBox'];ax=(b[0]+b[2])//2;ay=(b[1]+b[3])//2
 w,h=(b[2]-b[0]+30,b[3]-b[1]+22)
 a=a.crop((ax-w//2,ay-h//2,ax+w//2,ay+h//2))
 if size:a.thumbnail(size,Image.Resampling.LANCZOS)
 base=Image.new('RGBA',a.size,bg);base.alpha_composite(a)
 out.paste(base.convert('RGB'),(off[0]-a.width//2,off[1]-a.height//2))
label(25,19,'Storm Wick  |  full vs optional distance LOD',32)
label(26,59,'Identical asset transform, camera, light & switch  •  independent Three r187 WebGL2 fixture',16,'#b5c9ce')
label(41,89,'FULL SOURCE',20);label(503,89,'DISTANCE LOD',20)
d.line((462,90,462,824),width=1,fill='#5a6a72')
for i in range(2):
 x=231+462*i
 label(x-191,122,'Day / inspection camera',15,'#b5c9ce')
 paste('day-near',i,((x,308),'#7c8386'),(364,344))
 label(x-191,477,'Night / off   ·   night / on',15,'#b5c9ce')
 for h,ch in enumerate(['off','on']):
  paste('night-near-'+ch,i,((x-105+h*205,590),'#26313d'),(192,166))
 label(x-191,698,'Small on-screen / day, opposite, night on',15,'#b5c9ce')
 for k,(ch,bg) in enumerate([('day-far','#7c8386'),('day-rear-far','#7c8386'),('night-far-on','#26313d')]):
  paste(ch,i,((x-128+k*126,772),bg))
label(26,826,'No point lights in either arm  •  triangle/workload counts, not a frame-rate claim',14,'#b5c9ce')
out.save(D/'Storm-Wick-Lightweight-AB.jpg',quality=93,subsampling=0)
(D/'pixel-proof.json').write_text(json.dumps({'views':rows,'stateDifference':lampDiff,'imageSHA256':hashlib.sha256((D/'Storm-Wick-Lightweight-AB.jpg').read_bytes()).hexdigest()},indent=2)+'\n')
