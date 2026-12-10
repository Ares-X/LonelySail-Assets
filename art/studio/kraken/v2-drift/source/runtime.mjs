import {AnimationMixer,LoopRepeat} from 'three';

// Candidate art only. Caller owns waterline, physics, casts and template release.
const boundedGeometry=new WeakSet();

export function makeKrakenDrift(gltf,{scale=1,phaseSeconds=0}={}){
 if(!Number.isFinite(scale)||scale<=0||!Number.isFinite(phaseSeconds))throw RangeError('Invalid Kraken pose');
 const clip=gltf.animations.find(a=>a.name==='Drift');
 if(!clip||Math.abs(clip.duration-8)>1e-6)throw Error('Kraken Drift clip missing or invalid');
 const root=gltf.scene.clone(true),meshes=[];
 root.traverse(o=>{if(o.isMesh)meshes.push(o);});
 if(meshes.length!==1)throw Error('Expected one original Kraken surface');
 const mesh=meshes[0],dict=mesh.morphTargetDictionary;
 if(dict?.UpperCurl!==0||dict?.LowerHook!==1||mesh.morphTargetInfluences?.length!==2)throw Error('Kraken morphs missing');
 const g=mesh.geometry;
 if(!boundedGeometry.has(g)){
  g.computeBoundingSphere();g.boundingSphere.radius+=.063;boundedGeometry.add(g);
 }
 root.scale.setScalar(scale);
 const mixer=new AnimationMixer(root),action=mixer.clipAction(clip).setLoop(LoopRepeat,Infinity).play();
 action.time=((phaseSeconds%clip.duration)+clip.duration)%clip.duration;
 mixer.update(0);
 let released=false;
 function update(dt,rate=1){
  if(released)return;
  if(!Number.isFinite(dt)||dt<0||!Number.isFinite(rate)||rate<0)throw RangeError('Invalid Kraken frame');
  action.setEffectiveTimeScale(rate);
  mixer.update(dt);
 }
 function dispose(){
  if(released)return;
  released=true;mixer.stopAllAction();mixer.uncacheRoot(root);root.removeFromParent();
  // Mesh geometry/material and texture maps are shared with template; release those after last clone.
 }
 return {root,mesh,action,update,dispose};
}
