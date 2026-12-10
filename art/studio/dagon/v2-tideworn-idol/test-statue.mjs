import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { join,resolve } from 'node:path';
import { chooseDagonStatueLOD, mountDagonStatue } from './dagon-statue.mjs';
const req=createRequire(join(resolve(process.env.LS_RUNTIME_ROOT||'.'),'package.json'));
const T=req('three');
let mountCases=0,maximumPoseError=0;
for(const scale of [.8,1,4,11,36])for(const yaw of [-2.9,-1.2,0,.71,2.27])for(const embed of [0,.02,.31]){
 const group=new T.Group(),root=new T.Group(),seat=new T.Object3D();
 group.position.set(12,22,-34);group.rotation.y=.77;group.add(root);seat.name='DagonSeat';
 seat.position.set(-.25933837890625,-.48077392578125,.0021431446075439453);root.add(seat);
 const p=new T.Vector3(1.123,.885,-1.91);mountDagonStatue(T,root,p,{scale,yaw,embed});
 const at=group.worldToLocal(seat.getWorldPosition(new T.Vector3()));
 maximumPoseError=Math.max(maximumPoseError,at.distanceTo(p.clone().sub(new T.Vector3(0,embed,0))));mountCases++;
}
assert(maximumPoseError<1e-12);let state='distance';let hysteresisCases=0;
for(const [px,next] of [[180,'distance'],[220,'distance'],[287,'detail'],[271,'detail'],[211,'detail'],[195,'detail'],[194,'distance'],[240,'distance']]){
 state=chooseDagonStatueLOD(px,state);assert.equal(state,next);hysteresisCases++;
}
console.log(JSON.stringify({mountCases,maximumPoseError,hysteresisCases}));
