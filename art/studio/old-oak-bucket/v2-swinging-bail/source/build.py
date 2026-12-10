from pathlib import Path
import struct,hashlib,json,argparse
import numpy as np

def hinge(raw):
    assert hashlib.sha256(raw).hexdigest()=="f974e115c1deaa8229c9f14e59a5f7b28da8045bcc6cdef701abcf88c576c8c6", "Expected exact official bucket"
    g = dict(cutoff=.42, amountM=.023, axis=[.321,.002])
    r=raw;L=struct.unpack_from('<I',r,12)[0];J=json.loads(r[20:20+L]);B=r[28+L:]
    def read(k,w):
     a=J['accessors'][k];v=J['bufferViews'][a['bufferView']];t=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5122:'<i2'}[a['componentType']])
     return np.ndarray((a['count'],w),dtype=t,buffer=B,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',w*t.itemsize),t.itemsize)).copy()
    def ps(m):
     p=J['meshes'][m]['primitives'][0]
     v=read(p['attributes']['POSITION'],3);f=read(p['indices'],1).reshape(-1,3)
     return v,f
    buf=bytearray(B);base=J['meshes'][0]['primitives'][0]
    V,F=ps(0);body=np.vstack([F[:448],F[518:]]);f=F[448:518]
    idx=np.unique(f);assert set(body.ravel()).isdisjoint(idx)
    asc=J['accessors'][base['attributes']['POSITION']];v=J['bufferViews'][asc['bufferView']]
    ap=np.ndarray((asc['count'],3),dtype='<f4',buffer=buf,offset=v['byteOffset']+asc['byteOffset'],strides=(v['byteStride'],4))
    scale=.23844195058336481;T=.23744195053586736
    Q=V[idx].astype(float)*scale+np.array([0,T,0])
    def smooth(x):
     a=np.clip(x,0,1);return a*a*(3-2*a)
    w=smooth((g['cutoff']-Q[:,1])/(g['cutoff']-.292))*smooth((abs(Q[:,0])-.13)/.047)
    ap[idx,0]+=(np.sign(Q[:,0])*g['amountM']*w/scale).astype('<f4')
    asc['min']=ap.min(0).tolist();asc['max']=ap.max(0).tolist()
    def add(indices):
     arr=indices.astype('<u2').ravel();buf.extend(bytes(-len(buf)%4));o=len(buf);b=arr.tobytes();buf.extend(b)
     a=len(J['bufferViews']);J['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(b),'target':34963})
     k=len(J['accessors']);J['accessors'].append({'bufferView':a,'componentType':5123,'count':len(arr),'type':'SCALAR','min':[int(arr.min())],'max':[int(arr.max())]})
     return {**base,'indices':k}
    J['meshes']=[{'name':'OakBucketOriginalStavesAndTabs','primitives':[add(body)]},{'name':'IronBail','primitives':[add(f)]}]
    y,z=g['axis']
    J['nodes']=[{'name':'OakBucket','children':[1,2]},{'name':'OakBucketFixed','translation':[0,T,0],'scale':[scale]*3,'mesh':0},{'name':'IronBailPivot','translation':[0,y,z],'children':[3],'extras':{'relativeAxis':[1,0,0],'previewDegrees':50}},{'name':'IronBailOriginalProfile','translation':[0,T-y,-z],'scale':[scale]*3,'mesh':1}]
    J['scenes'][0]['nodes']=[0];buf.extend(bytes(-len(buf)%4));J['buffers'][0]['byteLength']=len(buf)
    s=json.dumps(J,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
    G=struct.pack('<4sIII4s',b'glTF',2,28+len(s)+len(buf),len(s),b'JSON')+s+struct.pack('<I4s',len(buf),b'BIN\0')+buf
    return G

def compact(raw):
    L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);inp=raw[28+L:];out=bytearray()
    src=j['bufferViews'];acc=j['accessors'];j['bufferViews']=[];j['accessors']=[]
    def push(data,v):
     out.extend(bytes(-len(out)%4));v=dict(v);v.update(buffer=0,byteOffset=len(out),byteLength=len(data))
     out.extend(data);k=len(j['bufferViews']);j['bufferViews'].append(v);return k
    sizes=[]
    for m in j['meshes']:
     [p]=m['primitives'];a=acc[p['indices']];v=src[a['bufferView']]
     ind=np.frombuffer(inp,dtype='<u2',count=a['count'],offset=v['byteOffset']+a.get('byteOffset',0))
     refs,remap=np.unique(ind,return_inverse=True);base=src[acc[p['attributes']['POSITION']]['bufferView']]
     stride=base['byteStride']
     rows=np.ndarray((int(base['byteLength']/stride),stride),dtype='u1',buffer=inp,offset=base['byteOffset'])[refs]
     rv=push(rows.tobytes(),{'byteStride':stride,'target':34962})
     new={}
     for name,i in p['attributes'].items():
      x=dict(acc[i]);x.update(count=len(refs),bufferView=rv)
      if name=='POSITION':
       q=np.ndarray((len(refs),3),dtype='<f4',buffer=np.ascontiguousarray(rows),offset=x['byteOffset'],strides=(stride,4))
       x.update(min=q.min(0).tolist(),max=q.max(0).tolist())
      n=len(j['accessors']);j['accessors'].append(x);new[name]=n
     p['attributes']=new
     z=remap.astype('<u2');vv=push(z.tobytes(),{'target':34963});p['indices']=len(j['accessors'])
     j['accessors'].append(dict(bufferView=vv,componentType=5123,count=len(z),type='SCALAR',min=[int(z.min())],max=[int(z.max())]))
     sizes.append(len(refs))
    for im in j['images']:
     if im.get('bufferView') is None:continue
     v=src[im['bufferView']];o=v['byteOffset'];im['bufferView']=push(inp[o:o+v['byteLength']],{})
    out.extend(bytes(-len(out)%4));j['buffers'][0]['byteLength']=len(out)
    H=json.dumps(j,separators=(',',':')).encode();H+=b' '*(-len(H)%4)
    G=struct.pack('<4sIII4s',b'glTF',2,28+len(H)+len(out),len(H),b'JSON')+H+struct.pack('<I4s',len(out),b'BIN\0')+out
    return G

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    a.output.write_bytes(compact(hinge(a.input.read_bytes())))
