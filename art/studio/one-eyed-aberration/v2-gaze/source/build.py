"""Standard decoder-free GLB; preserve exact v1 surface, moving only the fused corneal patch."""
import argparse
import hashlib
import io
import json
import struct
from pathlib import Path
import numpy as np
from PIL import Image

PIVOT=np.array((.40239667,.06810206,.00529734), dtype='f8')
NAMES=['CorneaYaw','CorneaPitch']
SOURCE_SHA='1f0e8dd1d5fef9252d7d69d04f47d8203bdc35c52ac08bae1c52af4c66065bbe'
# Analytic angle, in rad. Each checked signed pose is allowed only in unit weight disk at runtime.
YAW=.095
PITCH=.078
CENTRE_R=.035
FIXED_R=.078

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

def strength(v):
    r=np.linalg.norm(v[:,1:]-PIVOT[1:],axis=1)
    return smooth((FIXED_R-r)/(FIXED_R-CENTRE_R))*smooth((v[:,0]-.463)/.016)

def dest(v):
    return np.stack((-v[:,2],v[:,1],v[:,0]),axis=1)

def position(v,axis):
    w=strength(v)
    mag=w*(YAW if axis==0 else PITCH)
    c=np.cos(mag); s=np.sin(mag);p=v-PIVOT
    x,y,z=p.T
    q=np.stack((c*x+s*z,y,c*z-s*x)if axis==0 else(c*x-s*y,c*y+s*x,z),axis=1)
    return q+PIVOT

def poses():
    # 9s built-in survey: pause to hold a direction between eased eye drifts; returns to neutral.
    anchors=np.array([[0,0,0],[.7,0,0],[1.65,-.79,.16],[2.55,-.79,.16],
        [3.50,.68,.12],[4.40,.68,.12],[5.35,.08,-.59],[6.20,.08,-.59],
        [7.1,-.18,.61],[7.8,-.18,.61],[8.7,0,0],[9.0,0,0]],dtype='f8')
    t=np.linspace(0,9,163,dtype='<f4')
    i=np.minimum(np.maximum(np.searchsorted(anchors[:,0],t,side='right')-1,0),len(anchors)-2)
    z=anchors[i];q=anchors[i+1]
    a=smooth((t-z[:,0])/(q[:,0]-z[:,0]))
    w=z[:,1:]+a[:,None]*(q[:,1:]-z[:,1:])
    return t,w.astype('<f4')

def build(src,out,size):
    j,raw=extract(src)
    assert len(j['nodes'])==1 and len(j['meshes'])==1 and len(j['images'])==3 and not j.get('extensionsRequired')
    assert not j.get('animations') and not j['nodes'][0].get('matrix')
    p=j['meshes'][0]['primitives'][0]
    A=p['attributes']
    xyz=accessor(j,raw,A['POSITION']).astype('f8')
    n=accessor(j,raw,A['NORMAL']).astype('f8')
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    ds=[]
    active=np.flatnonzero(strength(xyz)>1.e-9)
    assert len(active)>=20,len(active)
    for axis in range(2):
        d=np.zeros((len(xyz),3),dtype='<f4')
        d[active]=dest(position(xyz[active],axis)-xyz[active])
        delta_n=np.zeros((len(xyz),3),dtype='<f4')
        q=xyz[active]
        eps=5.e-5; delta=np.eye(3)*eps
        # Normals via inverse-transpose of the actual position field, not rotated as rigid.
        J=np.stack([(position(q+a,axis)-position(q-a,axis))/(2*eps)for a in delta],axis=2)
        norm=np.linalg.solve(J.transpose(0,2,1),n[active,:,None])[...,0]
        norm/=np.linalg.norm(norm,axis=1,keepdims=True)
        delta_n[active]=dest(norm-n[active])
        ds.append((d,delta_n))
    raw_views=[]; buffer_size=0
    source_views=j['bufferViews']; j['bufferViews']=[]
    def put(data,origin=None):
        nonlocal buffer_size
        q={k:v for k,v in (origin or {}).items() if k not in ('buffer','byteOffset','byteLength')}
        q.update(buffer=0,byteOffset=buffer_size,byteLength=len(data));pad=(-len(data))%4
        j['bufferViews'].append(q);raw_views.append(data+b'\0'*pad);buffer_size+=len(data)+pad
        return len(j['bufferViews'])-1
    images={im['bufferView']:im for im in j['images']}
    for i,v in enumerate(source_views):
        at=v.get('byteOffset',0); b=raw[at:at+v['byteLength']]
        if i in images:
            img=Image.open(io.BytesIO(b)).convert('RGB')
            img.thumbnail((size,size),Image.Resampling.LANCZOS)
            t=io.BytesIO()
            quality=93 if images[i]['name'].lower().startswith('normal') else 92
            img.save(t,'JPEG',quality=quality,subsampling=0,optimize=True)
            b=t.getvalue(); images[i]['mimeType']='image/jpeg'
        elif i==j['accessors'][A['POSITION']]['bufferView']:
            b=dest(xyz).astype('<f4').tobytes()
        elif i==j['accessors'][A['NORMAL']]['bufferView']:
            b=dest(n).astype('<f4').tobytes()
        elif 'TANGENT' in A and i==j['accessors'][A['TANGENT']]['bufferView']:
            tangent=accessor(dict(j,bufferViews=source_views),raw,A['TANGENT'])
            tangent[:,:3]=dest(tangent[:,:3])
            b=tangent.astype('<f4').tobytes()
        assert put(b,v)==i
    p0=j['accessors'][A['POSITION']]
    p0['min']=dest(xyz).min(axis=0).tolist()
    p0['max']=dest(xyz).max(axis=0).tolist()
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
    j['meshes'][0].update(weights=[0,0],extras={'targetNames':NAMES})
    j['nodes'][0]['name']='AberrationSkin'
    time,values=poses()
    i=add_access('SCALAR',len(time),put(time.tobytes()),[[0],[9]])
    o=add_access('SCALAR',values.size,put(values.tobytes()))
    j['animations']=[{'name':'Survey','samplers':[{'input':i,'output':o,'interpolation':'LINEAR'}],
        'channels':[{'sampler':0,'target':{'node':0,'path':'weights'}}]}]
    j['asset']['generator']='LonelySail one-eyed aberration v2 corneal rig'
    j['buffers']=[{'byteLength':buffer_size}]
    hdr=json.dumps(j,separators=(',',':')).encode();hdr+=b' '*((-len(hdr))%4)
    data=b'glTF'+struct.pack('<III',2,28+len(hdr)+buffer_size,len(hdr))+b'JSON'+hdr+struct.pack('<I',buffer_size)+b'BIN\0'+b''.join(raw_views)
    out.write_bytes(data)
    print(json.dumps({'output':str(out),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'movedVertices':len(active),
        'triangles':len(accessor(dict(j,bufferViews=source_views),raw,p['indices']))//3,'peakDeltasM':[float(np.linalg.norm(d,axis=1).max()) for d,_ in ds],
        'materialPrimitives':1,'imagesResolution':size,'animated':True},sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('target',type=Path);p.add_argument('--size',type=int,choices=[512,1024,2048],required=True)
    o=p.parse_args()
    build(o.source,o.target,o.size)
