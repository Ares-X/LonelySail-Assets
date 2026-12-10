#!/usr/bin/env python3
"""Bind authored repair clothing in X only; the immutable actual canvas is already X-only morphing."""
import argparse, hashlib, json, math, struct
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
EXPECTED='41034c6c1c1a4d38b0ea2ceb030ad41717e442c4682e6397b9268c86228e0b2f'
METER=7.003419638495359
def sha(b): return hashlib.sha256(b).hexdigest()
class Asset:
 def __init__(self,path):
  self.raw=Path(path).read_bytes()
  assert self.raw[:4]==b'glTF' and struct.unpack_from('<I',self.raw,4)[0]==2
  k=struct.unpack_from('<I',self.raw,12)[0];self.j=json.loads(self.raw[20:20+k]);self.bin=bytearray(self.raw[28+k:])
 def acc_info(self,i):
  a=self.j['accessors'][i];v=self.j['bufferViews'][a['bufferView']]
  d=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]);k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
  assert not a.get('sparse') and 'byteStride' not in v
  return (v.get('byteOffset',0)+a.get('byteOffset',0),d,a['count'],k)
 def array(self,i):
  o,d,n,k=self.acc_info(i);return np.frombuffer(self.bin,dtype=d,count=n*k,offset=o).reshape((-1,k))
 def write(self,out):
  j=json.dumps(self.j,separators=(',',':')).encode(); j+=b' '*((-len(j))%4)
  chunk=struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(self.bin),b'BIN\0')+self.bin
  Path(out).write_bytes(struct.pack('<4sII',b'glTF',2,12+len(chunk))+chunk)
 def mesh(self):
  prim=self.j['meshes'][2]['primitives']
  assert self.j['meshes'][2]['extras']['targetNames']==['WindPort','WindStarboard']
  return [
   dict(prim=t,p=self.array(t['attributes']['POSITION']).astype(float),n=self.array(t['attributes']['NORMAL']).astype(float),
      c=self.array(t['attributes']['COLOR_0']).astype(float),f=self.array(t['indices']).ravel().reshape(-1,3),
      uv=self.array(t['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in t['attributes'] else None,
      d=np.stack([self.array(g['POSITION']).astype(float) for g in t['targets']])) for t in prim
  ]
class Projection:
 def __init__(self,points,face):
  self.face=face; self.a=points[face]; q=self.a[:,:,1:];self.o=q[:,0]
  self.e=q[:,1]-self.o;self.f=q[:,2]-self.o
  D=self.e[:,0]*self.f[:,1]-self.e[:,1]*self.f[:,0]
  self.valid=np.abs(D)>1e-13;self.D=np.where(self.valid,D,1)
 def hit(self,p,side,row_mask=None,target=None,signed_range=None):
  r=p[1:]-self.o
  u=(r[:,0]*self.f[:,1]-r[:,1]*self.f[:,0])/self.D
  v=(self.e[:,0]*r[:,1]-self.e[:,1]*r[:,0])/self.D
  w=np.stack([1-u-v,u,v],axis=1)
  good=self.valid & (w.min(axis=1)>=-2e-6)
  if row_mask is not None:good&=row_mask
  x=np.sum(self.a[:,:,0]*w,axis=1)
  if signed_range is not None:
   q=(p[0]-x)*side;good&=(q>=signed_range[0])&(q<=signed_range[1])
  ids=np.flatnonzero(good)
  if not len(ids):return None
  # The original source chose the outermost layer. If the exact authored X is
  # available, require that layer via its lift; do not silently choose an inner cloth.
  i=ids[np.argmax(x[ids]*side)]
  if target is not None and abs(x[i]-target)>3e-5:return None
  return {'i':int(i),'ids':self.face[i].tolist(),'w':w[i].tolist(),'x':float(x[i]),'offset':float((p[0]-x[i])*side)}
def lift(hit,d):return np.sum(d[:,hit['ids'],:]*np.array(hit['w'])[None,:,None],axis=1)
def groups(F,n):
 root=list(range(n))
 def find(i):
  while root[i]!=i:
   root[i]=root[root[i]];i=root[i]
  return i
 for a,b,c in F:
  a=find(a)
  for t in (b,c): root[find(t)]=a
 out=defaultdict(list)
 for i in range(n):out[find(i)].append(i)
 return list(out.values())
def bind(f,m):
 main,patch,stitch=m
 # Preserve original +/- signed physics weighting exactly.
 assert np.array_equal(main['d'][0],-main['d'][1]) and not np.any(main['d'][:,:,1:])
 src=Projection(main['p'],main['f']);patch_proj=Projection(patch['p'],patch['f'])
 dp=np.zeros_like(patch['d']);dt=np.zeros_like(stitch['d']);patchbind=[];stitchbind=[];frayed=[]
 side_patch=np.sign(patch['n'][:,0]);side_thread=np.sign(stitch['n'][:,0]);
 for i,((x,y,z),(u,v),side) in enumerate(zip(patch['p'],patch['uv'],side_patch)):
  raised=.00165+.00052*math.sin(math.pi*u)*math.sin(math.pi*v)
  hit=src.hit(patch['p'][i],side,target=x-raised*side)
  assert hit is not None,('patch authored support missing',i,(x,y,z),side,raised)
  dp[:,i]=lift(hit,main['d'])
  patchbind.append(dict(vertex=i,side=int(side),raised=raised,anchor=hit))
 for i,(p,side,c) in enumerate(zip(stitch['p'],side_thread,stitch['c'])):
  if c[0]<.35:continue # explicitly the separate torn-edge fibre ribbons
  normal=src.hit(p,side,target=p[0]-.0032*side)
  assert normal is not None,('saddle stitch authored support missing',i,p,side)
  over_patch=patch_proj.hit(p,side,row_mask=np.all(side_patch[patch['f']]==side,axis=1),signed_range=(.00067,.00165))
  if over_patch:
   dt[:,i]=lift(over_patch,dp)
  else:
   dt[:,i]=lift(normal,main['d'])
  stitchbind.append(dict(vertex=i,side=int(side),baseAnchor=normal,correctedAnchor=over_patch,owner='patch' if over_patch else 'canvas'))
 for g in groups(stitch['f'],len(stitch['p'])):
  c=stitch['c'][g,0]; side=side_thread[g[0]]
  assert np.all(side_thread[g]==side)
  if c.min()>.35:continue
  assert c.max()<.35 and len(g)==4
  roots=[]
  for i in g:
   hit=src.hit(stitch['p'][i],side,signed_range=(.00015,.00081))
   if hit:roots.append((i,hit))
  assert len(roots)==2,('unresolved or mixed-side tear fiber anchors',g,roots)
  # Keep every free strand's four relative points rigid, never sample fabric across the tear.
  averaged=np.mean([lift(hit,main['d']) for _,hit in roots],axis=0)
  for i in g:dt[:,i]=averaged
  frayed.append(dict(vertices=g,side=int(side),rootBindings=[dict(vertex=i,anchor=h) for i,h in roots]))
 return [dp,dt],dict(patch=patchbind,saddle=stitchbind,freeFibres=frayed)
def main():
 p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');p.add_argument('proof');a=p.parse_args()
 f=Asset(a.source);assert sha(f.raw)==EXPECTED
 M=f.mesh();before=bytes(f.bin);positions,proof=bind(f,M);changed=[]
 for mesh,d in zip(M[1:],positions):
  for tar,dd in zip(mesh['prim']['targets'],d):
   i=tar['POSITION'];o,typ,n,k=f.acc_info(i);v=f.array(i)
   assert typ==np.dtype('<f4') and k==3 and not np.any(dd[:,1:]) and np.all(np.abs(dd[:,0])<=.026000001)
   v[:]=dd
   f.j['accessors'][i]['min']=np.min(v,axis=0).tolist();f.j['accessors'][i]['max']=np.max(v,axis=0).tolist()
   changed.append((i,o,n*k*4))
   del v
 allowed=np.zeros(len(before),bool)
 for _,o,n in changed:allowed[o:o+n]=True
 unique=np.frombuffer(before,dtype='u1')!=np.frombuffer(f.bin,dtype='u1')
 assert not np.any(unique&~allowed)
 f.write(a.output);out=Asset(a.output);new=out.mesh()
 assert np.array_equal(M[0]['d'],new[0]['d'])
 for original,newPart in zip(M,new):
  for k in ('p','n','c','f','uv'):assert np.array_equal(original[k],newPart[k])
 result=dict(originalSha=EXPECTED,newSha=sha(out.raw),bytes=len(out.raw),changedAccessors=[t[0] for t in changed],changedBinaryBytes=int(unique.sum()),details=proof)
 Path(a.proof).write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(dict(summary=result['newSha'],patch=len(proof['patch']),saddle=len(proof['saddle']),saddle_patch=sum(p['owner']=='patch' for p in proof['saddle']),frayed=len(proof['freeFibres']),changed=result['changedBinaryBytes'])))
if __name__=='__main__':main()
