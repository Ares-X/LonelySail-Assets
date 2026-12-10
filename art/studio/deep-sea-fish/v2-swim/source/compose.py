"""Create previews from final GLB renders emitted by verify.mjs; no generated art."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys
w, out=(Path(x) for x in sys.argv[1:])
def font(n):
 try:return ImageFont.truetype('DejaVuSans.ttf',n)
 except OSError:return ImageFont.load_default()
def composited(src,size):
 a=Image.open(w/(src+'.png')).convert('RGBA')
 b=Image.new('RGBA',a.size,'#17282c')
 b.alpha_composite(a)
 return b.convert('RGB').resize(size,Image.Resampling.LANCZOS)
def sheet(entries,target,swim=False):
 tw,th=(375,250)
 tile=Image.new('RGB',(tw*len(entries),th+49),'#111c21');d=ImageDraw.Draw(tile)
 for i,(name,caption) in enumerate(entries):
  x=i*tw;tile.paste(composited(name,(tw,th)),(x,49))
  d.text((x+13,13),caption,font=font(15),fill='#ebe9dc')
  if i:d.line((x,0,x,th+49),fill='#33464a')
 tile.save(out/target,'WEBP',quality=95,method=6)
composited('near-angled',(720,480)).save(out/'preview.webp','WEBP',quality=94,method=6)
sheet([('source-angled','Original · 1,955,296 tris'),('near-angled','Near · 24,000 tris'),('low-angled','Far · 7,000 tris')],'preview-compare.webp')
sheet([('swim-0','Swim · 0.00 s'),('swim-0.5','Swim · 0.50 s'),('swim-1','Swim · 1.00 s'),('swim-1.5','Swim · 1.50 s')],'preview-swim.webp',True)

