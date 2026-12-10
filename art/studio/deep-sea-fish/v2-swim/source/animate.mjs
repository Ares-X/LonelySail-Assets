// Three.js r187. Candidate-only integration helper; asset loader must parse plain GLB.
import {AnimationMixer,LoopRepeat} from 'three';
import {clone} from 'three/addons/utils/SkeletonUtils.js';

// glTF: 1 m nominal nose-to-tail, +Y up, head +Z.
// Scene caller owns route/position, culling, GLB cache, and disposal.
export function createDeepSeaFish(gltf,{lengthMeters=1,phaseSeconds=0}={}) {
  if (!Number.isFinite(lengthMeters)||lengthMeters<=0 || !Number.isFinite(phaseSeconds))
    throw new RangeError('Invalid fish scale or phase');
  const clip=gltf.animations.find(a=>a.name==='Swim');
  if(!clip || !(clip.duration>0))throw new Error('Missing Swim clip');
  const root=clone(gltf.scene), skin=[];
  root.scale.setScalar(lengthMeters);
  root.traverse(o=>{if(o.isSkinnedMesh)skin.push(o);});
  if(skin.length!==1)throw new Error('Expected one fish skin');
  root.updateMatrixWorld(true);
  skin[0].computeBoundingSphere();
  skin[0].boundingSphere.radius+=.21; // max measured sway is checked by source/verify.mjs
  const animator=new AnimationMixer(root);
  const action=animator.clipAction(clip).setLoop(LoopRepeat,Infinity).play();
  const mod=(a,b)=>(a%b+b)%b;
  action.time=mod(phaseSeconds,clip.duration);
  animator.update(0);
  function update(dt,rate=1){
    if(!Number.isFinite(dt)||dt<0||!Number.isFinite(rate)||rate<0)
      throw new RangeError('Invalid fish time step');
    action.setEffectiveTimeScale(rate);
    animator.update(dt);
  }
  function dispose(){
    animator.stopAllAction();animator.uncacheRoot(root);
    root.removeFromParent(); skin[0].skeleton.dispose();
    // Geometry/materials/textures are shared by clone instances; do not free here.
  }
  return {root,skin:skin[0],update,dispose,mixer:animator,action};
}

