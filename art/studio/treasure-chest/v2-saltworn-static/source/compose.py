"""Compose A/B and placement images from real verifier screenshots."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
images,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
try: font=ImageFont.truetype('DejaVuSans.ttf',16)
except OSError: font=ImageFont.load_default()
def panel(stem,size,crop=None):
 im=Image.open(images/(stem+'.png')).convert('RGBA');b=Image.new('RGBA',im.size,'#172930')
 b.alpha_composite(im);b=b.convert('RGB')
 if crop:b=b.crop(crop)
 return b.resize(size,Image.Resampling.LANCZOS)
def sheet(save,views):
 w,h,t=410,274,37;bg=Image.new('RGB',(w*3,(h+t)*len(views)),'#13222b');d=ImageDraw.Draw(bg)
 for i,v in enumerate(views):
  for j,p in enumerate(('source','near','far')):
   x,y=j*w,i*(h+t)
   lab=('Original','Weathered near','Weathered far')[j]+' · '+v
   bg.paste(panel(p+'-'+v,(w,h)),(x,y+t))
   d.text((x+13,y+8),lab,font=font,fill='#e8f2f2')
   if j:d.line((x,y,x,y+h+t),fill='#415661')
 bg.save(out/save,'WEBP',quality=93,method=6)
sheet('preview-compare.webp',['quarter','rear'])
panel('hero',(864,576)).save(out/'preview.webp','WEBP',quality=95,method=6)

# Identical crop across three quarter-view renders: latch, crown seams, front planks.
detail=Image.new('RGB',(1230,357),'#13222b');d=ImageDraw.Draw(detail)
for j,p in enumerate(('source','near','far')):
 x=410*j;lab=('Original','Weathered near','Weathered far')[j]+' · latch and grain'
 d.text((x+13,9),lab,font=font,fill='#e8f2f2')
 detail.paste(panel(p+'-quarter',(410,320),(247,142,617,430)),(x,37))
 if j:d.line((x,0,x,357),fill='#415661')
detail.save(out/'preview-detail.webp','WEBP',quality=95,method=6)

