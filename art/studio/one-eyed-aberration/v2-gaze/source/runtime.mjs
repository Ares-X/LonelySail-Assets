import {AnimationMixer,LoopRepeat} from 'three';

const boundsChecked=new WeakSet();
const TURN=Math.tan(Math.PI/15); // world look cone ±12°, clamped to authored small cornea motion.
const RESPONSE=5.5;
const PERIOD=9;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));

export function createAberrationGaze(template,{scale=1,phaseSeconds=0}={}){
 if(!Number.isFinite(scale)||scale<=0||!Number.isFinite(phaseSeconds))throw new RangeError('Invalid Aberration scale or phase');
 const clip=template.animations.find(c=>c.name==='Survey');
 if(!clip||Math.abs(clip.duration-PERIOD)>1e-6)throw new Error('Aberration Survey clip missing or invalid');
 const root=template.scene.clone(true),meshes=[];
 root.traverse(o=>{if(o.isMesh)meshes.push(o);});
 if(meshes.length!==1)throw new Error('Expected the single original mesh');
 const mesh=meshes[0],weights=mesh.morphTargetInfluences,d=mesh.morphTargetDictionary;
 if(d?.CorneaYaw!==0||d?.CorneaPitch!==1||weights?.length!==2)throw new Error('Aberration morphs missing');
 const {geometry}=mesh;
 if(!boundsChecked.has(geometry)){
  geometry.computeBoundingSphere();geometry.boundingSphere.radius+=.016;boundsChecked.add(geometry);
 }
 root.scale.setScalar(scale);
 const mixer=new AnimationMixer(root),action=mixer.clipAction(clip).setLoop(LoopRepeat,Infinity).play();
 let disposed=false,tracking=false,hx=0,hy=0,px=0,py=0,blend=0;
 function update(seconds,rate=1){
  if(disposed)return;
  if(!Number.isFinite(seconds)||seconds<0||!Number.isFinite(rate)||rate<0)throw new RangeError('Invalid Aberration frame');
  action.setEffectiveTimeScale(rate);
  mixer.update(seconds);
  const t=-Math.expm1(-RESPONSE*seconds);
  blend+=(Number(tracking)-blend)*t;
  px+=(hx-px)*t;py+=(hy-py)*t;
  weights[0]+=(px-weights[0])*blend;
  weights[1]+=(py-weights[1])*blend;
 }
 function seekIdle(seconds){
  if(disposed)return;
  if(!Number.isFinite(seconds))throw new RangeError('Invalid Aberration phase');
  action.time=((seconds%PERIOD)+PERIOD)%PERIOD;
  update(0);
 }
 function setLookLocal(x,y,z){
  if(disposed)return;
  if(![x,y,z].every(Number.isFinite))throw new RangeError('Expected a finite local direction');
  if(Math.hypot(x,y,z)<1e-12){clearLook();return;}
  tracking=true;
  // Prefer eye forward in rear hemisphere. Keep diagonal requests in the validated unit disk.
  if(z<=0){hx=hy=0;return;}
  let ax=clamp(x/(z*TURN),-1,1),ay=clamp(y/(z*TURN),-1,1);
  const len=Math.max(1,Math.hypot(ax,ay));
  hx=ax/len;hy=ay/len;
 }
 function clearLook(){tracking=false;hx=hy=0;}
 function dispose(){
  if(disposed)return;
  disposed=true;mixer.stopAllAction();mixer.uncacheRoot(root);root.removeFromParent();
 }
 seekIdle(phaseSeconds);
 return {root,mesh,update,setLookLocal,clearLook,seekIdle,getPhase:()=>action.time,dispose};
}
