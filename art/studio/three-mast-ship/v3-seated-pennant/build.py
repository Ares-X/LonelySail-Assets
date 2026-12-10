
import io, os, sys, struct, json, hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.spatial import cKDTree
from geo_lib import topology, edgecross
SOURCE='cbca11d438ef9d53dccdef118fca0c58165c89cc2846025f5836e1a6620bdf56'
raw=Path('source.glb').read_bytes()
assert hashlib.sha256(raw).hexdigest()==SOURCE
def parse(raw):
 n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),memoryview(raw)[28+n:]
g,buf=parse(raw)
def bv(g,d,i):
 k=g['bufferViews'][i]; x=k.get('byteOffset',0);return d[x:x+k['byteLength']]
def get(g,d,i):
 k=g['accessors'][i];v=g['bufferViews'][k['bufferView']]
 dt=np.dtype({5126:'<f4',5125:'<u4'}[k['componentType']]);n={'VEC2':2,'VEC3':3,'SCALAR':1}[k['type']]
 return np.ndarray((k['count'],n),dt,buffer=bv(g,d,k['bufferView']),offset=k.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*n),dt.itemsize))
v0,n0,uv0,f0=[get(g,buf,i) for i in range(4)];f0=f0.reshape(-1,3)
atlas=bytes(bv(g,buf,g['images'][0]['bufferView']))
v=v0.astype('f8'); F=v[f0]; parts=topology(v,f0)
assert len(f0)==109982 and np.count_nonzero(parts==49)==802
gold=v[np.unique(f0[parts==49])]
M=F[:,:,[0,2]]
E0=M[:,1]-M[:,0]; E1=M[:,2]-M[:,0]
cross=lambda w,u:w[:,0]*u[:,1]-w[:,1]*u[:,0]
D=cross(E0,E1)
def downward(x,z):
 ep=np.array([x,z])-M[:,0]
 u=np.divide(cross(ep,E1),D,out=np.full(len(F),np.inf),where=np.abs(D)>1e-14)
 w=np.divide(cross(E0,ep),D,out=np.full(len(F),np.inf),where=np.abs(D)>1e-14)
 ind=np.flatnonzero((u>=-1e-9)&(w>=-1e-9)&(u+w<=1+1e-9)&(parts!=49))
 y=F[ind,0,1]+u[ind]*(F[ind,1,1]-F[ind,0,1])+w[ind]*(F[ind,2,1]-F[ind,0,1])
 sel=np.argsort(y)[::-1]; i=ind[sel]
 n=np.cross(F[i,1]-F[i,0],F[i,2]-F[i,0]);n/=np.linalg.norm(n,axis=1)[:,None]
 return y[sel],i,n[:,1]
baseXZ=np.array([.078,-.424])
rbase=.0037
checks=[]
for r,nj in [(0,1),(rbase/2,12),(rbase*.82,20),(rbase,32)]:
 for a in np.linspace(0,2*np.pi,nj,endpoint=False):
  x,z=baseXZ+r*np.array([np.cos(a),np.sin(a)])
  y,i,ny=downward(x,z)
  assert len(y)>=2 and parts[i[0]]==0 and ny[0]>.995 and y[0]-y[1]>.003,'Foot is not fully supported by true timber'
  checks.append([x,z,float(y[0]),int(i[0]),float(ny[0]),float(y[0]-y[1])])
floor=np.asarray(checks)
assert floor[:,2].ptp()<=.0008 if hasattr(floor[:,2],'ptp') else True
ymin,ymax=floor[:,2].min(),floor[:,2].max()
assert ymax-ymin<.0008
root=np.array([baseXZ[0],ymax+.0011,baseXZ[1]])
top=np.array([.081,-.072,-.4174])
shaftLength=np.linalg.norm(top-root)
rFootLo=rbase
rFootHi=rbase*.91
rShaftLo=.0017
rShaftHi=.0012
tex=np.array(Image.open(io.BytesIO(atlas)).convert('RGB'))
def rgb(uv):
 return tex[np.clip(int(uv[1]*tex.shape[0]),0,tex.shape[0]-1),np.clip(int(uv[0]*tex.shape[1]),0,tex.shape[1]-1)].tolist()
