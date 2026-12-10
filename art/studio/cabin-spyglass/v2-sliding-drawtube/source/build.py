from pathlib import Path
import argparse,json,numpy as np,struct,hashlib
parser=argparse.ArgumentParser(description="Rebuild the optional Danxia spyglass sleeve.")
parser.add_argument("input", type=Path)
parser.add_argument("output", type=Path)
args=parser.parse_args()
raw=args.input.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="a4a91a47ca31f0a02dd072da1aada99b0a7f1f4ad58ddf7d94acb88e69241b49", "Expected pinned cabin-spyglass geometry"
L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);buf=bytearray(raw[28+L:]);keep=len(buf)
stock=j['meshes'][0]['primitives']
def read(k):
 a=j['accessors'][k];v=j['bufferViews'][a['bufferView']];size={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
 return np.frombuffer(buf,dtype={5123:'<u2',5121:'u1',5126:'<f4'}[a['componentType']],count=size*a['count'],offset=v['byteOffset']+a.get('byteOffset',0)).reshape(-1,size).copy()
pos,nor,col=map(read,(0,1,2));V,N,C=map(list,(pos,nor,col))
wall=.00748; tube=.00666; mid=.06666667
def vertex(p,n,c):
 V.append(p);N.append(n);C.append(c);return len(V)-1
def minmax(a):return dict(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
def pack(a,t,ty,norm=False,mm=False):
 a=np.ascontiguousarray(a);buf.extend(bytes(-len(buf)%4));o=len(buf);data=a.tobytes();buf.extend(data)
 v=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(data),target=34963 if ty=='SCALAR' else 34962))
 k=len(j['accessors']);acc=dict(bufferView=v,componentType=t,count=len(a),type=ty);acc.update(minmax(a) if mm else {});acc.update(dict(normalized=True) if norm else {});j['accessors'].append(acc);return k
fixed=[]; movable=[]; f=read(stock[0]['indices']).reshape(-1,3)
newfixed=[]
bands=list(range(2688,2720))+list(range(2720,2752))+list(range(3264,3296))
for ii,(a,b,c) in enumerate(f[:3296]):
 if ii not in bands:newfixed.append((a,b,c));continue
 corners=list(map(int,(a,b,c)))
 k=min(range(3),key=lambda h:float(np.hypot(pos[corners[h],1]-mid,pos[corners[h],2])))
 ctr,l,r=corners[k],corners[(k+1)%3],corners[(k+2)%3]
 def ring(i):
  q=pos[i];rr=np.hypot(q[1]-mid,q[2]); assert rr>wall
  s=wall/rr
  return vertex(pos[ctr]+(q-pos[ctr])*s,nor[i],col[i])
 l1,r1=ring(l),ring(r);newfixed+= [(l1,l,r),(l1,r,r1)]
def cylinder(a,b,rad,front,ci):
 def ring(x):
  out=[]
  for i in range(32):
   co,si=np.cos(i*np.pi/16),np.sin(i*np.pi/16)
   normal=np.array([0.,co,si])*(1 if front else -1)
   out.append(vertex((x,mid+rad*co,rad*si),normal,ci))
  return out
 s,t=ring(a),ring(b);out=[]
 for i in range(32):
  k=(i+1)%32
  xs=[(s[i],s[k],t[k]),(s[i],t[k],t[i])]
  out.extend(xs if front else [a[::-1] for a in xs])
 return out
