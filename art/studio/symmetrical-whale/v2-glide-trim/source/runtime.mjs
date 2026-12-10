import {AnimationMixer,LoopRepeat} from 'three';

const boundedGeometry=new WeakSet();
const RATE=2.7;
const PERIOD=10;
const clamp=n=>Math.max(-1,Math.min(1,n));

/** Trim existing fluke and fins only. The caller owns actual travel, facing, depth and ocean. */
export function createSymmetricalWhaleGlide(template,{scale=1}={}){
 if(!Number.isFinite(scale)||scale<=0)throw new RangeError('Expected positive whale scale');
 const clip=template.animations.find(a=>a.name==='GlideTrimDemo');
 if(!clip||Math.abs(clip.duration-PERIOD)>1e-6)throw new Error('GlideTrimDemo missing or invalid');
 const root=template.scene.clone(true),meshes=[];
 root.traverse(o=>{if(o.isMesh)meshes.push(o);});
 if(meshes.length!==1)throw new Error('Expected original symmetrical whale mesh');
 const mesh=meshes[0], weights=mesh.morphTargetInfluences, dict=mesh.morphTargetDictionary;
 if(dict?.FlukePitch!==0||dict?.PortTrim!==1||dict?.StarboardTrim!==2||weights?.length!==3)throw new Error('Glide trim morphs missing');
 const geo=mesh.geometry;
 if(!boundedGeometry.has(geo)){
  geo.computeBoundingSphere();geo.boundingSphere.radius+=.044;boundedGeometry.add(geo);
 }
 root.scale.setScalar(scale);
 const mixer=new AnimationMixer(root),action=mixer.clipAction(clip);
 let mode='glide',disposed=false;
 const goal=[0,0,0];
 function setTrim(pitch=0,bank=0){
  if(disposed)return;
  if(!Number.isFinite(pitch)||!Number.isFinite(bank))throw new RangeError('Expected finite pitch/bank, normalized [-1,1]');
  if(mode==='demo'){
   const prior=weights.slice();action.stop();
   for(let i=0;i<3;i++)weights[i]=prior[i];
  }
  mode='glide';pitch=clamp(pitch);bank=clamp(bank);
  goal[0]=.72*pitch;
  goal[1]=clamp(.73*pitch-.57*bank);
  goal[2]=clamp(.73*pitch+.57*bank);
 }
 function setDemo(phaseSeconds=0){
  if(disposed)return;
  if(!Number.isFinite(phaseSeconds))throw new RangeError('Expected finite demo time');
  mode='demo';action.reset().setLoop(LoopRepeat,Infinity).play();
  action.time=((phaseSeconds%PERIOD)+PERIOD)%PERIOD;mixer.update(0);
 }
 function update(dt,rate=1){
  if(disposed)return;
  if(!Number.isFinite(dt)||dt<0||!Number.isFinite(rate)||rate<0)throw new RangeError('Invalid glide frame');
  if(mode==='demo'){action.setEffectiveTimeScale(rate);mixer.update(dt);return;}
  const a=-Math.expm1(-dt*rate*RATE);
  for(let i=0;i<3;i++)weights[i]+=a*(goal[i]-weights[i]);
 }
 function dispose(){
  if(disposed)return;
  disposed=true;mixer.stopAllAction();mixer.uncacheRoot(root);root.removeFromParent();
 }
 return {root,mesh,setTrim,setDemo,update,dispose,phase:()=>mode==='demo'?action.time:null};
}
