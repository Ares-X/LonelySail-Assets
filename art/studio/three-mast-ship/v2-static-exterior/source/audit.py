"""Run exact outline, fine-line, and mast-corridor evidence on source and shipping raster geometry."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rig_profiles import base,scan,ANGLES,H_VALUES,Y_VALUES
p=argparse.ArgumentParser()
for n in ('expanded','candidate','out'):p.add_argument(n,type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
source,origF,O=base(a.expanded)
candidate,F,C=base(a.candidate)
assert len(origF)==931450 and np.isfinite(candidate).all()
G=np.cross(candidate[F[:,1]]-candidate[F[:,0]],candidate[F[:,2]]-candidate[F[:,0]])
zero=int((np.linalg.norm(G,axis=1)<2e-13).sum())
assert not zero
def dilate(v):
    P=np.pad(v,1)
    return np.logical_or.reduce([P[i:i+v.shape[0],j:j+v.shape[1]]for i in range(3)for j in range(3)])
ranges={'foremastCorridor':((.192,.269),(-.177,.161)),
 'mainmastCorridor':((-.046,.061),(-.177,.417)),
 'aftmastCorridor':((-.388,-.242),(-.177,.127))}
meta={};masts={}
for angle in ANGLES:
    o,lines=scan(O,angle);c,_=scan(C,angle)
    inter=int((o&c).sum());union=int((o|c).sum()); count=int(lines.sum())
    cover=dilate(c); anyD=dilate(o)
    top=Y_VALUES[(o.any(axis=1)).nonzero()[0][-1]]
    top2=Y_VALUES[(c.any(axis=1)).nonzero()[0][-1]]
    meta[str(angle)]=dict(exactRigMaskIoU=inter/union,retainedThinMaskFraction=float((lines&cover).sum()/count),
        retainedOriginalMaskFraction=float((o&cover).sum()/o.sum()),
        newOutsideOnePitch=int((c&~anyD).sum()),sourceThinCells=count,
        stockVisiblePeakY=float(top),candidateVisiblePeakY=float(top2))
    if angle==0:
        for key,((z0,z1),(y0,y1))in ranges.items():
            at=(Y_VALUES>y0)&(Y_VALUES<y1);s=(H_VALUES>z0)&(H_VALUES<z1)
            q=o[np.ix_(at,s)].any(axis=1);x=cover[np.ix_(at,s)].any(axis=1)
            masts[key]=dict(stockVisibleRows=int(q.sum()),retainedRows=int((q&x).sum()),testedRows=int(at.sum()),
                ZSpanM=[z0,z1],YSpanM=[y0,y1])
report=dict(sourceExpandedSha256=hashlib.sha256(a.expanded.read_bytes()).hexdigest(),
  candidateSha256=hashlib.sha256(a.candidate.read_bytes()).hexdigest(),triangles=len(F),candidateVertices=len(candidate),
  zeroAreaFaces=zero,views=meta,mastCorridors=masts,screenGridHorizontalCells=len(H_VALUES),
  screenGridVerticalCells=len(Y_VALUES),verticalStepM=float(Y_VALUES[1]-Y_VALUES[0]),
  horizontalStepM=float(H_VALUES[1]-H_VALUES[0]),
  sourceBounds=[source.min(axis=0).tolist(),source.max(axis=0).tolist()],
  candidateBounds=[candidate.min(axis=0).tolist(),candidate.max(axis=0).tolist()])
print(json.dumps(report,sort_keys=True));a.out.write_text(json.dumps(report,indent=2)+'\n')
assert all(v['exactRigMaskIoU']>.946 and v['retainedThinMaskFraction']>.946 and v['retainedOriginalMaskFraction']>.983
    and abs(v['stockVisiblePeakY']-v['candidateVisiblePeakY'])<.0045 for v in meta.values()),meta
assert all(v['stockVisibleRows']>90 and v['retainedRows']/v['stockVisibleRows']>.986 for v in masts.values()),masts
