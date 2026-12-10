import { InstancedMesh, Quaternion, Vector3, Matrix4, DynamicDrawUsage } from 'three';

const X = new Vector3(1,0,0);
/** Reuse a borrowed glTF mesh/material; caller retains ownership of asset resources. */
export function createBarnacleInstances(asset, capacity) {
  if(!Number.isSafeInteger(capacity)||capacity<1||capacity>4096)throw Error('Invalid barnacle instance capacity');
  const source=asset.getObjectByName('BarnacleCluster_PositiveX');
  if(!source?.isMesh||Array.isArray(source.material))throw Error('Barnacle one-primitive mesh missing');
  const plane=source.userData.mountPlaneX;
  if(!Number.isFinite(plane))throw Error('Barnacle attachment datum missing');
  const mesh=new InstancedMesh(source.geometry,source.material,capacity);
  mesh.name='BarnacleColonyInstances';mesh.count=0;mesh.instanceMatrix.setUsage(DynamicDrawUsage);
  const Q=new Quaternion(),spin=new Quaternion(),mtx=new Matrix4(),size=new Vector3(),pos=new Vector3(),normal=new Vector3();
  let closed=false,written=0;
  function set(index,position,outward,scale,roll=0,embed=.002) {
    if(closed||!Number.isSafeInteger(index)||index<0||index>=capacity||
        !Number.isFinite(scale)||scale<=0||!Number.isFinite(roll)||!Number.isFinite(embed)||embed<0||
        ![position.x,position.y,position.z,outward.x,outward.y,outward.z].every(Number.isFinite)||
        outward.lengthSq()<1.e-14)throw Error('Invalid barnacle placement');
    normal.copy(outward).normalize();
    Q.setFromUnitVectors(X,normal).multiply(spin.setFromAxisAngle(X,roll));
    pos.copy(position).addScaledVector(normal,-plane*scale-embed);
    size.setScalar(scale);mtx.compose(pos,Q,size);mesh.setMatrixAt(index,mtx);
    written=Math.max(written,index+1);
  }
  function commit(count=written) {
    if(closed||!Number.isSafeInteger(count)||count<0||count>written)throw Error('Invalid barnacle visible count');
    mesh.count=count;mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingBox();mesh.computeBoundingSphere();
  }
  function dispose(){
    if(closed)return;
    mesh.removeFromParent();mesh.dispose();closed=true;
  }
  return {mesh,mountPlaneX:plane,set,commit,dispose};
}
