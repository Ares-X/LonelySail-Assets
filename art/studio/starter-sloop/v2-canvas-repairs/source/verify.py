import json,sys,math,itertools
from pathlib import Path
import numpy as np
from bind import Asset,EXPECTED,METER,sha,Projection
def area(v):return .5*abs(sum(np.cross(v[i],v[(i+1)%len(v)]) for i in range(len(v))))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def clip(a,b):
 # All overlaps are in YZ: every authored morph has exactly zero YZ displacement.
 sign=1 if cross(b[1]-b[0],b[2]-b[0])>=0 else -1
 c=list(a)
 for i in range(3):
  u,w=b[i],b[(i+1)%3]-b[i]
  if not c:return c
  vals=[sign*cross(w,p-u) for p in c];d=[]
  for j,p in enumerate(c):
   k=(j+1)%len(c);v,t=vals[j],vals[k];q=c[k]
   if v>=-1e-12:d.append(p)
   if (v<-1e-12)!=(t<-1e-12):
    lambda_=v/(v-t);d.append(p+lambda_*(q-p))
  c=d
 return np.array(c)
def weights(t,q):
 A=np.linalg.inv(np.stack([t[1]-t[0],t[2]-t[0]],axis=1))
 uv=(q-t[0])@A.T
 return np.c_[1-uv[:,0]-uv[:,1],uv]
def build_pairs(a,b,kind):
 P=a['p'][a['f']];Q=b['p'][b['f']];X=P[:,:,1:];Y=Q[:,:,1:]
 minY=Y.min(axis=1);maxY=Y.max(axis=1);out=[]
 for i,T in enumerate(X):
  if abs(cross(T[1]-T[0],T[2]-T[0]))<1e-12:continue
  s=1 if a['n'][a['f'][i],0].mean()>0 else -1
  keep=np.logical_and(np.all(minY<T.max(axis=0)+1e-10,axis=1),np.all(maxY>T.min(axis=0)-1e-10,axis=1))
  if kind=='saddle→patch':
   keep&=(np.sign(b['n'][b['f'],0].mean(axis=1))==s)
  if kind.startswith('saddle') and a['c'][a['f'][i],0].mean()<.35:continue
  if kind.startswith('fray') and a['c'][a['f'][i],0].mean()>=.35:continue
  for j in np.flatnonzero(keep):
   if abs(cross(Y[j,1]-Y[j,0],Y[j,2]-Y[j,0]))<1e-12:continue
   poly=clip(T,Y[j])
   if len(poly)<3 or .5*abs(sum(cross(poly[k],poly[(k+1)%len(poly)]) for k in range(len(poly))))<1e-12:continue
   out.append((i,j,s,weights(T,poly),weights(Y[j],poly)))
 return out
def edges(m):
 f=m['f'];e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]],axis=0)
 return np.unique(np.sort(e,axis=1),axis=0)
def clearance(m1,m2,records,name):
 r0=[];o=[];n=[];info=[];hom=[]
 old,version=m1;bo,bv=m2;aspect=1e-8 
 for i,j,s,wi,wj in records:
  a=old['f'][i];b=bo['f'][j]
  rest=s*(wi@old['p'][a,0]-wj@bo['p'][b,0])
  do=s*(wi@old['d'][0,a,0]-wj@bo['d'][0,b,0])
  dn=s*(wi@version['d'][0,a,0]-wj@bv['d'][0,b,0])
  r0.extend(rest.tolist());o.extend(do.tolist());n.extend(dn.tolist());info.extend([(i,j)]*len(rest));hom.extend([bool(np.min(rest)>1e-8 or np.max(rest)<-1e-8)]*len(rest))
 rest=np.array(r0);base=np.array(o);new=np.array(n);idn=np.array(info)
 base_changed=(rest>aspect)&(rest-np.abs(base)<-aspect)
 new_changed=(rest>aspect)&(rest-np.abs(new)<-aspect)
 # Fractions computed at the exact overlap polygon vertices for all linear X.
 maxchange=lambda h:float(np.max(np.abs(h))*METER*1000)
 planes=lambda h:float(np.min(rest-np.abs(h))*METER*1000)
 bad=list(map(tuple,idn[new_changed].tolist()))
 bothBase=(np.abs(rest)>aspect)&(np.abs(rest)-np.abs(base)<-aspect)
 bothNew=(np.abs(rest)>aspect)&(np.abs(rest)-np.abs(new)<-aspect)
 def pair_total(ids):return len(set(map(tuple,idn[ids].tolist())))
 homogeneous=np.asarray(hom,bool)

 return dict(projectedTrianglePairs=len(records),testPlaneVertices=len(rest),restGlobalMinSignedClearMm=float(rest.min()*METER*1000),originalMinSignedAcrossWeightsMm=planes(base),boundMinSignedAcrossWeightsMm=planes(new),originalNewCrossingVertices=int(base_changed.sum()),boundNewCrossingVertices=int(new_changed.sum()),originalNewCrossingTriPairs=len(set(map(tuple,idn[base_changed].tolist()))),boundNewCrossingTriPairs=len(set(bad)),problemPairs=sorted(set(bad))[:20],eitherSideOriginal=pair_total(bothBase),eitherSideBound=pair_total(bothNew),initiallyDisjointOriginal=pair_total(bothBase&homogeneous),initiallyDisjointBound=pair_total(bothNew&homogeneous),originalMaxAbsoluteDriftMm=maxchange(base),boundMaxAbsoluteDriftMm=maxchange(new))