wood=uv0[f0[int(floor[0,3])]].astype('f8')
rope=uv0[f0[104656]].astype('f8')
P=[];N=[];T=[];ids=[]; labels=[]
def addTube(label,lo,hi,r0,r1,n,uv):
 offset=len(P);vn=(hi-lo)/np.linalg.norm(hi-lo)
 u=np.cross(vn,[0,0,1.]);u/=np.linalg.norm(u);w=np.cross(vn,u)
 center=uv.mean(axis=0); du=(uv[0]-center)*.47;dv=(uv[1]-center)*.35
 for j,(pt,radius) in enumerate([(lo,r0),(hi,r1)]):
  for k,a in enumerate(np.linspace(0,np.pi*2,n,endpoint=False)):
   norm=np.cos(a)*u+np.sin(a)*w
   P.append(pt+radius*norm);N.append(norm)
   T.append(center+du*np.cos(a)+dv*((j*2-1)*.4))
 for k in range(n):
  a=offset+k;b=offset+(k+1)%n
  ids.extend(([a,b,b+n],[a,b+n,a+n]));labels.extend((label,label))
 for j,(pt,radius) in enumerate([(lo,r0),(hi,r1)]):
  off=len(P)
  centerPoint=len(P);P.append(pt);N.append(vn*(j*2-1));T.append(center)
  for a in np.linspace(0,np.pi*2,n,endpoint=False):
   P.append(pt+radius*(np.cos(a)*u+np.sin(a)*w));N.append(vn*(j*2-1))
   T.append(center+du*np.cos(a)+dv*np.sin(a))
  for k in range(n):
   a=centerPoint+1+k;b=centerPoint+1+(k+1)%n
   ids.append([centerPoint,a,b] if j else [centerPoint,b,a]);labels.append(label)
def at_y(y):
 return root+(top-root)*((y-root[1])/(top[1]-root[1]))
addTube('socket',np.array([baseXZ[0],ymin-.0005,baseXZ[1]]),
        np.array([baseXZ[0],ymax+.00205,baseXZ[1]]),rFootLo,rFootHi,14,wood)
addTube('staff',root,top,rShaftLo,rShaftHi,14,wood)
anchors=[]
for j,y in enumerate((-.084,-.100,-.114)):
 near=gold[np.abs(gold[:,1]-y)<.0018]
 assert len(near)>0
 A=near[np.argmax(near[:,2])]
 B=at_y(A[1]);c=A-B;c/=np.linalg.norm(c)
 length=np.linalg.norm(A-B)
 assert .003<length<.012
 anchors.append({'clothPoint':A.tolist(),'poleCenter':B.tolist(),'lengthM':float(length)})
 # A narrow lashing runs into central staff and just through the real hem.
 addTube('tie'+str(j+1),B+.00050*c,A+.0003*c,.00058,.00052,9,rope)

Q=np.array(P,dtype='<f4')[np.array(ids)]
lb=F.min(1);ub=F.max(1)
cut=np.where(np.all((lb<=Q.max((0,1))+1e-8)&(ub>=Q.min((0,1))-1e-8),axis=1))[0]
lb,ub=lb[cut],ub[cut]
contacts={};witness={};pairTest=0
for i,tri in enumerate(Q.astype('f8')):
 mask=np.all((lb<=tri.max(0)+1e-9)&(ub>=tri.min(0)-1e-9),axis=1)
 rest=cut[mask];J=F[rest]
 if not len(J):continue
 K=np.broadcast_to(tri,J.shape);pairTest+=len(J)
 hit=np.zeros(len(J),bool);evidence={}
 for k in range(3):
  yes,pt=edgecross(K[:,k],K[:,(k+1)%3],J)
  for m in np.flatnonzero(yes): evidence[int(m)]=pt[m].tolist()
  hit |=yes
  yes,pt=edgecross(J[:,k],J[:,(k+1)%3],K)
  for m in np.flatnonzero(yes): evidence[int(m)]=pt[m].tolist()
  hit |=yes
 for m in np.flatnonzero(hit):
  label=labels[i];oi=int(rest[m]);part=int(parts[oi])
  key=f'{label}/{part}'
  contacts[key]=contacts.get(key,0)+1
  witness.setdefault(key,[]).append({'fixtureTriangle':i,'originalTriangle':oi,'point':evidence[int(m)]})
