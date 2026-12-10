from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import argparse
p=argparse.ArgumentParser()
p.add_argument('renders',type=Path);p.add_argument('out',type=Path)
p.add_argument('--font',type=Path,default=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'))
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype(str(a.font),22,index=2)
def get(n,size='full',box=None):
 i=Image.open(a.renders/(n+'.png')).convert('RGB')
 if box:i=i.crop(box)
 if size!='full':i=i.resize(size,Image.Resampling.LANCZOS)
 return i
def duo(ani,bi,label1,label2,names,view=None,size=(540,410)):
 a0=Image.new('RGB',(2*size[0],size[1]+36),'#1a2229');d=ImageDraw.Draw(a0)
 for n,k,l in ((ani,0,label1),(bi,1,label2)):
  d.text((k*size[0]+14,5),l,font=font,fill='#f2ebdf');a0.paste(get(n,size,view),(k*size[0],36))
 a0.save(a.out/(names+'.webp'),quality=92,method=6)
get('after-0').save(a.out/'preview.webp',quality=92,method=6)
duo('before-0','after-0','原艘小船','开局破帆小船 · 实绘','preview-ab')
duo('before-4','after-4','原帆近景','几何裂口、纤维与手缝补块','preview-cloth-ab')
duo('before-5','after-5','原船壳近景','旧板与实装补板','preview-hull-ab')
duo('cloth-wind--14','cloth-wind-14','左向受风 · 展示姿态','右向受风 · 展示姿态','preview-wind')