# Three concentric ring lips stay in place. Add a dark internal bore liner and a brass fitting
# moving rigidly with the original drawtube; its front overlaps the original cap by 1.66 mm.
newfixed+=cylinder(.05023,.06238,wall,False,[90,66,43,255])
def taper_drawtube_split(faces):
 near=.06270; split=.06420; rad=.00710
 def morph(p):
  p=np.array(p,dtype=float); w=np.clip((p[0]-near)/(split-near),0,1)
  rr=max(1e-10,float(np.hypot(p[1]-mid,p[2])))
  factor=1-max(0.,1-rad/.01155556)*(1-w)
  p[1]=mid+(p[1]-mid)*factor;p[2]*=factor
  return p
 def clip(data,sgn,cut):
  res=[]
  for u,v in zip(data[-1:]+data[:-1],data):
   a,b=u[0][0],v[0][0]
   ka=sgn*(a-cut)>=0;kb=sgn*(b-cut)>=0
   if ka!=kb:
    f=(cut-a)/(b-a)
    res.append((u[0]+(v[0]-u[0])*f,u[1]+(v[1]-u[1])*f,np.clip(np.rint(u[2]+(v[2]-u[2])*f),0,255)))
   if kb:res.append(v)
  return res
 out=[]
 for inds in faces:
  data=[(pos[i].astype(float),nor[i].astype(float),col[i].astype(float))for i in inds]
  if min(p[0] for p,n,c in data)>=split:out.append(tuple(map(int,inds)));continue
  for poly in [clip(data,-1,near),clip(clip(data,1,near),-1,split),clip(data,1,split)]:
   if len(poly)<3:continue
   idx=[vertex(morph(p),n/max(1e-7,np.linalg.norm(n)),c)for p,n,c in poly]
   for z in range(1,len(idx)-1):
    a,b,c=np.array([V[i]for i in (idx[0],idx[z],idx[z+1])])
    if np.linalg.norm(np.cross(b-a,c-a))>1e-11:out.append((idx[0],idx[z],idx[z+1]))
 return out
newmoving=taper_drawtube_split(f[3296:3408])+list(map(tuple,f[3408:]))+cylinder(.035,.0624,tube,True,[131,104,70,255])
def primitive(faces,m):
 faces=np.array(faces).reshape(-1,3); u,remap=np.unique(faces.ravel(),return_inverse=True)
 if len(u)>65535:raise ValueError('index width')
 return {'attributes':{'POSITION':pack(np.asarray(V,dtype='<f4')[u],5126,'VEC3',mm=True),'NORMAL':pack(np.asarray(N,dtype='<f4')[u],5126,'VEC3'),'COLOR_0':pack(np.asarray(C,dtype='u1')[u],5121,'VEC4',norm=True)},
         'indices':pack(np.asarray(remap,dtype='<u2'),5123,'SCALAR',mm=True),'material':m}
fixed.append(primitive(newfixed,0));movable.append(primitive(newmoving,0))
for p in stock[1:]:
 (movable if p['material']==4 else fixed).append(primitive(read(p['indices']),p['material']))
j['meshes']=[{'name':'FixedBody','primitives':fixed},{'name':'InnerDrawtube','primitives':movable}]
j['nodes']=[{'name':'CabinSpyglass','children':[1,2]},{'name':'FixedBody','mesh':0},{'name':'InnerDrawtube','mesh':1,'extras':{'axis':[1,0,0],'localCandidateOnly':True}}]
j['scenes'][0]['nodes']=[0]
oldaccess=j['accessors'];oldviews=j['bufferViews']; j['accessors']=[];j['bufferViews']=[];finalbuf=bytearray();mapped={}
def remap(k):
 if k in mapped:return mapped[k]
 a=dict(oldaccess[k]);v=dict(oldviews[a['bufferView']]);o=v['byteOffset'];finalbuf.extend(bytes(-len(finalbuf)%4));v['byteOffset']=len(finalbuf)
 finalbuf.extend(buf[o:o+v['byteLength']]);a['bufferView']=len(j['bufferViews']);j['bufferViews'].append(v)
 mapped[k]=len(j['accessors']);j['accessors'].append(a);return mapped[k]
for me in j['meshes']:
 for p in me['primitives']:
  p['attributes']={name:remap(i)for name,i in p['attributes'].items()};p['indices']=remap(p['indices'])
buf=finalbuf;buf.extend(bytes(-len(buf)%4));j['buffers'][0]['byteLength']=len(buf)
h=json.dumps(j,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
out=struct.pack('<4sIII4s',b'glTF',2,28+len(h)+len(buf),len(h),b'JSON')+h+struct.pack('<I4s',len(buf),b'BIN\0')+buf
args.output.write_bytes(out)
print(hashlib.sha256(out).hexdigest(),len(out),len(bands),len(newfixed)+len(newmoving),wall-tube)
