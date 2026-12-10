"""Native two-mast silhouette, independently replaceable cloth, real mast/cloth ties."""
import json,struct,hashlib,io
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
import numpy as np
from PIL import Image
spec=spec_from_file_location('g','geometry-lib.py');g=module_from_spec(spec);spec.loader.exec_module(g)
SHA='d16ce8b5f0eaea606bb09c30a70ba5fc57c2e97cdba577dc678893ed4254f588'
assert hashlib.sha256(Path('original.glb').read_bytes()).hexdigest()==SHA
proof=json.load(open('split-proof.json'))
def read(file):
 d,b=g.glb(file);pr=d['meshes'][0]['primitives'][0]
 p,n,u=[g.arr(d,b,pr['attributes'][k])for k in ['POSITION','NORMAL','TEXCOORD_0']]
 t=g.arr(d,b,pr['indices']).reshape(-1,3)
 assert np.isfinite(p).all() and np.isfinite(n).all() and np.isfinite(u).all()
 A=np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1)
 good=A>1e-11
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
 return p,n,u,t[good]
hull=read('hull-geometry.glb');flag=read('flag-geometry.glb')
PP=[(.1342,.2725,-.0062),(.1335,.31,-.0024),(.1339,.3432,-.0014)]
pvt=np.asarray(proof['knownOriginalPinSpacing'][1]['luff'],np.float32)
# Link the two raw pivot-opposed contacts to the actual submitted mesh nearest
# real surface on each end (closest point evaluated over the local candidates).
def closest(q,a):
 q=np.asarray(q,np.float32)
 p,n,uv,t=a
 T=p[t];sel=np.all((T.min(1)<=q+.017)&(T.max(1)>=q-.017),axis=1)
 T=T[sel];assert len(T)>1
 a,b,c=T.transpose((1,0,2));e,f=b-a,c-a;s=q-a
 aa,bb,cc=np.sum(e*e,-1),np.sum(e*f,-1),np.sum(f*f,-1)
 D=aa*cc-bb*bb;D=np.where(abs(D)<1e-22,1e-22,D)
 v=(cc*np.sum(e*s,-1)-bb*np.sum(f*s,-1))/D
 u=(aa*np.sum(f*s,-1)-bb*np.sum(e*s,-1))/D
 inside=(v>=0)&(u>=0)&(u+v<=1)
 opts=[(a+v[:,None]*e+u[:,None]*f)[inside]]
 for i,j in [(a,b),(b,c),(c,a)]:
  edge=j-i;par=np.clip(np.sum((q-i)*edge,axis=-1)/np.maximum(np.sum(edge*edge,axis=-1),1e-18),0,1)
  opts.append(i+par[:,None]*edge)
 N=np.concatenate(opts);dist=np.linalg.norm(N-q,axis=1);k=np.argmin(dist)
 return N[k],dist[k]
pins=[]
for pin in proof['knownOriginalPinSpacing']:
 A,e=closest(pin['mast'],hull);B,f=closest(pin['luff'],flag);dist=np.linalg.norm(B-A)
 assert max(e,f)<.003 and .013<dist<.022
 assert B[0]<.150
 pins.append(dict(mast=A.tolist(),luff=B.tolist(),y=pin['y'],gapPrior=float(dist),mastSourceDelta=float(e),flagSourceDelta=float(f)))
def rope():
 p,n,uv,tr=[],[],[],[]
 for m in pins:
  a,b=np.asarray(m['mast']),np.asarray(m['luff'])
  d=b-a;u=d/np.linalg.norm(d);g=np.cross(u,[0,1,0]);g/=np.linalg.norm(g);h=np.cross(u,g)
  r=.00125;s=len(p);endA=a-u*.00180;endB=b+u*.00185
  for k in range(9):
   t=k/8
   center=endA+(endB-endA)*t+np.array([0,-.00195*np.sin(np.pi*t),0])
   for j in range(8):
    w=j*np.pi/4;v=np.cos(w)*g+np.sin(w)*h
    p.append(center+v*r*(1+.06*np.sin(k*3+j*2)))
    n.append(v);uv.append([t,j/8])
  for k in range(8):
   for u in range(8):
    a=s+k*8+u;b=s+k*8+(u+1)%8
    tr.extend([[a,b,b+8],[a,b+8,a+8]])
  for j in range(1,7):tr.extend([[s,s+j+1,s+j],[s+64,s+64+j,s+65+j]])
 return np.asarray(p,'f4'),np.asarray(n,'f4'),np.array(uv,'f4'),np.array(tr,'u4')
