import * as T from 'three';
import {loadVoyageGLTF,disposeVoyageObject} from './pinned/src/render/scene/asset-gltf.js';
import {createDeepSeaFishLOD} from './fish-lod.mjs';

const canvas=document.querySelector('canvas'), r=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});
r.setSize(854,494);r.setClearColor('#172a3c');r.outputColorSpace=T.SRGBColorSpace;
r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.35;
const scene=new T.Scene(),matte=new T.Group();scene.add(matte,new T.HemisphereLight('#bed7e5','#2d526d',2.05));
const lamp=new T.DirectionalLight('#e4f7ff',2.5);lamp.position.set(2,4,4);scene.add(lamp);
matte.position.set(.14,.06,-.04);matte.rotation.set(.08,-.08,.04);
const cam=new T.OrthographicCamera(-1.05,1.05,.607,-.607,.01,30);
cam.position.set(2.8,1.3,1.9);cam.lookAt(.08,.06,-.04);
const pairCam=new T.OrthographicCamera(-7.5,7.5,4.338,-4.338,.01,30);
pairCam.position.copy(cam.position);pairCam.quaternion.copy(cam.quaternion);
const GL=r.getContext();if(!GL.getParameter(GL.VERSION).includes('WebGL 2'))throw Error('need actual WebGL2');
const eq=(actual,expected,msg='')=>{if(actual!==expected)throw Error(msg+' expected '+String(expected)+' got '+String(actual));};
const ok=(v,k='assert')=>{if(!v)throw Error(k);};
const almost=(a,b,e=1e-10)=>ok(Math.abs(a-b)<e,`${a} !~= ${b}`);
const mod=(x,d)=>(x%d+d)%d;
const urls={near:'/model.glb',far:'/lod-2.glb'};
const imgs={},timeline=[], requests=[], records=[];
const tScene=a=>a.root.children.flatMap(x=>{
  const o=[];x.traverse(y=>{if(x.visible&&y.isSkinnedMesh)o.push(y);});return o;
});
const current=a=>{const f=tScene(a);eq(f.length,1,'one visible fish');return f[0]};
function render(a,label,camera=cam){
  current(a);r.render(scene,camera);eq(GL.getError(),0,'no GL errors');
  const s=a.status;
  timeline.push({label,tier:s.tier,wanted:s.desiredTier,pending:s.pendingTier,phase:s.phaseSeconds,triangles:r.info.render.triangles});
  imgs[label]=canvas.toDataURL('image/png');
}
function recordOwned(gltf,tier,id){
  const meta={tier,id,releases:0,geometry:0,material:0,texture:0,templateSkeleton:0};
  const geometries=new Set(),materials=new Set(),textures=new Set(),skeletons=new Set();
  gltf.scene.traverse(o=>{
    if(!o.isSkinnedMesh)return;
    geometries.add(o.geometry);materials.add(o.material);skeletons.add(o.skeleton);
    for(const v of Object.values(o.material))if(v?.isTexture)textures.add(v);
  });
  for(const g of geometries)g.addEventListener('dispose',()=>meta.geometry++);
  for(const m of materials)m.addEventListener('dispose',()=>meta.material++);
  for(const t of textures)t.addEventListener('dispose',()=>meta.texture++);
  for(const s of skeletons){
    const d=s.dispose.bind(s);
    s.dispose=()=>{meta.templateSkeleton++;d();};
  }
  meta.expected=[geometries.size,materials.size,textures.size,skeletons.size];
  records.push(meta);
  return {meta,release(){meta.releases++;disposeVoyageObject(gltf.scene);}};
}
function deferred(){let fire;const promise=new Promise(r=>{fire=r;});return {promise,fire};}
const load=async(tier,{signal})=>{
  const g=deferred(),id=requests.length+1;
  const req={id,tier,signal,fire:g.fire};requests.push(req);
  const mode=await g.promise;
  if(mode==='reject')throw new Error('simulated fetch denial');
  // Explicitly ignore abort in this controlled loader to exercise stale ownership.
  const gltf=await loadVoyageGLTF(urls[tier]);
  const o=recordOwned(gltf,tier,id);
  if(mode==='bad')gltf.animations=[new T.AnimationClip('Swim',gltf.animations.find(c=>c.name==='Swim').duration+1,[])];
  return {gltf,release:o.release};
};
async function last(tier,id){
  await Promise.resolve();await Promise.resolve();
  const t=requests.at(-1);eq(t?.tier,tier);eq(t?.id,id);return t;
}
function countClone(skin){
  const c={n:0},d=skin.skeleton.dispose.bind(skin.skeleton);
  skin.skeleton.dispose=()=>{c.n++;d();};return c;
}
function assertRetired(x){
  eq(x.releases,1,'lease release count');
  for(const [i,key]of ['geometry','material','texture','templateSkeleton'].entries())eq(x[key],x.expected[i],key);
}
const a=createDeepSeaFishLOD(load,{lengthMeters:.92,phaseSeconds:.43,castShadow:true,receiveShadow:true,layersMask:5});
matte.add(a.root);a.root.position.set(-.08,.015,.052);a.root.rotation.set(.13,.6,-.16);a.root.scale.set(.95,.96,.97);
const stable=a.root;
a.update(.31,.7); const open=await last('near',1);
eq(a.status.tier,null);open.fire('done');await a.whenSettled();almost(a.status.phaseSeconds,.647);
const ns=current(a),nc=countClone(ns);
const initialParentMatrix=stable.matrixWorld.elements.slice();
ok(ns.castShadow&&ns.receiveShadow&&ns.layers.mask===5,'an identical shadow/layer configuration');
render(a,'first-near');
a.setProjectedSize(80);eq(a.status.pendingTier,null,'dead band does not load');
a.setProjectedSize(64);const deny=await last('far',2);a.update(.17,1.5);
render(a,'pending-far-old-near');
deny.fire('reject');await a.whenSettled();
eq(a.status.tier,'near');ok(a.status.error?.message==='simulated fetch denial');
for(let i=0;i<40;i++)a.setProjectedSize(42);
eq(requests.length,2,'No per-frame failure retry');
render(a,'rejected-old-near');
a.retry();const obsolete=await last('far',3);const stale=a.whenSettled();
a.setProjectedSize(145);eq(obsolete.signal.aborted,true);
eq(a.status.tier,'near');eq(a.status.pendingTier,null);eq(a.status.desiredTier,'near');
eq(a.root.children.length,1);eq(nc.n,0);
render(a,'late-far-refused-upclose');

