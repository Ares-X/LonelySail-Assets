"""Minimal checked GLB accessor and texture handling for this asset."""
import json,struct
from pathlib import Path
import numpy as np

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

