from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
import json
P=Path('proof');j=json.loads((P/'browser-qa.json').read_text())
o=Image.new('RGB',(1360,580),'#132334');d=ImageDraw.Draw(o)
R='/usr/share/fonts/truetype/dejavu/'
def text(x,y,s,n=18,b=False,c='#e4f2f7'):
 d.text((x,y),s,font=ImageFont.truetype(R+('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),n),fill=c,anchor='lt')
text(28,23,'DEEP-SEA FISH | SAME FRAME, LIVE LOD HANDOFF',30,True)
text(28,68,'The active fish kept swimming while the far tier loaded. These are its just-before and just-after rendered states.',17,False,'#b9d3df')
for i,k in enumerate(['before','after']):
 x=28+i*658
 a=Image.open(P/('same-phase-'+k+'-commit.png')).convert('RGB');bg=a.getpixel((1,1))
 b=ImageChops.difference(a,Image.new('RGB',a.size,bg)).getbbox();assert b and 34<=b[2]-b[0]<=64,b
 tile=Image.new('RGB',(636,356),bg)
 # Shared crop and 7x display enlargement (not a close quality render).
 patch=a.crop((386,226,458,274)).resize((504,336),Image.Resampling.NEAREST)
 tile.paste(patch,(66,10))
 o.paste(tile,(x,145))
 row=next(r for r in j['timeline'] if r['label']=='same-phase-'+k+'-commit')
 text(x,111,'NEAR / BEFORE COMMIT' if i==0 else 'FAR / AFTER COMMIT',19,True)
 text(x+12,468,format(row['triangles'],',')+' triangles  ·  '+f"{row['phase']:.4f} s live phase",16,True)
text(28,527,'Same camera, same phase, same root transform. Original model width: 41 pixels; both crops enlarged equally.',16,False,'#b9d3df')
text(28,552,'Exact game GLTF loader in isolated Chromium WebGL2. No cross-fade, performance or underwater acceptance claim.',16,False,'#b9d3df')
o.save(P/'preview-lod-handoff.webp',quality=94,method=6)
