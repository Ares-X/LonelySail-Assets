"""Measure the remaining unnatural planar crop area, not a silhouette-only claim."""
import math, json, struct
import numpy as np
from pathlib import Path
def stream(path,slot,n):
 raw=Path(path).read_bytes();l=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+l]);bin=raw[28+l:];p=d['meshes'][0]['primitives'][0]
 i=p['indices'] if slot=='index' else p['attributes'][slot]
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]);off=v.get('byteOffset',0)+a.get('byteOffset',0)
 return np.ndarray((a['count'],n),dt,buffer=bin,offset=off,strides=(v.get('byteStride',dt.itemsize*n),dt.itemsize))
planes=[(-1.,0.,.4768),(0.,-1.,.4555),(0.,1.,.4564),(-.6779,-.7352,.4565)]
def test(path):
 t=stream(path,'POSITION',3)[stream(path,'index',1).reshape(-1,3)]
 q=t.mean(1)
 v=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); area=np.linalg.norm(v,axis=1)*.5;n=v/np.maximum(2*area[:,None],1e-16)
 h=[]
 for a,b,p in planes:
  plane=q[:,0]*a+q[:,2]*b-p
  m=(np.abs(plane)<.0065)&(n[:,0]*a+n[:,2]*b>.997)&(q[:,1]>-.261)&(q[:,1]<.184)&(q[:,0]<.315)
  h.append(float(np.sum(area[m])))
 return h
files=['source-geometry.glb','model.glb','model-lod.glb']
result={f:test(f) for f in files}
result['relativeFlatArea']={f:list((np.array(result[f])/np.maximum(np.array(result[files[0]]),1e-8)).astype(float)) for f in files[1:]}
Path('exterior-area-proof.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