a.setProjectedSize(60);const far=await last('far',4);
function durationOf(){return records.length&&[...current(a).skeleton.bones].length;}
ok(durationOf()>3);
const requested=a.status.phaseSeconds;
a.update(.29,1.7);a.update(.24,.37);
let phaseBefore=a.status.phaseSeconds;
ok(Math.abs(requested-phaseBefore)>.1,'phase progressed during loading');
let bones;
const onAdded=event=>{
  if(event.child.visible!==false)throw Error('new child staged visible');
  eq(tScene(a).length,1,'old visible in childadded observer');
  a.update(.02,.63);
  phaseBefore=a.status.phaseSeconds;
  render(a,'same-phase-before-commit',pairCam);
  bones = current(a).skeleton.bones.map(b=>({name:b.name,local:b.quaternion.clone(),world:b.getWorldQuaternion(new T.Quaternion()).normalize(),matrix:b.matrixWorld.elements.slice(),pos:b.getWorldPosition(new T.Vector3())}));
};
stable.addEventListener('childadded',onAdded);
far.fire('done');await a.whenSettled();
stable.removeEventListener('childadded',onAdded);
almost(a.status.phaseSeconds,phaseBefore);eq(a.status.tier,'far');eq(a.root,stable);
eq(a.root.children.length,1);eq(nc.n,1);assertRetired(records.find(d=>d.id===1));
ok(stable.matrixWorld.elements.every((x,i)=>x===initialParentMatrix[i]),'root world transform preserved');
const fs=current(a),fc=countClone(fs);
ok(fs.castShadow&&fs.receiveShadow&&fs.layers.mask===5,'far shadow/layers');
const angular=[],translation=[],matrixDelta=[];
for(const [i,b]of fs.skeleton.bones.entries()){
  eq(b.name,bones[i].name,'same joint name');
  angular.push(bones[i].world.angleTo(b.getWorldQuaternion(new T.Quaternion()).normalize()));
  translation.push(bones[i].pos.distanceTo(b.getWorldPosition(new T.Vector3())));
  matrixDelta.push(...b.matrixWorld.elements.map((v,j)=>Math.abs(v-bones[i].matrix[j])));
}
ok(Math.max(...angular)<1e-6&&Math.max(...translation)<1e-8&&Math.max(...matrixDelta)<1e-8,'no joint transform snap '+JSON.stringify({angular,translation,phaseBefore}));
render(a,'commit-far-live-phase');
render(a,'same-phase-after-commit',pairCam);
const lateState=a.status;
obsolete.fire('done');await stale;
assertRetired(records.find(d=>d.id===3));
eq(a.status.tier,'far');almost(a.status.phaseSeconds,lateState.phaseSeconds);eq(a.root.children.length,1);
a.setProjectedSize(82);eq(a.status.tier,'far');eq(a.status.pendingTier,null);
a.setProjectedSize(70,{pinNear:true});const malformed=await last('near',5);
malformed.fire('bad');await a.whenSettled();ok(a.status.error?.message.includes('durations'));
eq(a.status.tier,'far');eq(fc.n,0);assertRetired(records.find(d=>d.id===5));
a.retry();const back=await last('near',6);
a.update(.33,2.7);
const returnPhase=a.status.phaseSeconds;
render(a,'pending-near-old-far');
const returnSettle=a.whenSettled();back.fire('done');await returnSettle;
eq(a.status.tier,'near');almost(a.status.phaseSeconds,returnPhase);eq(fc.n,1);assertRetired(records.find(d=>d.id===4));
render(a,'return-near-live-phase');

