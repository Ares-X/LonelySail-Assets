from pathlib import Path
import numpy as np,json,struct,hashlib,sys
from collections import Counter
D=Path(__file__).parent
source,output=map(Path,sys.argv[1:3])
assert source.resolve()!=output.resolve()
b=source.read_bytes();assert hashlib.sha256(b).hexdigest()=='2d3e9ace13202e9cedbdf23946e364ddcc7f72f022f75df7258e6a4e96526042'
l=struct.unpack_from('<I',b,12)[0];J=json.loads(b[20:20+l]);data=bytearray(b[28+l:]);keep=data[:]
def A(k,n):
 a=J['accessors'][k];v=J['bufferViews'][a['bufferView']];d={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];st=v.get('byteStride',np.dtype(d).itemsize*n)
 return np.ndarray((a['count'],n),d,buffer=data,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(st,np.dtype(d).itemsize)).copy()
N=J['nodes'][0];P=J['meshes'][N['mesh']]['primitives'][0];v=A(P['attributes']['POSITION'],3);f=A(P['indices'],1).reshape(-1,3)
n=A(P['attributes']['NORMAL'],3)
u,iw=np.unique(np.round(v,6),axis=0,return_inverse=True);F=iw[f];edge=Counter(tuple(sorted((a,b))) for face in F for a,b in zip(face,np.roll(face,-1))if a!=b)
locked=sorted(set(k for e,c in edge.items()if c==1 for k in e));assert len(locked)==80
bits=np.isin(iw,locked);x=np.min(np.linalg.norm(v[:,None,:][:,:,[0,2]]-u[locked][None,:][:,:,[0,2]],axis=2),axis=1);w=np.clip((x-.045)/max(.01,x.max()-.045),0,1)
w=w*w*(3-2*w);w[bits]=0
anchors=np.asarray(json.loads((D/'contact-rim-anchors.json').read_text()))
world=v*np.array(N['scale'])+np.array(N['translation'])
keepout=np.min(np.linalg.norm(world[:,None,:][:,:,[0,2]]-anchors[None,:][:,:,[0,2]],axis=2),axis=1)
atten=np.clip((keepout-.025)/.073,0,1);w*=atten*atten*(3-2*atten)
def normal_delta(mesh,orig):
 def calc(q):
  s=np.zeros(q.shape,'f8')
  w=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
  for i in range(3):np.add.at(s,f[:,i],w)
  lengths=np.linalg.norm(s,axis=1)[:,None];return s/np.maximum(1e-13,lengths)
 a=calc(mesh);o=calc(orig);x=n+(a-o);x/=np.maximum(1e-13,np.linalg.norm(x,axis=1)[:,None]);return x-n
def append(a):
 a=np.asarray(a,dtype='<f4');i=len(J['bufferViews']);j=len(J['accessors'])
 J['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':a.nbytes,'target':34962})
 J['accessors'].append({'bufferView':i,'componentType':5126,'count':len(a),'type':'VEC3','min':a.min(0).tolist(),'max':a.max(0).tolist()})
 data.extend(a.tobytes());return j
d0=np.zeros(v.shape,'f8');d0[:,1]=-.13*w/N['scale'][1]
d1=np.zeros(v.shape,'f8');d1[:,2]=.035*w/N['scale'][2]
assert np.all(d0[bits]==0) and np.all(d1[bits]==0)
assert len(f)==960
P['targets']=[{'POSITION':append(d),'NORMAL':append(normal_delta(v+d,v))}for d in [d0,d1]]
J['meshes'][N['mesh']]['weights']=[0,0];J['meshes'][N['mesh']]['extras']={'targetNames':['NetSag','NetTrail']}
J['buffers'][0]['byteLength']=len(data)
assert data[:len(keep)]==keep
r=json.dumps(J,separators=(',',':')).encode();r+=b' '*(-len(r)%4);out=struct.pack('<4sIII4s',b'glTF',2,28+len(r)+len(data),len(r),b'JSON')+r+struct.pack('<I4s',len(data),b'BIN\0')+data
output.write_bytes(out)
output.with_suffix('.proof.json').write_text(json.dumps({'bagTriangles':len(f),'boundaryFixedWelded':len(locked),'boundaryFixedRaw':int(bits.sum()),'movesOutOfPlane':int(np.sum(w>0)),'sagMaxM':float(-d0[:,1].min()*N['scale'][1]),'trailMaxM':float(d1[:,2].max()*N['scale'][2]),'bytes':len(out),'sha':hashlib.sha256(out).hexdigest(),'stockGeometryAndTexturesByteIdentical':True},indent=2))
