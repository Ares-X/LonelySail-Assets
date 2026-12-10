"""Standard decoder-free GLB; rest silhouette stays native, move tail and original paired pectorals for glide trim."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import numpy as np

NAMES=['FlukePitch','PortTrim','StarboardTrim']
SOURCE_SHA='ac10ae45691a01a63305030a82cffd89244b827d28bfbaf6d58c23db2af24a9a'
TAIL_PIVOT=np.array((0.,.017,-.163),dtype='f8')
TRIM_PITCH=.105
FIN_TRIM=.142

def extract(p):
    z=Path(p).read_bytes()
    assert z[:4]==b'glTF'
    size=struct.unpack_from('<I',z,12)[0]
    return json.loads(z[20:20+size]), z[28+size:]

def accessor(j,plane,index):
    a=j['accessors'][index]
    types={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
    dtypes={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}
    m=types[a['type']];dtype=np.dtype(dtypes[a['componentType']])
    def values(i,n,m,dtype,offset=0):
        v=j['bufferViews'][i]
        return np.ndarray((n,m),dtype=dtype,buffer=plane,offset=v.get('byteOffset',0)+offset,
            strides=(v.get('byteStride',m*dtype.itemsize),dtype.itemsize))
    x=values(a['bufferView'],a['count'],m,dtype,a.get('byteOffset',0)).copy() if 'bufferView'in a else np.zeros((a['count'],m),dtype)
    if s:=a.get('sparse'):
        ix=s['indices'];v=s['values'];ids=values(ix['bufferView'],s['count'],1,np.dtype(dtypes[ix['componentType']]),ix.get('byteOffset',0)).ravel()
        x[ids]=values(v['bufferView'],s['count'],m,dtype,v.get('byteOffset',0))
    return x

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def strength(v,axis):
    if axis==0:
        return smooth((-v[:,2]-.163)/.239)
    side=-1. if axis==1 else 1.
    # Soft rooted ownership through ribcage into the visible full pectoral blade.
    w=smooth((v[:,0]*side-.069)/.083)
    return w*smooth((v[:,2]+.081)/.035)*smooth((.251-v[:,2])/.041)

def position(v,axis):
    w=strength(v,axis)
    if axis==0:
        p=v-TAIL_PIVOT
        a=TRIM_PITCH*w
        x,y,z=p.T;c=np.cos(a);s=np.sin(a)
        return np.stack((x,c*y-s*z,s*y+c*z),axis=1)+TAIL_PIVOT
    side=-1. if axis==1 else 1.
    root=np.array((side*.067,-.036,.192))
    x,y,z=(v-root).T;a=FIN_TRIM*side*w;c=np.cos(a);s=np.sin(a)
    return np.stack((c*x-s*y,s*x+c*y,z),axis=1)+root

def poses():
    # Inspection only: coast, dive trim, bank left then right, coast. No cruising tailbeat loop.
    anchors=np.array([[0,0,0,0],[1.0,0,0,0],[3.1,.82,.61,.61],[4.0,.82,.61,.61],
        [5.75,.58,-.49,.74],[7.2,.40,.75,-.57],[8.1,.20,.10,.10],[9.7,0,0,0],[10,0,0,0]],dtype='f8')
    t=np.linspace(0,10,201,dtype='<f4')
    i=np.minimum(np.maximum(np.searchsorted(anchors[:,0],t,side='right')-1,0),len(anchors)-2)
    z=anchors[i];q=anchors[i+1]
    a=smooth((t-z[:,0])/(q[:,0]-z[:,0]))
    w=z[:,1:]+a[:,None]*(q[:,1:]-z[:,1:])
    return t,w.astype('<f4')

def build(src,out):
    j,raw=extract(src)
    assert len(j['nodes'])==1 and len(j['meshes'])==1 and len(j['images'])==1 and not j.get('extensionsRequired')
    assert not j.get('animations') and not j['nodes'][0].get('matrix')
    p=j['meshes'][0]['primitives'][0]
    A=p['attributes']
    xyz=accessor(j,raw,A['POSITION']).astype('f8')
    n=accessor(j,raw,A['NORMAL']).astype('f8')
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    ds=[]
    selected=[]
    for axis in range(3):
        active=np.flatnonzero(strength(xyz,axis)>1.e-9)
        selected.append(len(active)); assert len(active)>=30,len(active)
        d=np.zeros((len(xyz),3),dtype='<f4')
        d[active]=position(xyz[active],axis)-xyz[active]
        delta_n=np.zeros((len(xyz),3),dtype='<f4')
        q=xyz[active]
        eps=5.e-5; delta=np.eye(3)*eps
        # Normals via inverse-transpose of the actual position field, not rotated as rigid.
        J=np.stack([(position(q+a,axis)-position(q-a,axis))/(2*eps)for a in delta],axis=2)
        norm=np.linalg.solve(J.transpose(0,2,1),n[active,:,None])[...,0]
        norm/=np.linalg.norm(norm,axis=1,keepdims=True)
        delta_n[active]=norm-n[active]
        ds.append((d,delta_n))
    raw_views=[]; buffer_size=0
    source_views=j['bufferViews']; j['bufferViews']=[]
    def put(data,origin=None):
        nonlocal buffer_size
        q={k:v for k,v in (origin or {}).items() if k not in ('buffer','byteOffset','byteLength')}
        q.update(buffer=0,byteOffset=buffer_size,byteLength=len(data));pad=(-len(data))%4
        j['bufferViews'].append(q);raw_views.append(data+b'\0'*pad);buffer_size+=len(data)+pad
        return len(j['bufferViews'])-1
    # Texture resize ran before decimation. Copy packed colors, geometry, UVs, and tangents as-is.
    for i,v in enumerate(source_views):
        at=v.get('byteOffset',0); b=raw[at:at+v['byteLength']]
        if i==j['accessors'][A['NORMAL']]['bufferView']:
            b=n.astype('<f4').tobytes()
        assert put(b,v)==i
    def add_access(kind,n,view=None,bounds=None,s=None):
        v={'componentType':5126,'count':n,'type':kind}
        if view is not None:v['bufferView']=view
        if bounds:v.update(min=bounds[0],max=bounds[1])
        if s:v['sparse']=s
        j['accessors'].append(v);return len(j['accessors'])-1
    def sparse(v,is_pos):
        keep=np.flatnonzero(np.max(np.abs(v),axis=1)>1.e-12)
        assert len(keep)>15 and len(v)<65536
        ix=put(keep.astype('<u2').tobytes()); values=put(v[keep].tobytes())
        return add_access('VEC3',len(v),bounds=[v.min(axis=0).tolist(),v.max(axis=0).tolist()]if is_pos else None,
            s={'count':len(keep),'indices':{'bufferView':ix,'componentType':5123},'values':{'bufferView':values}})
    p['targets']=[{'POSITION':sparse(d,True),'NORMAL':sparse(normal,False)} for d,normal in ds]
    j['meshes'][0].update(weights=[0,0,0],extras={'targetNames':NAMES})
    j['nodes'][0]['name']='SymmetricalWhaleSkin'
    time,values=poses()
    i=add_access('SCALAR',len(time),put(time.tobytes()),[[0],[10]])
    o=add_access('SCALAR',values.size,put(values.tobytes()))
    j['animations']=[{'name':'GlideTrimDemo','samplers':[{'input':i,'output':o,'interpolation':'LINEAR'}],
        'channels':[{'sampler':0,'target':{'node':0,'path':'weights'}}]}]
    j['asset']['generator']='LonelySail symmetrical whale v2 glide trim'
    j['buffers']=[{'byteLength':buffer_size}]
    hdr=json.dumps(j,separators=(',',':')).encode();hdr+=b' '*((-len(hdr))%4)
    data=b'glTF'+struct.pack('<III',2,28+len(hdr)+buffer_size,len(hdr))+b'JSON'+hdr+struct.pack('<I',buffer_size)+b'BIN\0'+b''.join(raw_views)
    out.write_bytes(data)
    print(json.dumps({'output':str(out),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'movedVertices':selected,
        'triangles':len(accessor(dict(j,bufferViews=source_views),raw,p['indices']))//3,'peakDeltasM':[float(np.linalg.norm(d,axis=1).max()) for d,_ in ds],
        'materialPrimitives':1,'animated':True},sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('target',type=Path)
    o=p.parse_args()
    build(o.source,o.target)