a.setProjectedSize(43);const lastFar=await last('far',7);
const tail=a.whenSettled();
const activeClone=countClone(current(a));
a.dispose();a.dispose();eq(a.status.disposed,true);eq(lastFar.signal.aborted,true);
eq(a.root.children.length,0);eq(a.root.parent,null);eq(activeClone.n,1);
lastFar.fire('done');await tail;
eq(a.root.children.length,0);assertRetired(records.find(d=>d.id===6));assertRetired(records.find(d=>d.id===7));
ok(a.status.cleanupError==null);

const shared=await loadVoyageGLTF(urls.near);
const sh=recordOwned(shared,'shared','cache-owner');
let leases=0,returned=0;const sharedLoader=()=>{
  leases++;let live=true;return {gltf:shared,release(){ok(live,'No double release per handle');live=false;returned++;}};
};
const x=createDeepSeaFishLOD(sharedLoader,{phaseSeconds:.91});
const y=createDeepSeaFishLOD(sharedLoader,{phaseSeconds:1.7});
await Promise.all([x.whenSettled(),y.whenSettled()]);
const xm=current(x),ym=current(y);
eq(xm.geometry,ym.geometry,'shared template geometry');ok(xm.skeleton!==ym.skeleton,'independent skeletons');
x.update(.12,2);almost(y.status.phaseSeconds,1.7);
x.dispose();eq(returned,1);eq(sh.meta.geometry,0);eq(sh.meta.texture,0);
scene.add(y.root);y.update(.15,1);r.render(scene,cam);eq(r.info.render.triangles,24000);eq(GL.getError(),0);
y.dispose();eq(leases,2);eq(returned,2);eq(sh.meta.geometry,0);
sh.release();assertRetired(sh.meta);
for(const f of records)assertRetired(f);
window.proof={done:true,timeline,renderImages:imgs,ownedRecords:records,requests:requests.map(x=>({id:x.id,tier:x.tier,aborted:x.signal.aborted})),phaseAtFarRequest:requested,phaseAtFarCommit:phaseBefore,phaseAtNearReturn:returnPhase,maxWorldBoneAngleRad:Math.max(...angular),maxWorldBoneDelta:Math.max(...translation),maxJointMatrixDelta:Math.max(...matrixDelta),lateOlderResolvedAfterFarCommit:true,childAddedObserverAdvancedPhase:true,sharedLeaseCount:leases,sharedReturnCount:returned,gpu:GL.getParameter(GL.VERSION)};
r.dispose();
