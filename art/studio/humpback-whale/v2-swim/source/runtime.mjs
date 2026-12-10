import {AnimationMixer,LoopRepeat,Quaternion,Vector3} from 'three';
import {clone} from 'three/addons/utils/SkeletonUtils.js';

export const HUMPBACK_LENGTH_M=16.7;
export const PECTORAL_OFFSET_LIMIT_RADIANS=.06;
const localX=new Vector3(1,0,0);
const quantize=(x,d)=>Math.max(-d,Math.min(d,x));

// The voyage caller owns heading, breach trajectory, weather/waterline, and wake.
export function createHumpback(gltf,{lengthMeters=HUMPBACK_LENGTH_M,phaseSeconds=0,castShadow=false}={}){
 if(!Number.isFinite(lengthMeters)||lengthMeters<=0||!Number.isFinite(phaseSeconds))throw new RangeError('Invalid whale scale/phase');
 const clip=gltf.animations.find(x=>x.name==='Swim');
 if(!clip || !(clip.duration>0))throw new Error('Humpback has no Swim clip');
 const root=clone(gltf.scene), skins=[];
 root.scale.setScalar(lengthMeters/HUMPBACK_LENGTH_M);
 root.traverse(o=>{if(o.isSkinnedMesh)skins.push(o);});
 if(skins.length!==1)throw new Error('Humpback candidate requires one skinned mesh');
 const skin=skins[0];skin.castShadow=!!castShadow;
 const pectorals=['Pectoral_Port','Pectoral_Starboard'].map(n=>skin.skeleton.bones.find(b=>b.name===n));
 if(pectorals.some(n=>!n))throw new Error('Missing pectoral pivot');
 root.updateMatrixWorld(true);
 skin.computeBoundingSphere();
 skin.boundingSphere.radius+=2.8; // Local metres; bounded pose range validated by probe.
 const mixer=new AnimationMixer(root);
 const action=mixer.clipAction(clip).setLoop(LoopRepeat,Infinity).play();
 action.time=((phaseSeconds%clip.duration)+clip.duration)%clip.duration;
 mixer.update(0);
 const sampled=pectorals.map(b=>b.quaternion.clone()),delta=new Quaternion();
 let released=false;
 function update(dt,{rate=1,port=0,starboard=0}={}){
  if(released)return;
  if(![dt,rate,port,starboard].every(Number.isFinite)||dt<0||rate<0)throw new RangeError('Invalid whale motion');
  // Restore authored sample before mixing so zero dt / rate cannot accumulate a manual offset.
  for(let i=0;i<2;i++)pectorals[i].quaternion.copy(sampled[i]);
  action.setEffectiveTimeScale(rate);mixer.update(dt);
  for(let i=0;i<2;i++){
   sampled[i].copy(pectorals[i].quaternion);
   pectorals[i].quaternion.multiply(delta.setFromAxisAngle(localX,quantize(i?starboard:port,PECTORAL_OFFSET_LIMIT_RADIANS)));
  }
 }
 function dispose(){
  if(released)return;
  released=true;
  mixer.stopAllAction();mixer.uncacheRoot(root);root.removeFromParent();skin.skeleton.dispose();
  // Shared clone geometry/material/texture resources stay owned by the template.
 }
 return {root,skin,mixer,action,update,dispose};
}

// Optional single-instance owner for the game's loadVoyageGLTF/disposeVoyageObject.
export async function loadHumpback(url,{signal,loadVoyageGLTF,disposeVoyageObject,...options}){
 signal?.throwIfAborted();
 const template=await loadVoyageGLTF(url,signal);
 try{
  signal?.throwIfAborted();
  const fish=createHumpback(template,options);let released=false;
  return {...fish,dispose(){
   if(released)return;
   released=true;fish.dispose();disposeVoyageObject(template.scene);
  }};
 } catch(e){disposeVoyageObject(template.scene);throw e;}
}

