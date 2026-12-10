import {AnimationMixer,LoopOnce,LoopRepeat} from 'three';

const PERIOD=7;
const seenBounds=new WeakSet();

export function createSpikedCrest(gltf,{scale=1,ambient=false,phaseSeconds=0}={}){
 if(!Number.isFinite(scale)||scale<=0||!Number.isFinite(phaseSeconds))throw new RangeError('Invalid crest scale or phase');
 const clip=gltf.animations.find(c=>c.name==='Crest');
 if(!clip||Math.abs(clip.duration-PERIOD)>1e-6)throw new Error('Spiked tentacle Crest clip missing or invalid');
 const root=gltf.scene.clone(true),meshes=[];
 root.traverse(o=>{if(o.isMesh)meshes.push(o);});
 if(meshes.length!==1)throw new Error('Expected original single spiked surface');
 const mesh=meshes[0];
 if(mesh.morphTargetDictionary?.SpineCrest!==0||mesh.morphTargetInfluences?.length!==1)throw new Error('SpineCrest morph missing');
 const geo=mesh.geometry;
 if(!seenBounds.has(geo)){
  geo.computeBoundingSphere();
  geo.boundingSphere.radius+=.092;
  seenBounds.add(geo);
 }
 root.scale.setScalar(scale);
 const mixer=new AnimationMixer(root),action=mixer.clipAction(clip);
 let disposed=false;
 function configure(loop,phase){
  if(disposed)return;
  if(!Number.isFinite(phase))throw new RangeError('Invalid phase');
  action.reset().setLoop(loop?LoopRepeat:LoopOnce,loop?Infinity:1).play();
  action.clampWhenFinished=!loop;
  action.time=loop?((phase%PERIOD)+PERIOD)%PERIOD:Math.max(0,Math.min(PERIOD,phase));
  mixer.update(0);
 }
 function start(){configure(false,0);}
 function setAmbient(phase=0){configure(true,phase);}
 function stop(){
  if(disposed)return;
  action.stop();mesh.morphTargetInfluences[0]=0;
 }
 function update(dt,rate=1){
  if(disposed)return;
  if(!Number.isFinite(dt)||dt<0||!Number.isFinite(rate)||rate<0)throw new RangeError('Invalid crest frame');
  action.setEffectiveTimeScale(rate);
  mixer.update(dt);
 }
 function dispose(){
  if(disposed)return;
  disposed=true;mixer.stopAllAction();mixer.uncacheRoot(root);root.removeFromParent();
 }
 if(ambient)setAmbient(phaseSeconds);else stop();
 return {root,mesh,start,setAmbient,stop,update,dispose,phase:()=>action.time};
}
