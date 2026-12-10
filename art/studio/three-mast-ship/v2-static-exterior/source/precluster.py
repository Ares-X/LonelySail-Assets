"""Bound Blender memory upstream: component-aware source clustering; fine cells around the existing rig and sail surfaces."""
import argparse,hashlib,json,struct
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from data import extract,accessor

ap=argparse.ArgumentParser()
ap.add_argument('source',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--edges',type=Path,required=True)
a=ap.parse_args()
g,raw=extract(a.source)
assert not g.get('extensionsRequired')
p=g['meshes'][0]['primitives'][0];attr=p['attributes']
X=accessor(g,raw,attr['POSITION']).astype('f8')
N=accessor(g,raw,attr['NORMAL']).astype('f8')
U=accessor(g,raw,attr['TEXCOORD_0']).astype('f8')
F=accessor(g,raw,p['indices']).reshape(-1,3).astype('i4')
assert len(F)==931450 and np.isfinite(X).all()
i,j=F.T[:2];k=F.T[2]
# The un-welded source charts preserve duplicated texture seam vertices.
graph=coo_matrix((np.ones(len(F)*3,dtype='u1'),(np.r_[i,j,k],np.r_[j,k,i])),shape=(len(X),len(X))).tocsr()
nCharts,chart=connected_components(graph,directed=False)
del graph
# Independent welded geometric islands must not merge across narrow gaps.
W,weld=np.unique(np.round(X,7),axis=0,return_inverse=True)
I,J,K=weld[F].T
wconn=coo_matrix((np.ones(len(F)*3,dtype='u1'),(np.r_[I,J,K],np.r_[J,K,I])),shape=(len(W),len(W))).tocsr()
nIslands,ids=connected_components(wconn,directed=False)
del wconn
y=X[:,1];x=np.abs(X[:,0])
levels=np.where(y<-.237,0,np.where(y<-.178,1,np.where(y>.407,4,np.where((y>.265)&(x<.046),3,2)))).astype('i4')
# Keep the observed exterior boundaries at exact source coordinates in all rendered angles.
edge_distance,_=cKDTree(np.load(a.edges)).query(X)
levels[edge_distance<.00193]=4
pitch=np.array([.00582,.00352,.00268,.00177,0.0000001],dtype='f8')[levels]
cells=np.column_stack((np.floor((X+.00131)/pitch[:,None]).astype('i4'),levels,ids[weld]))
# Exact stock crown/pennant points use the original float grid, not averaged visible tips.
bins,which=np.unique(cells,axis=0,return_inverse=True)
weight=np.bincount(which)
geom=np.column_stack([np.bincount(which,weights=v)/weight for v in X.T])
# Keep one common spatial vertex per cell; duplicate only UV/normal records so
# triangles covering adjacent source UV islands still agree on the exact position.
slots,idx=np.unique(np.column_stack((which,chart)),axis=0,return_inverse=True)
weights=np.bincount(idx)
def mean(values):return np.column_stack([np.bincount(idx,weights=v)/weights for v in values.T])
pos=geom[slots[:,0]].astype('<f4');uv=mean(U).astype('<f4');norm=mean(N)
lens=np.linalg.norm(norm,axis=1); bad=lens<.01
if bad.any():
    first=np.full(len(idx),np.iinfo(np.int32).max,dtype='i4')
    np.minimum.at(first,idx,np.arange(len(idx),dtype='i4'));norm[bad]=N[first[:len(slots)][bad]]
    lens=np.linalg.norm(norm,axis=1)
norm=(norm/lens[:,None]).astype('<f4')
tris=idx[F]
d=np.cross(pos[tris[:,1]]-pos[tris[:,0]],pos[tris[:,2]]-pos[tris[:,0]])
good=np.linalg.norm(d,axis=1)>3.e-13
tris=tris[good]
key=np.sort(tris,axis=1)
_,unique=np.unique(key,axis=0,return_index=True)
tris=tris[np.sort(unique)]
assert 70000<len(tris)<475000,len(tris)
used,new=np.unique(tris,return_inverse=True)
tri=new.reshape(-1,3); pos=pos[used];uv=uv[used];norm=norm[used]
fields={attr['POSITION']:pos,attr['NORMAL']:norm,attr['TEXCOORD_0']:uv,
        p['indices']:tri.astype('<u4' if len(pos)>65535 else '<u2')}
view_updates={}
for ai,rows in fields.items():
    ac=g['accessors'][ai]
    ac['count']=int(rows.size if ai==p['indices'] else len(rows))
    ac['byteOffset']=0
    if ai==p['indices']:ac['componentType']=5125 if rows.dtype.itemsize==4 else 5123
    if ai==attr['POSITION']:ac.update(min=rows.min(axis=0).tolist(),max=rows.max(axis=0).tolist())
    view_updates[ac['bufferView']]=rows.tobytes()
at=0;buf=[]
for i,v in enumerate(g['bufferViews']):
    o=v.get('byteOffset',0)
    data=view_updates.get(i,raw[o:o+v['byteLength']])
    pad=(-len(data))%4
    v.update(byteOffset=at,byteLength=len(data),buffer=0)
    buf.append(data+b'\0'*pad);at+=len(data)+pad
g['buffers']=[{'byteLength':at}]
g['asset']['generator']='LonelySail thin-rig-aware static ship source clusters'
q=json.dumps(g,separators=(',',':')).encode();q+=b' '*((-len(q))%4)
out=b'glTF'+struct.pack('<III',2,28+len(q)+at,len(q))+b'JSON'+q+struct.pack('<I',at)+b'BIN\0'+b''.join(buf)
a.out.write_bytes(out)
print(json.dumps(dict(inputTriangles=len(F),coarseTriangles=len(tri),coarseVertices=len(pos),uvCharts=nCharts,weldedIslands=nIslands,preservedOutlineAndMastheadSourceVertices=int((levels==4).sum()),
    bytes=len(out),sha=hashlib.sha256(out).hexdigest()),sort_keys=True))
