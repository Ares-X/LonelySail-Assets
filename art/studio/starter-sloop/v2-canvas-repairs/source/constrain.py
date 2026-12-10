import sys, json
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from bind import Asset, sha, EXPECTED, METER
from checks import build_pairs
def solve(A, targets, mode, fixedMeta, symmetric, locked=None):
 # Linear inequality at every YZ overlap corner. The attachment X separation
 # is affine on its exact overlap polygon and in the signed control; both end
 # weights therefore bound all intermediate values exactly.
 mapping=A.copy();count=int(mapping.max()+1)
 target=np.array([np.mean(targets[mapping==i]) for i in range(count)])
 ids,row,vals,rhs=[],[],[],[]
 stats=defaultdict(int)
 reserve=.000022
 def add(I,V,h,k):
  n=len(rhs);ids.extend(I);vals.extend(V);row.extend([n]*len(V));rhs.append(h);stats[k]+=1
 for old,new,records in fixedMeta:
  for i,j,side,wa,wb in records:
   ai=old['f'][i];bi=new['f'][j]
   p=old['p'][ai,0];q=new['p'][bi,0]
   for W,B in zip(wa,wb):
    gap=side*(W@p-B@q)
    if abs(gap)<1e-8 or (gap<0 and not symmetric):continue
    d=float(B@new['d'][0,bi,0])
    aperture=max(0.,abs(float(gap))-reserve)
    targetD=float(W@targets[ai])
    # Keep only potentially active constraints by known admitted [0,.026].
    iv=mapping[ai].tolist()
    if aperture+float(d)<.026000001:
     add(iv,W.tolist(),aperture+float(d),'upper')
    if float(d)-aperture>0:
     add(iv,(-W).tolist(),aperture-float(d),'lower')
 for i,t in enumerate(target):
  add([i,count+i],[1.,-1.],float(t),'fit')
  add([i,count+i],[-1.,-1.],-float(t),'fit')
 c=np.r_[np.zeros(count),np.bincount(mapping)]
 bounds=[(0,.026000000536441803)]*count+[(0,None)]*count
 if locked:
  for i,x in locked.items():bounds[mapping[i]]=(x,x)
 sol=linprog(c,A_ub=coo_matrix((vals,(row,ids)),shape=(len(rhs),count*2)).tocsc(),b_ub=np.array(rhs),
     bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
 if not sol.success: return None,dict(mode=mode,variables=count,constraints=dict(stats),reason=sol.message)
 d=sol.x[:count][mapping]
 return d,dict(mode=mode,variables=count,constraints=dict(stats),largestCorrectionMm=float(np.max(np.abs(d-targets))*METER*1000),p95CorrectionMm=float(np.quantile(np.abs(d-targets),.95)*METER*1000))
def main():
 orig=Asset(sys.argv[1]);m=Asset(sys.argv[2]);expected=sha(orig.raw);assert expected==EXPECTED
 proof=json.loads(Path(sys.argv[3]).read_text());D=proof['details']
 a,b,c=m.mesh();wt=[]
 patch_pairs=build_pairs(b,a,'patch→canvas')
 dp,info=solve(np.arange(len(b['p'])),b['d'][0,:,0],'patch',[(b,a,patch_pairs)],True)
 print(info);wt.append(info)
 if dp is None:return 2
 b['d'][0,:,0]=dp;b['d'][1,:,0]=-dp
 # The same saddle should follow wherever it actually sits; fit to new
 # bi-/tri-affine support using fixed patch deltas, not earlier unconstrained deltas.
 copies=c['d'][0,:,0].copy()
 for s in D['saddle']:
  v=s['correctedAnchor']; q=s['vertex']
  if v:copies[q]=np.array(v['w'])@dp[v['ids']]
 fs=[i for f in D['freeFibres'] for i in f['vertices']]
 marks=np.zeros(len(c['p']),bool);marks[fs]=True
 # Preserve all fray deltas byte-identical to the exact shipped draft.
 # Their original motion includes small crossed roots; fixing them would
 # destabilize thin unsplit ribbons, so this candidate is only the repairs.
 existing=orig.mesh()[2]['d'][0,:,0]
 copies[marks]=existing[marks]
 saddle_c=build_pairs(c,a,'saddle→canvas');saddle_p=build_pairs(c,b,'saddle→patch')
 lock={int(i):float(copies[i]) for i in np.flatnonzero(marks)}
 d,info=solve(np.arange(len(c['p'])),copies,'saddle constrained; original fringe verbatim',[(c,a,saddle_c),(c,b,saddle_p)],True,lock)
 print(info);wt.append(info)
 if d is None:return 4
 c['d'][0,:,0]=d;c['d'][1,:,0]=-d
 for mesh in [b,c]:
  for k,t in enumerate(mesh['prim']['targets']):
   i=t['POSITION'];v=m.array(i);v[:]=mesh['d'][k]
   m.j['accessors'][i]['min']=v.min(0).tolist();m.j['accessors'][i]['max']=v.max(0).tolist();del v
 m.write(sys.argv[4])
 changed=np.frombuffer(bytes(m.bin),dtype='u1')!=np.frombuffer(bytes(orig.bin),dtype='u1')
 expectedmodified=np.zeros_like(changed)
 for mesh in [b,c]:
  for t in mesh['prim']['targets']:
   o,d,n,k=m.acc_info(t['POSITION']);expectedmodified[o:o+d.itemsize*n*k]=True
 assert not np.any(changed&~expectedmodified)
 proof['fringePreservedByteExact']=True;proof['slipConstraints']=wt;proof['newSha']=sha(Path(sys.argv[4]).read_bytes());proof['changedBinaryBytes']=int(changed.sum());proof['bytes']=len(Path(sys.argv[4]).read_bytes())
 Path(sys.argv[5]).write_text(json.dumps(proof,indent=2)+'\n')
 print(proof['newSha'])
 return 0
if __name__=='__main__':sys.exit(main())
