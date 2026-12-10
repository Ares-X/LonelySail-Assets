"""A fixed crop near the authentic dark recess. This is an appearance check, not collision."""
from pathlib import Path
from PIL import Image
import json
import numpy as np
b=[380,304,549,535]
def read(path):
 im=Image.open(path).convert('RGB').crop(b);a=np.asarray(im)
 return np.max(a,axis=2)<20
def cmp(p,q):
 a,b=read(p),read(q)
 return dict(iou=float((a&b).sum()/(a|b).sum()),originalDarkPixels=int(a.sum()),candidateDarkPixels=int(b.sum()))
r=dict(view='entry / neutral unchanged frame',cropXYXY=b,maxRGBthreshold=20,final=cmp('original-entry.png','detail-entry.png'))
if Path('before-portal-chart/detail-entry.png').exists():r['rejectedBeforeProjectedUv']=cmp('original-entry.png','before-portal-chart/detail-entry.png')
Path('portal-photo-proof.json').write_text(json.dumps(r,indent=2)+'\n')
print(r)
