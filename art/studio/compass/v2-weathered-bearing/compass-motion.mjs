const RAD=Math.PI/180;
function finite(v,t){if(!Number.isFinite(v))throw new RangeError(t);}
export function bindCompass(root){
 const n=root.getObjectByName('CompassNeedlePivot');
 if(!n?.isMesh||n.userData.axis!=='Y'||n.userData.dialNorth!=='-Z')throw new Error('Not a compatible compass');
 let bearing=0;
 function setBearingDeg(d){
  finite(d,'bearing must be finite');
  bearing=((d%360)+360)%360;
  n.rotation.y=-bearing*RAD;
  return bearing;
 }
 function easeToDeg(d,dt,rate=9){
  finite(d,'target');finite(dt,'elapsed seconds');finite(rate,'response rate');
  if(dt<0||rate<=0)throw new RangeError('invalid smoothing timing');
  const angle=((d%360)+360)%360;
  return setBearingDeg(bearing+((angle-bearing+540)%360-180)*-Math.expm1(-dt*rate));
 }
 return Object.freeze({needle:n,setBearingDeg,easeToDeg,getBearingDeg:()=>bearing});
}