expected={'socket/0','tie1/49','tie2/49','tie3/49'}
pairsOkay=set(contacts)==expected
railOkay=all(np.linalg.norm(np.asarray(q['point'])[[0,2]]-baseXZ)<rbase+.00008 and
          ymin-.0001<q['point'][1]<ymax+.0001 for q in witness.get('socket/0',[]))
actualTieOkay=all(np.linalg.norm(np.asarray(rec['point'])-anchors[i]['clothPoint'])<.0013
                  for i in range(3) for rec in witness.get(f'tie{i+1}/49',[]))
proof={'source':SOURCE,'noExistingFlagstaff':True,'decision':'candidate' if pairsOkay and railOkay and actualTieOkay else 'hold_unchanged',
       'mount':{'baseXZ':baseXZ.tolist(),'footRadiusM':rbase,'capYRangeM':[float(ymin),float(ymax)],
                'trueFootSupportRays':len(checks),'minUpwardNormalY':float(floor[:,4].min()),
                'minNextSurfaceSeparationM':float(floor[:,5].min()),'shaftLengthM':float(shaftLength)},
       'colorSamplesFromExistingAtlas':{'wood':rgb(wood.mean(0)),'hemp':rgb(rope.mean(0))},
       'hemAnchors':anchors,'trianglePairsChecked':pairTest,'contacts':contacts,
       'supportContactsScoped':railOkay,'hemContactsScoped':actualTieOkay,'witnesses':witness,
       'originalFaces':len(f0),'addedFaces':len(ids),'originalGoldFaces':int(np.count_nonzero(parts==49))}
Path('geometry-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
print({k:v for k,v in proof.items() if k!='witnesses'},flush=True)
assert pairsOkay and railOkay and actualTieOkay,'Unsafe proposed fixture; original stays untouched'
def add(v0,q):
 return np.vstack((v0,np.array(q,dtype=v0.dtype))).tobytes()
packed=[add(v0,P),add(n0,N),add(uv0,T),np.vstack((f0,len(v0)+np.asarray(ids,dtype='<u4'))).tobytes(),atlas]
body=b''
for i,d in enumerate(packed):
 body+=b'\x00'*((-len(body))%4)
 bv0=g['bufferViews'][i];bv0['byteOffset']=len(body);bv0['byteLength']=len(d)
 body+=d
for i in range(3):
 a=g['accessors'][i];a['count']+=len(P)
 if 'min' in a:
  ent=np.vstack((v0,np.asarray(P,dtype='<f4')))
  a['min']=ent.min(0).tolist();a['max']=ent.max(0).tolist()
g['accessors'][3]['count']+=len(ids)*3
g['buffers'][0]['byteLength']=len(body)
g['nodes'][0]['extras']={'optionalSternPennantStaff':{'version':1,'sourceSHA256':SOURCE,'stockIndexCount':len(f0)*3,'totalIndexCount':(len(f0)+len(ids))*3}}
def pad(s,c):
 return s+c*((-len(s))%4)
j=pad(json.dumps(g,separators=(',',':')).encode(),b' ');blob=pad(body,b'\x00')
out=struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(blob),len(j),0x4e4f534a)+j+struct.pack('<I4s',len(blob),b'BIN\x00')+blob
g2,d2=parse(out)
for i,org in enumerate((v0,n0,uv0,f0.reshape(-1,1))):
 assert get(g2,d2,i)[:len(org)].tobytes()==org.tobytes()
assert bytes(bv(g2,d2,4))==atlas
assert len(g2['meshes'][0]['primitives'])==1
proof.update({'candidateSha256':hashlib.sha256(out).hexdigest(),'drawPrimitives':1,'originalStreamsBitIdentical':True,
              'addedBytes':len(out)-len(raw),'atlasSHA256':hashlib.sha256(atlas).hexdigest(),'optionalRollbackIndexCount':len(f0)*3})
Path('geometry-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
Path('prototype.glb').write_bytes(out)