ropes=rope()
base=Image.open('source-base.jpg').convert('RGB').resize((1536,1536),Image.Resampling.LANCZOS)
normal=Image.open('source-normal.jpg').convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
orn=Image.open('source-orm.jpg').convert('RGB').resize((512,512),Image.Resampling.LANCZOS)
out={'asset':{'version':'2.0','generator':'LonelySail / fore ensign mounting'},'scene':0,'scenes':[{'nodes':[0,1,3]}],
'nodes':[{'name':'TwoMastStaticBody','mesh':0},{'name':'ForeEnsignHalyardFrame','translation':pvt.tolist(),'children':[2],
 'extras':{'kind':'actual cloth luff reference','motion':'fixed hoist with local apparent-wind flex'}},
 {'name':'ForeEnsignCloth','mesh':1},{'name':'ForeEnsignMastTies','mesh':2}],
 'meshes':[],'materials':[],'accessors':[],'bufferViews':[],'buffers':[],'images':[],'textures':[],
 'samplers':[{'minFilter':9987,'magFilter':9729,'wrapS':33071,'wrapT':33071}]}
blob=bytearray()
def put(raw,target=None):
 blob.extend(bytes(-len(blob)%4));i=len(out['bufferViews']);q=dict(buffer=0,byteOffset=len(blob),byteLength=len(raw))
 if target:q['target']=target
 out['bufferViews'].append(q);blob.extend(raw);return i
def attr(a,ty,n,target,**kw):
 i=len(out['accessors']);out['accessors'].append(dict(bufferView=put(a.tobytes(),target),componentType=n,count=len(a),type=ty,**kw));return i
def add(name,data,mat,origin):
 P,N,U,I=data;P=(P-origin).astype('<f4');I=I.astype('<u2'if len(P)<65536 else '<u4')
 color=np.ones((len(P),4),dtype='u1')*255
 # Preserve real dry/wet source paint in the default material. COLOR_0 is
 # just a conservative silhouette tint for the static packing path.
 if mat==0:
  Y=data[0][:,1]; wet=np.clip((-Y-.09)/.40,0,1)
  color[:,:3]=np.uint8(np.round(np.c_[1-.092*wet,1-.087*wet,1-.082*wet]*255))
 k=len(out['meshes']);pos=attr(P,'VEC3',5126,34962,min=P.min(0).tolist(),max=P.max(0).tolist())
 attrs={'POSITION':pos,'NORMAL':attr(N.astype('<f4'),'VEC3',5126,34962),'TEXCOORD_0':attr(U.astype('<f4'),'VEC2',5126,34962),'COLOR_0':attr(color,'VEC4',5121,34962,normalized=True)}
 out['meshes'].append({'name':name,'primitives':[dict(attributes=attrs,indices=attr(I.ravel(),'SCALAR',5123 if I.dtype.itemsize==2 else 5125,34963),material=mat)]})
 return dict(triangles=len(I),vertices=len(P),bounds=[data[0].min(0).tolist(),data[0].max(0).tolist()])
inf=[add('Original fused hull, white sails, and rig',hull,0,np.zeros(3,'f4')),add('Original independent fore ensign cloth',flag,1,pvt),
 add('Three fitted hemp hoist ties',ropes,2,np.zeros(3,'f4'))]
out['materials']=[
 {'name':'Hull / fixed rig / white canvas','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':2},'metallicFactor':1.,'roughnessFactor':1.},
  'normalTexture':{'index':1,'scale':.99}},
 {'name':'Fore ensign cloth / editable independent dye','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':2},'metallicFactor':0.,'roughnessFactor':1.},
  'normalTexture':{'index':1,'scale':.84}},
 {'name':'Hemp hoist ties','pbrMetallicRoughness':{'baseColorFactor':[.12,.066,.031,1.],'metallicFactor':0.,'roughnessFactor':.95}}]
for im,name,q in [(base,'Original timber, trim and sail livery',92),(normal,'Original scanned textile relief',89),(orn,'Preserved hull metallic and roughness',88)]:
 f=io.BytesIO();im.save(f,format='JPEG',quality=q,subsampling=0,optimize=True)
 j=len(out['images']);out['images'].append(dict(bufferView=put(f.getvalue()),name=name,mimeType='image/jpeg'))
 out['textures'].append(dict(source=j,sampler=0))
blob.extend(bytes(-len(blob)%4));out['buffers']=[{'byteLength':len(blob)}]
s=json.dumps(out,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
data=struct.pack('<4sII',b'glTF',2,28+len(s)+len(blob))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(blob),b'BIN\0')+blob
Path('model.glb').write_bytes(data)
D=dict(sourceSHA=SHA,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),parts=inf,pivot=pvt.tolist(),
 fittedPins=pins,materials=3,indicesTotal=sum(x['triangles'] for x in inf),noExtensions=True)
Path('build-proof.json').write_text(json.dumps(D,indent=2)+'\n')
print(D)
