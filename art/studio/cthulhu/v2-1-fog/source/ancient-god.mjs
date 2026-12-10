// Optional v2.1 controller, one root and one decoder in flight; no renderer,
// weather, encounter or animation mixer of its own.
import {Group,InterpolateLinear,PropertyBinding,Sphere,Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {QUALITY,DEFAULT_PRESET,clamp,smoothstep,dimensions,placementY,pickQuality,qualityCap as normalizeCap} from './quality.mjs';
export const STUDIO_MODEL_FILES=Object.freeze({high:'lod-0.glb',standard:'model.glb',low:'lod-2.glb'});
const count=Object.freeze({high:29,standard:10,low:6});
const PERIOD=96,SAMPLES=385;
const finite=(x,label)=>{if(!Number.isFinite(x))throw new TypeError(label+' must be finite');return x};
const mats=o=>Array.isArray(o.material)?o.material:o.material?[o.material]:[];
const validTier=t=>QUALITY.includes(t);
const supported=t=>QUALITY.indexOf(t);
function gather(o){
 const r=new Set();
 if(!o?.isObject3D)return r;
 o.traverse(x=>{
  if(x.geometry)r.add(x.geometry);
  for(const m of mats(x)){
   r.add(m);
   for(const t of Object.values(m))if(t?.isTexture){
    r.add(t);
    // Texture disposal frees renderer allocations, not its decoded image.
    if(typeof t.image?.close==='function')r.add(t.image);
   }
  }
 });
 return r;
}
function makeDeferred(tier,origin){
 let resolve;
 const promise=new Promise(r=>{resolve=r});
 return {tier,origin,promise,resolve};
}
function abortReason(signal){return signal?.reason??new DOMException('Ancient God loading cancelled','AbortError')}
function fail(message){throw new Error('Invalid Cthulhu V2: '+message)}
function loadContract(gltf,tier){
 const model=gltf?.scene;
 if(!model?.isObject3D||!Array.isArray(gltf.animations))fail('missing GLTFLoader scene or animations');
 const meshes=[];
 model.traverse(o=>{if(o.isMesh&&o.morphTargetInfluences?.length)meshes.push(o)});
 if(meshes.length!==1)fail('expected a single deformable mesh');
 const mesh=meshes[0],n=count[tier],w=mesh.morphTargetInfluences,d=mesh.morphTargetDictionary;
 if(!d||Object.keys(d).length!==n||new Set(Object.values(d)).size!==n||Object.values(d).some(i=>!Number.isInteger(i)||i<0||i>=n)||
    !Number.isInteger(d.HeadYaw)||!Number.isInteger(d.HeadPitch)||d.HeadYaw===d.HeadPitch||
    w.length!==n||Array.from(w).some(x=>!Number.isFinite(x)||Math.abs(x)>1.001))fail(tier+' morph dictionary/weights');
 const g=mesh.geometry,pos=g?.getAttribute('position'),nor=g?.getAttribute('normal');
 if(!pos||!nor||pos.itemSize!==3||nor.itemSize!==3||pos.count!==12677||nor.count!==pos.count||g.index?.count!==32301||!g.morphTargetsRelative)fail('wrong base mesh topology or non-relative morphs');
 for(const axis of ['position','normal']){
  const list=g.morphAttributes[axis];
  if(list?.length!==n||list.some(a=>a.count!==pos.count||a.itemSize!==3||!a.array||a.array.length!==a.count*3||
     a.array.some(v=>!Number.isFinite(v))))fail('missing or invalid '+axis+' morph attributes');
 }
 const clips=gltf.animations.filter(c=>c.name==='AncientGod_96s');
 if(clips.length!==1||!Number.isFinite(clips[0].duration)||Math.abs(clips[0].duration-PERIOD)>1e-6||clips[0].tracks.length!==1)fail('expected one 96-second morph clip');
 const track=clips[0].tracks[0],target=PropertyBinding.parseTrackName(track.name);
 if(target.propertyName!=='morphTargetInfluences'||target.propertyIndex!==undefined||PropertyBinding.findNode(model,target.nodeName)!==mesh||
    track.getValueSize()!==n||track.getInterpolation()!==InterpolateLinear||
    track.times.length!==SAMPLES||track.values.length!==SAMPLES*n||
    track.times.some((t,i)=>Math.abs(t-i*.25)>1e-7||!Number.isFinite(t))||
    track.values.some(v=>!Number.isFinite(v)||Math.abs(v)>1.001)||
    track.values.subarray(0,n).some((v,i)=>Math.abs(v-track.values[(SAMPLES-1)*n+i])>1e-6))fail('wrong target binding, sampling, signed weights or loop seam');
 const mat=mats(mesh);
 if(!mat.some(m=>m.emissiveMap?.isTexture))fail('no actual emissive eye map');
 return {model,mesh,track};
}
export async function createAncientGod({loader=new GLTFLoader(),baseURL='./',initialQuality='standard',
 preset={},presence=1,onError=()=>{},resourceOwnership='owned',signal}={}){
 if(!validTier(initialQuality))throw new RangeError('unknown quality '+initialQuality);
 if(typeof loader?.loadAsync!=='function'||typeof baseURL!=='string'||typeof onError!=='function')throw new TypeError('invalid AncientGod loader, URL or callback');
 if(resourceOwnership!=='owned'&&resourceOwnership!=='borrowed')throw new TypeError('resourceOwnership must be owned or borrowed');
 if(signal?.aborted)throw abortReason(signal);
 const p={...DEFAULT_PRESET,...preset},dim=Object.freeze(dimensions(p.wingSpan,p.submerge));
 for(const x of ['riseSeconds','retreatSeconds'])if(finite(p[x],x)<=0)throw new RangeError(x+' must be positive');
 const root=new Group();root.name='LonelySail_AncientGod_V2';root.scale.setScalar(dim.scale);
 let disposed=false,active=null,latest=null,loading=null,phase=0,current=initialQuality,y=0,clipTime=0,revision=0;
 let presenceTarget=clamp(finite(presence,'presence'),0,1),visiblePresence=presenceTarget,eyeIntensity=clamp(finite(p.eyeIntensity,'eyeIntensity'),0,3);
 let gazeTarget=null,gazeBlend=0,gazeYaw=0,gazePitch=0,desiredStable=null,stableSeconds=0,cooldown=0,cap=null;
 const base=baseURL.endsWith('/')?baseURL:baseURL+'/';
 const released=new WeakSet();
 function release(r,keep){
  for(const x of r??[]){if(keep?.has(x)||released.has(x))continue;released.add(x);try{typeof x.dispose==='function'?x.dispose():x.close?.()}catch{/* One resource must not prevent the others releasing. */}}
 }
 function forget(e,keep){
  if(!e)return;
  // Do not remove a scene stolen/reparented after setup by another consumer.
  try{if(e.model.parent===root)root.remove(e.model)}catch{/* A host event listener cannot strand owned resources. */}
  release(e.resources,keep);
 }
 function notify(e,tier){
  if(disposed)return;
  try{Promise.resolve(onError(e,{tier})).catch(()=>{})}catch{/* Reporting must not affect the active model or new intents. */}
 }
 function clearIntent(value=false){
  if(!latest)return;const q=latest;latest=null;q.resolve(value);
 }
 function eyeApply(entry){
  const intensity=eyeIntensity*smoothstep(visiblePresence);
  for(const m of entry.eyeMaterials)m.emissiveIntensity=intensity;
 }
 function pose(e,force=false){
  if(!force&&clipTime-e.lastSample<(e.tier==='low'?1/24:0))return;
  const sampled=e.interpolant.evaluate(phase);e.lastSample=clipTime;
  const w=e.mesh.morphTargetInfluences,d=e.mesh.morphTargetDictionary;
  for(let i=0;i<w.length;i++)w[i]=sampled[i]; // signed values are intentional; never clamp to [0, 1].
  if(gazeBlend>0){
   w[d.HeadYaw]+=(gazeYaw-w[d.HeadYaw])*gazeBlend;
   w[d.HeadPitch]+=(gazePitch-w[d.HeadPitch])*gazeBlend;
  }
 }
 function prepare(gltf,tier){
  const source=loadContract(gltf,tier);
  let model=source.model,mesh=source.mesh;
  if(resourceOwnership==='owned'&&model.parent)throw new Error('Default GLTFLoader ownership must return an unattached scene; use borrowed for a shared scene');
  let resources;
  if(resourceOwnership==='borrowed'){
   // Standard asset has no skinned meshes. Clone mutable graph and only local
   // materials; immutable geometry/textures remain owned by the caller/cache.
   model=source.model.clone(true);const cloned=new Map();
   const child=[source.model],copy=[model];
   while(child.length){
    const o=child.shift(),c=copy.shift();
    if(o===source.mesh)mesh=c;
    for(let k=0;k<o.children.length;k++){child.push(o.children[k]);copy.push(c.children[k])}
    if(c.isMesh){
     const one=m=>{if(!cloned.has(m))cloned.set(m,m.clone());return cloned.get(m)};
     c.material=Array.isArray(c.material)?c.material.map(one):one(c.material);
    }
   }
   resources=new Set(cloned.values());
  }else resources=gather(model);
  // Three r187's regular Mesh/Frustum path uses a mesh-local sphere if
  // provided. This preserves culling and never mutates shared geometry.
  mesh.boundingSphere=new Sphere(new Vector3(0,0,0),.73);
  const eyeMaterials=new Set();
  model.traverse(o=>{
   if(o.isMesh){o.castShadow=false;o.receiveShadow=false;}
   for(const m of mats(o))if(m.emissiveMap)eyeMaterials.add(m);
  });
  return {model,mesh,eyeMaterials,resources,interpolant:source.track.createInterpolant(),tier,lastSample:-Infinity};
 }
 function ownedUnchosen(gltf){
  if(resourceOwnership!=='owned'||gltf?.scene?.parent||gltf?.scene===active?.model)return;
  release(gather(gltf?.scene),active?.resources);
 }
 function permitted(tier){return cap===null||supported(tier)<=cap}
 function pump(){
  if(loading||disposed||!latest)return;
  const tier=latest.tier,job={tier};loading=job;
  // The state is set before invoking a custom loader that can throw synchronously.
  void Promise.resolve().then(async()=>{
   let gltf,e,committed=false;
   try{
    if(disposed||latest?.tier!==tier||!permitted(tier))return;
    gltf=await loader.loadAsync(base+STUDIO_MODEL_FILES[tier]);
    if(disposed||latest?.tier!==tier||!permitted(tier))return;
    e=prepare(gltf,tier);pose(e,true);eyeApply(e);
    const old=active;
    root.add(e.model);
    // Object3D child-added listeners can synchronously dispose or change the
    // requested tier. Treat the attach as provisional until it still matches.
    if(disposed||latest?.tier!==tier||!permitted(tier))return;
    if(e.model.parent!==root)throw new Error('Cthulhu model was detached during its commit');
    active=e;current=tier;committed=true;revision++;
    clearIntent(true);forget(old,e.resources);
   }catch(error){
    if(!disposed&&latest?.tier===tier){
     cooldown=8;clearIntent(false);notify(error,tier);
    }
   }finally{
    if(!committed){
     if(e)forget(e,active?.resources);
     else if(gltf)ownedUnchosen(gltf);
    }
    if(loading===job)loading=null;
    pump();
   }
  });
 }
 function request(tier,origin){
  if(disposed||!permitted(tier))return Promise.resolve(false);
  if(latest?.tier===tier){if(origin==='manual')latest.origin=origin;return latest.promise}
  clearIntent(false);
  if(active&&tier===current)return Promise.resolve(true);
  latest=makeDeferred(tier,origin);
  const p=latest.promise;
  pump();return p;
 }
 function setQuality(tier){
  if(!validTier(tier))return Promise.reject(new RangeError('unknown quality '+String(tier)));
  return request(tier,'manual');
 }
 function update(dt,{seaLevel=y,qualityCap,projectedSpanPx}={}){
  if(disposed||!Number.isFinite(dt)||dt<0)return;
  const step=Math.min(dt,.25);clipTime+=step;phase=(phase+step)%PERIOD;
  if(Number.isFinite(seaLevel))y=seaLevel;
  const duration=presenceTarget>visiblePresence?p.riseSeconds:p.retreatSeconds;
  const delta=step/Math.max(.1,duration);
  visiblePresence+=clamp(presenceTarget-visiblePresence,-delta,delta);
  const wasVisible=root.visible;
  root.position.y=placementY(y,p.wingSpan,p.submerge,visiblePresence);root.visible=visiblePresence>.001;
  const ease=-Math.expm1(-step/4.5);
  gazeBlend+=((gazeTarget?1:0)-gazeBlend)*ease;
  if(gazeTarget){gazeYaw+=(gazeTarget.yaw-gazeYaw)*ease;gazePitch+=(gazeTarget.pitch-gazePitch)*ease;}
  if(active){if(root.visible)pose(active,!wasVisible);eyeApply(active)}
  cooldown=Math.max(0,cooldown-step);
  if(qualityCap===undefined)return;
  cap=normalizeCap(qualityCap);
  const choice=pickQuality(cap,projectedSpanPx,current);
  // A newly forbidden load can never attach. Display the current validly
  // loaded scene until the below-cap replacement succeeds, never blank it.
  if(latest&&!permitted(latest.tier))clearIntent(false);
  if(!root.visible)return;
  if(latest?.origin==='policy'&&latest.tier!==choice)clearIntent(false);
  if(choice!==desiredStable){desiredStable=choice;stableSeconds=0}else stableSeconds+=step;
  if(active&&!permitted(current)&&!latest&&cooldown===0){void request(choice,'policy');return}
  const dwell=supported(choice)<supported(current)?1.5:5;
  if(choice!==current&&!latest&&cooldown===0&&stableSeconds>=dwell){
   stableSeconds=0;void request(choice,'policy');
  }
 }
 function dispose(){
  if(disposed)return;
  disposed=true;clearIntent(false);
  signal?.removeEventListener('abort',dispose);
  const old=active;active=null;forget(old);root.removeFromParent();
 }
 signal?.addEventListener('abort',dispose,{once:true});
 if(!await request(initialQuality,'manual')||disposed){
  dispose();
  if(signal?.aborted)throw abortReason(signal);
  throw new Error('Initial AncientGod model load failed');
 }
 update(0);
 return {root,dimensions:dim,update,setQuality,dispose,
  setAnchor(x,z,yaw=0){if(disposed)return;[x,z,yaw].forEach((v,i)=>finite(v,['anchor x','anchor z','yaw'][i]));root.position.x=x;root.position.z=z;root.rotation.y=yaw;},
  setPresence(v){if(!disposed)presenceTarget=clamp(finite(v,'presence'),0,1)},
  setEyeIntensity(v){if(disposed)return;eyeIntensity=clamp(finite(v,'eyeIntensity'),0,3);if(active)eyeApply(active)},
  setHeadPose(yaw,pitch=0){if(!disposed)gazeTarget={yaw:.52*clamp(finite(yaw,'head yaw'),-1,1),pitch:.38*clamp(finite(pitch,'head pitch'),-1,1)}},
  resumeIdleHead(){if(!disposed)gazeTarget=null},
  get quality(){return current},get requestedQuality(){return latest?.tier??null},get loadingQuality(){return loading?.tier??null},
  get revision(){return revision},get phase(){return phase},get presence(){return visiblePresence},
 };
}
