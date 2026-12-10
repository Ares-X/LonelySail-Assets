"""Turn actual final verify.mjs renders into reviewer previews (no game scene claims)."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
work,out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
try: font=ImageFont.truetype('DejaVuSans.ttf',16)
except OSError: font=ImageFont.load_default()
def panel(name,size=(420,280)):
 a=Image.open(work/(name+'.png')).convert('RGBA')
 bg=Image.new('RGBA',a.size,'#172a33');bg.alpha_composite(a)
 return bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
def sheet(target,rows):
 w,h,bar=420,280,38; columns=max(len(row)for row in rows)
 bg=Image.new('RGB',(columns*w,len(rows)*(h+bar)),'#101f28')
 d=ImageDraw.Draw(bg)
 for y,row in enumerate(rows):
  for x,(frame,label) in enumerate(row):
   px,py=x*w,y*(h+bar)
   bg.paste(panel(frame),(px,py+bar));d.text((px+12,py+9),label,font=font,fill='#eaf3f7')
   if x:d.line((px,py,px,py+h+bar),fill='#354655')
 bg.save(out/target,'WEBP',quality=93,method=6)
panel('near-quarter',(864,576)).save(out/'preview.webp','WEBP',quality=95,method=6)
sheet('preview-compare.webp',[
 [('source-quarter','Original · 18,960 tris'),('near-quarter','Near · 18,960 tris'),('far-quarter','Far · 4,999 tris')],
 [('source-side','Original · same scale/pose'),('near-side','Near · same scale/pose'),('far-side','Far · same scale/pose')]
])
sheet('preview-swim.webp',[
 [('swim-0','Swim · 0.000 s'),('swim-1','Swim · 1.425 s')],
 [('swim-2','Swim · 2.850 s'),('swim-3','Swim · 4.275 s')]
])
panel('shadow',(864,576)).save(out/'preview-shadow.webp','WEBP',quality=93,method=6)

