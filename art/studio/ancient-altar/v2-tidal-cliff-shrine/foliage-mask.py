"""Conservative per-corner foliage veto from the pinned authored albedo atlas."""
from PIL import Image,ImageFilter
import numpy as np
source=Image.open('source-base.jpg').convert('RGB')
assert source.size==(2048,2048)
r,g,b=np.asarray(source,dtype=np.int16).transpose(2,0,1)
f=(g-r>=4)&(g-b>=7)&(g>=14)&(g<154)
mask=np.asarray(Image.fromarray(f.astype('u1')*255).filter(ImageFilter.MaxFilter(5)))
open('source-foliage-mask.bin','wb').write(mask.tobytes())
print('covered leaflet atlas texels',int((mask!=0).sum()))
