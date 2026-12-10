import { AmbientLight, Color, DirectionalLight, Group, PerspectiveCamera, REVISION, Scene, WebGLRenderer } from 'three';
import { parseGLTF } from 'lonelysail-gltf-resource';
import { createAncientGod, STUDIO_MODEL_FILES } from './source/ancient-god.mjs';

const must=(x,message)=>{if(!x)throw new Error(message)};
const near=(a,b,t=1e-6)=>Math.abs(a-b)<=t;
const face=g=>{let m;g.traverse(x=>{if(x.isMesh&&x.morphTargetInfluences)m=x});must(m,'missing morph mesh');return m};
const head=m=>[m.morphTargetInfluences[m.morphTargetDictionary.HeadYaw],m.morphTargetInfluences[m.morphTargetDictionary.HeadPitch]];
const collect=m=>{
 const textures=new Set(Object.values(m.material).filter(x=>x?.isTexture));
 const bitmaps=new Set([...textures].map(t=>t.image).filter(b=>typeof b?.close==='function'));
 const r={geometry:0,material:0,texture:0,bitmapsTracked:bitmaps.size,get bitmapsClosed(){return [...bitmaps].filter(b=>b.width===0&&b.height===0).length}};
 m.geometry.addEventListener('dispose',()=>r.geometry++);m.material.addEventListener('dispose',()=>r.material++);
 for(const t of textures)t.addEventListener('dispose',()=>r.texture++);
 return r;
};
const exactlyReleased=r=>r.geometry===1&&r.material===1&&r.texture===2&&r.bitmapsTracked===2&&r.bitmapsClosed===2;
const decoder={
 async loadAsync(url){
  const r=await fetch(url);must(r.ok&&r.headers.get('content-type')==='model/gltf-binary','bad model request');
  return parseGLTF(await r.arrayBuffer());
 },
};
const config={baseURL:'/assets/',loader:decoder,initialQuality:'standard',preset:{wingSpan:1.4,submerge:0,riseSeconds:.25,retreatSeconds:.25}};
const step=(g,seconds)=>{for(let t=seconds;t>1e-9;t-=.25)g.update(Math.min(.25,t),{seaLevel:.08})};
const renderer=new WebGLRenderer({antialias:false,preserveDrawingBuffer:true});
renderer.setSize(392,264,false);renderer.setClearColor(new Color('#182128'),1);
const camera=new PerspectiveCamera(34,392/264,.05,15);camera.position.set(1.86,.86,1.47);camera.lookAt(0,.08,0);
const scene=new Scene(), white=new AmbientLight(0xccddee,1.15), key=new DirectionalLight(0xfce4d2,2.20);key.position.set(3,4,5);scene.add(white,key);
const gl=renderer.getContext();
const out={threeRevision:REVISION,glVersion:gl.getParameter(gl.VERSION),tiers:{},switches:[],life:{}};
must(REVISION==='187'&&out.glVersion.includes('WebGL 2.0'),'expected pinned Three r187 and WebGL2');
function sample(){
 renderer.render(scene,camera);
 const pixel=new Uint8Array(392*264*4);gl.readPixels(0,0,392,264,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
 must(gl.getError()===gl.NO_ERROR,'GL error');
 let visible=0;
 for(let i=0;i<pixel.length;i+=4)if(pixel[i]!==pixel[0]||pixel[i+1]!==pixel[1]||pixel[i+2]!==pixel[2])visible++;
 return {pixel,visible,triangles:renderer.info.render.triangles,calls:renderer.info.render.calls};
}
const active=await createAncientGod(config);scene.add(active.root);
const counts={standard:10,high:29,low:6};
const pathUses=[];
let previous;
for(const tier of ['standard','high','low','standard']){
 const before=previous && {h:head(previous),phase:active.phase,root:active.root.matrixWorld.toArray(),eye:previous.material.emissiveIntensity,stats:collect(previous)};
 must(await active.setQuality(tier),'tier '+tier+' did not load');
 const m=face(active.root);
 must(m.morphTargetInfluences.length===counts[tier]&&m.geometry.index.count===32301,'tier structure mismatch');
 must(m.material.map?.isTexture&&m.material.emissiveMap?.isTexture,'missing real surface/eye textures');
 if(before){
  must(before.phase===active.phase&&before.h.every((x,i)=>near(x,head(m)[i])),'head/timeline popped');
  must(before.root.every((v,i)=>v===active.root.matrixWorld.elements[i]),'placement shifted');
  must(before.eye===m.material.emissiveIntensity,'eye response shifted');
  must(exactlyReleased(before.stats),'old GPU objects or decoded bitmaps not released: '+JSON.stringify(before.stats));
  out.switches.push({transition:out.switches.length+1,to:tier,phase:active.phase,head:head(m),oldDisposeEvents:before.stats});
 }
 if(!out.tiers[tier]){
  active.setHeadPose(-1,.25);step(active,22.5);const left=sample(),leftHead=head(m);
  active.setHeadPose(1,-.25);step(active,22.5);const right=sample(),rightHead=head(m);
  let changed=0;for(let i=0;i<left.pixel.length;i+=4)if(left.pixel[i]!==right.pixel[i]||left.pixel[i+1]!==right.pixel[i+1]||left.pixel[i+2]!==right.pixel[i+2])changed++;
  must(leftHead[0]<-.48&&rightHead[0]>.48&&leftHead[1]>0&&rightHead[1]<0,'signed morph response not found');
  must(left.visible>200&&right.visible>200&&changed>200&&right.calls===1&&right.triangles===10767,'real tier did not render');
  out.tiers[tier]={morphTargets:m.morphTargetInfluences.length,visiblePixels:right.visible,pixelsChanged:changed,triangles:right.triangles,drawCalls:right.calls,headYaw:[leftHead[0],rightHead[0]]};
 }
 previous=m;
}
const live=face(active.root);
active.setPresence(0);step(active,.25);
must(!active.root.visible&&active.presence===0&&live.material.emissiveIntensity===0,'presence off did not hide');
active.setPresence(1);step(active,.25);active.setEyeIntensity(1.8);
must(active.root.visible&&live.material.emissiveIntensity===1.8,'eye/presence controls not independent');
const disposeActive=collect(live);active.dispose();active.dispose();
must(active.root.parent===null&&exactlyReleased(disposeActive),'active dispose not idempotent');
out.life.activeDispose=disposeActive;

// One deliberately deferred actual parse checks that the newest request wins
// and the stale model never replaces a validated instance.
let announce,unblock,highStats,inFlight=0,maxInFlight=0;
const highBegan=new Promise(r=>{announce=r}), gate=new Promise(r=>{unblock=r});
const controlled={async loadAsync(url){
 pathUses.push(new URL(url,location.href).pathname.split('/').pop());inFlight++;maxInFlight=Math.max(maxInFlight,inFlight);
 try{
  if(url.endsWith('/lod-0.glb')){announce();await gate;}
  const m=await decoder.loadAsync(url);
  if(url.endsWith('/lod-0.glb'))highStats=collect(face(m.scene));
  return m;
 }finally{inFlight--;}
}};
const race=await createAncientGod({...config,loader:controlled});
const high=race.setQuality('high');await highBegan;const low=race.setQuality('low');
must((await high)===false&&race.quality==='standard','stale request displaced active model');
unblock();must(await low,'latest low request failed');
must(race.quality==='low'&&race.revision===2&&maxInFlight===1,'load serialization/latest commit failed');
must(exactlyReleased(highStats),'stale decoded resources survived');
out.life.serializedRace={actualRequests:pathUses,maxInFlight,lastTier:race.quality,staleDisposeEvents:highStats};
race.dispose();

// The exact same resource can also be caller-owned and safely cloned twice.
const raw=await decoder.loadAsync('/assets/'+STUDIO_MODEL_FILES.standard);
const src=face(raw.scene), cache=new Group().add(raw.scene), sourceStats=collect(src);
const cached={loadAsync:async()=>raw}, A=await createAncientGod({...config,loader:cached,resourceOwnership:'borrowed'}), B=await createAncientGod({...config,loader:cached,resourceOwnership:'borrowed'});
const a=face(A.root),b=face(B.root);
must(a.geometry===src.geometry&&b.geometry===src.geometry&&a.material!==b.material,'borrowed resources cloned incorrectly');
A.setEyeIntensity(.1);B.setEyeIntensity(1.8);A.setHeadPose(-1);step(A,20);B.setHeadPose(1);step(B,20);
must(head(a)[0]<-.48&&head(b)[0]>.48&&near(a.material.emissiveIntensity,.1)&&near(b.material.emissiveIntensity,1.8),'appearance leaked across borrowed instances');
A.dispose();B.dispose();
must(raw.scene.parent===cache&&['geometry','material','texture','bitmapsClosed'].every(k=>sourceStats[k]===0)&&sourceStats.bitmapsTracked===2,'borrowed owners lost shared resources');
out.life.borrowed={cacheSceneRetained:true,disposalsFromConsumer:{...sourceStats},sharedGeometry:true,independentMaterialsAndMorphs:true};
src.geometry.dispose();for(const t of new Set(Object.values(src.material).filter(x=>x?.isTexture))){t.dispose();t.image?.close?.()}src.material.dispose();renderer.dispose();
window.consumerReport=out;
