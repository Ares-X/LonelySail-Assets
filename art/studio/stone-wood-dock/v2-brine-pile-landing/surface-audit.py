"""Native depth, actual open-deck plan and stone bearing foot locations."""
import json
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from PIL import Image
import numpy as np
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
P,T=g.read('source-geometry.glb')
NX,NZ=201,139; lo=np.array([-.51,-.345]);hi=np.array([.51,.345])
def raster(tris,nyCut=.0):
 v=(tris[:,:,[0,2]]-lo)/(hi-lo)*[NX-1,NZ-1]
 height=np.full((NZ,NX),-9.);bottom=np.full((NZ,NX),9.);hits=np.zeros((NZ,NX),dtype='u2')
 N=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);scale=np.linalg.norm(N,axis=1)
 for (a,b,c),y,ok in zip(v,tris[:,:,1],N[:,1]>=nyCut*scale):
  if not ok:continue
  x0,z0=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c))).astype(int)
  x1,z1=np.minimum([NX-1,NZ-1],np.floor(np.maximum(np.maximum(a,b),c))).astype(int)
  if x0>x1 or z0>z1:continue
  u,w=b-a,c-a;D=u[0]*w[1]-u[1]*w[0]
  if abs(D)<1e-12:continue
  z,x=np.ogrid[z0:z1+1,x0:x1+1];A=((x-a[0])*w[1]-(z-a[1])*w[0])/D;B=((z-a[1])*u[0]-(x-a[0])*u[1])/D
  i=(A>=-1e-7)&(B>=-1e-7)&(A+B<=1.0000001);Y=y[0]+A*(y[1]-y[0])+B*(y[2]-y[0])
  m=height[z0:z1+1,x0:x1+1];m[i]=np.maximum(m[i],Y[i])
  m=bottom[z0:z1+1,x0:x1+1];m[i]=np.minimum(m[i],Y[i])
  hits[z0:z1+1,x0:x1+1][i]+=1
 return height,bottom,hits
def openmap(src):
 a,b,h=raster(src,-1.);c,_,hc=raster(src,.39)
 np.savez('surface-plan.npz',surface=a,lowest=b,upFacing=c,hits=h,upHits=hc,lo=lo,hi=hi)
 color=np.clip((a+.148)/.292,0,1)
 img=np.uint8(np.stack([color*.89,color*.92,color],-1)*239)
 img[h==0]=[27,61,69];img[(c<-.014)&(h>0)]=[129,77,51]
 Image.fromarray(img).resize((1005,695),Image.Resampling.NEAREST).save('source-opening-map.png')
 coords={}
 for z in np.linspace(-.29,.29,11):
  row=[]
  for x in np.linspace(-.47,.47,19):
   i,j=np.round((np.array([x,z])-lo)/(hi-lo)*[NX-1,NZ-1]).astype(int); y=a[j,i]
   row.append(' .' if y<-1 else str(int(round(y*1000))).rjust(3))
  coords[float(z)]=row
 for z,v in coords.items():print(round(z,3),' '.join(v),flush=True)
 data=dict(triangles=len(src),bounds=[P.min(0).tolist(),P.max(0).tolist()],depthGrid=[NX,NZ],worldPlan=[lo.tolist(),hi.tolist()],
            emptyWholeAxis=int((h==0).sum()),totalGridRays=int(h.size))
 Path('source-audit.json').write_text(json.dumps(data,indent=2)+'\n')
 print(data,flush=True)
if __name__=='__main__':openmap(P[T])
