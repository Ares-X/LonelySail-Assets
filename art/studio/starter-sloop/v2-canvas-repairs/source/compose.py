from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np,json
R=Path('results-repairs')
FONT='/usr/share/fonts/truetype/dejavu/'
F=lambda size,b=False:ImageFont.truetype(FONT+('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),size)
def text(d,x,y,s,size=18,b=False,color='#edf2f4'):
 d.text((x,y),s,font=F(size,b),fill=color,anchor='lt')
def render(out,n,x,y,sz,crop=None):
 im=Image.open(R/(n+'.png')).convert('RGB')
 if crop:im=im.crop(crop)
 out.paste(im.resize(sz,Image.Resampling.LANCZOS),(x,y))
d=Image.new('RGB',(1480,1165),'#16242f');rr=ImageDraw.Draw(d)
text(rr,28,22,'WEATHERED SLOOP | REPAIR CLOTH UNDER WIND',29,True)
text(rr,28,63,'Exact asset and same camera. Only repair morphs change; the main sail, its tears and its separate fringe remain unchanged.',17,color='#b7cbd4')
for k,s in enumerate(['before','after']):
 x=28+724*k
 text(rr,x,108,'#452 / separate fitted motion' if k==0 else 'Repair stitched to the canvas motion',22,True)
 render(d,s+'-p1-port',x,144,(699,430),(226,169,804,525))
 text(rr,x,588,'Port full wind · low patch',16,color='#bad0d9')
 render(d,s+'-p0-star',x,620,(699,512))
text(rr,28,1140,'Both wind directions: 47.9 / 49.2 mm → 14.1 / 14.6 mm p95 surface gap at the 7 m comparison scale.',16,True,color='#e6bb80')
d.save(R/'starter-repair-compare.webp',quality=94,method=6)
d=Image.new('RGB',(1494,607),'#16242f');rr=ImageDraw.Draw(d)
text(rr,26,23,'REBOUND REPAIRS | OPPOSITE WINDS, SAME CAMERA',28,True)
text(rr,26,64,'Original tears remain open. Neutral pose is pixel-identical to #452 on all six checked views.',17,color='#b7cbd4')
for k,s in enumerate(['star','rest','port']):
 x=26+487*k
 text(rr,x,117,{'star':'WindStarboard','rest':'Neutral','port':'WindPort'}[s],21,True)
 render(d,'after-p0-'+s,x,156,(463,410),(70,0,820,660))
text(rr,26,579,'Actual WebGL2 zoom, using the stock asset loader; not a real-time cloth or underwater simulation.',16,color='#b7cbd4')
d.save(R/'starter-repair-signed.webp',quality=94,method=6)
res={}
for ca in ['p0','p1','face','star','p2','p3']:
 for t in ['star','rest','port']:
  x=R/('before-'+ca+'-'+t+'.png');y=R/('after-'+ca+'-'+t+'.png')
  A=np.asarray(Image.open(x).convert('RGB')).astype(np.int16);B=np.asarray(Image.open(y).convert('RGB')).astype(np.int16)
  res[ca+'-'+t]=dict(exactPng=x.read_bytes()==y.read_bytes(),pixelChangedGT8=int(np.sum(np.max(np.abs(A-B),axis=2)>8)))
(R/'render-diff.json').write_text(json.dumps(res,indent=2)+'\n')