def nearest(points,tri):
 a,b,c=tri[:,0],tri[:,1],tri[:,2];u=b-a;v=c-a;cross_=np.cross(u,v);norm=np.linalg.norm(cross_,axis=1);norm[norm<1e-14]=np.inf; normal=cross_/norm[:,None];res=[]
 denom=np.sum(cross_**2,axis=1);good=denom>1e-24
 for x in np.array_split(points, max(1,(len(points)+31)//32),axis=0):
  p=x[:,None,:]
  q=p-a[None];height=np.sum(q*normal[None],axis=2);w=q-height[...,None]*normal[None]
  t=np.zeros((len(x),len(a)));s=t.copy()
  t[:,good]=np.sum(np.cross(w[:,good],v[None,good])*cross_[None,good],axis=2)/denom[None,good]
  s[:,good]=np.sum(np.cross(u[None,good],w[:,good])*cross_[None,good],axis=2)/denom[None,good]
  best=np.where(good[None]&(t>=0)&(s>=0)&(t+s<=1),height**2,np.inf)
  for A,B in ((a,b),(b,c),(c,a)):
   edge=B-A; t=np.clip(np.sum((p-A[None])*edge[None],axis=2)/np.maximum(np.sum(edge**2,axis=1)[None],1e-30),0,1)
   best=np.minimum(best,np.sum((A[None]+t[...,None]*edge[None]-p)**2,axis=2))
  res.extend((np.min(best,axis=1)**.5).tolist())
 return np.asarray(res)
def pos(m,k):return m['p']+m['d'][0]*k
def measure(m,k):
 a,b,c=m;cloth=pos(a,k)[a['f']];patch=pos(b,k)[b['f']];P=pos(b,k);Q=pos(c,k)
 d=nearest(P,cloth)*METER*1000;s=nearest(Q,np.concatenate([cloth,patch],axis=0))*METER*1000
 fn=lambda x:dict(zip(['p50','p95','max'],map(float,np.quantile(x,[.5,.95,1]))))
 return dict(patch=fn(d),saddle=fn(s[c['c'][:,0]>=.35]),frayTipsAndRoots=fn(s[c['c'][:,0]<.35]))
def shape(old,new,idx):
 base=old[idx];final=new[idx];E=edges(base);F=base['f'];P=base['p'];distance0=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1)
 base_n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);a0=np.linalg.norm(base_n,axis=1)
 a0[a0<1e-16]=1
 results=[]
 for m in [base,final]:
  allrat=[];amin=10;flips=0
  for k in np.linspace(-1,1,161):
   p=pos(m,k);a=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]])
   amin=min(amin,(np.linalg.norm(a,axis=1)/a0).min());flips+=int(np.sum(np.sum(a*base_n,axis=1)<0))
   t=np.linalg.norm(p[E[:,0]]-p[E[:,1]],axis=1)/distance0
   allrat.extend(t.tolist())
  results.append(dict(edgeRatioMin=float(min(allrat)),edgeRatioMax=float(max(allrat)),minAreaRatio=float(amin),negativeNormalDotCounts=flips))
 return dict(original=results[0],bound=results[1])
o=Asset(sys.argv[1]);a=Asset(sys.argv[2]);assert sha(o.raw)==EXPECTED
base=o.mesh();new=a.mesh();details=json.loads(Path(sys.argv[3]).read_text())['details']
for i in (0,1,2):
 assert np.array_equal(new[i]['d'][0],-new[i]['d'][1]) and not np.any(new[i]['d'][:,:,1:])
 assert np.array_equal(new[i]['p'],base[i]['p'])
# Exact on authored support: base/patch/stitch surface-relative x lift linearity.
def drift(z,left,d1,d2):
 v=z[left]
 o=np.sum(d2[:,v['ids'],0]*np.array(v['w'])[None,:],axis=1)
 return float(np.max(np.abs(d1[:,z['vertex'],0]-o)))*METER*1000
PAnchor=max(drift(x,'anchor',new[1]['d'],new[0]['d']) for x in details['patch'])
SAnchor=max(drift(x,'correctedAnchor' if x['owner']=='patch' else 'baseAnchor',new[2]['d'],new[1 if x['owner']=='patch' else 0]['d']) for x in details['saddle'])
fray_idxs=[i for f in details['freeFibres'] for i in f['vertices']]; fringe_preserved=np.array_equal(new[2]['d'][:,fray_idxs].astype('<f4').view('u4'),base[2]['d'][:,fray_idxs].astype('<f4').view('u4'))
free=max(np.ptp(new[2]['d'][:,f['vertices'],0],axis=1).max() for f in details['freeFibres'])*METER*1000
pairs={}
for tag,i,j in [('patch→canvas',1,0),('saddle→canvas',2,0),('saddle→patch',2,1),('fray→canvas',2,0)]:
 hits=build_pairs(base[i],base[j],tag);pairs[tag]=clearance((base[i],new[i]),(base[j],new[j]),hits,tag)
summary=dict(model=sha(a.raw),signedGlobalWeights=[-1,1],posedNearestGapsMm={str(float(k)):dict(original=measure(base,k),bound=measure(new,k)) for k in np.linspace(-1,1,9)},analyticProjectionClearance=pairs,maxConservativeDeviationFromAuthoredLiftMm=dict(patch=PAnchor,saddle=SAnchor,freeRelative=free),originalFringeMotionRetainedByteExact=fringe_preserved,signedGeometryShapes={str(k):shape(base,new,k) for k in (1,2)})
Path(sys.argv[4]).write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='posedNearestGapsMm'},indent=2))

assert fringe_preserved
assert all(pairs[k]['eitherSideBound']==0 for k in ('patch→canvas','saddle→canvas','saddle→patch'))
assert pairs['fray→canvas']['eitherSideBound']==pairs['fray→canvas']['eitherSideOriginal']
assert all(summary['signedGeometryShapes'][str(k)]['bound']['negativeNormalDotCounts']==0 for k in (1,2))
