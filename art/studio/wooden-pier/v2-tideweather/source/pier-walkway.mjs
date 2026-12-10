import { Matrix4, Vector3 } from 'three';

/** Local asset coordinate adapter only; it does not add any physics collider. */
export function createPierWalkway(root) {
  const datum=root.getObjectByName('PierWalkDatum');
  const start=root.getObjectByName('PierSocket_Start'), end=root.getObjectByName('PierSocket_End');
  const d=datum?.userData;
  if(!datum||!start||!end||!d||![d.zMin,d.zMax,d.halfWidth,d.maxPlankGap].every(Number.isFinite)||
      d.zMax<=d.zMin||d.halfWidth<=0)throw Error('Invalid pier walking datum');
  const inverse=new Matrix4(), v=new Vector3();
  return {
    datum, start, end, halfWidth:d.halfWidth, zMin:d.zMin, zMax:d.zMax, maxPlankGap:d.maxPlankGap,
    pointAt(z,x=0,out=new Vector3()){
      if(!Number.isFinite(z)||!Number.isFinite(x)||z<d.zMin||z>d.zMax||Math.abs(x)>d.halfWidth)
        throw Error('Pier walking point outside clear lane');
      return datum.localToWorld(out.set(x,0,z));
    },
    contains(point,localYSlack=.009) {
      if(!Number.isFinite(localYSlack)||localYSlack<0)throw Error('Invalid pier height tolerance');
      datum.updateWorldMatrix(true,false);
      inverse.copy(datum.matrixWorld).invert();
      v.copy(point).applyMatrix4(inverse);
      return Math.abs(v.x)<=d.halfWidth+1e-8&&Math.abs(v.y)<=localYSlack+1e-8&&v.z>=d.zMin-1e-8&&v.z<=d.zMax+1e-8;
    }
  };
}
