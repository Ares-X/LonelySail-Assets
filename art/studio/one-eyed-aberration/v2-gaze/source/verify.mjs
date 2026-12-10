// Usage: CHROMIUM_PATH=/tmp/chromium node package/source/verify.mjs source.glb package/model.glb package/lod-2.glb results GAME
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import http from 'node:http';
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
const [source,near,far,out,game]=process.argv.slice(2);
assert(game&&out);
const local=dirname(fileURLToPath(import.meta.url)),deps=resolve(dirname(createRequire(import.meta.url).resolve('three')),'../..');
const files={'/source.glb':readFileSync(source),'/model.glb':readFileSync(near),'/lod-2.glb':readFileSync(far)};
const pins={'src/render/scene/asset-gltf.js':'55b0405ac894000d7d2028a34a343263dee15496','src/render/scene/gltf-resource.js':'13674d85070ce2608188063747acdd3cd4f36418','src/startup/cover-state.js':'c2a0b5b78bb675f6cb639e98bedab07a63b545e3'};
for(const [p,want]of Object.entries(pins)){
 const a=readFileSync(resolve(game,p));assert.equal(createHash('sha1').update('blob '+a.length+'\0').update(a).digest('hex'),want,p);
}
assert.equal(createHash('sha256').update(files['/source.glb']).digest('hex'),'1f0e8dd1d5fef9252d7d69d04f47d8203bdc35c52ac08bae1c52af4c66065bbe');
const exact={};
for(const [file,b]of Object.entries(files).slice(1)){
 const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),m=j.meshes[0],p=m.primitives[0];
 assert(!j.extensionsRequired?.length&&j.buffers.length===1&&!j.buffers[0].uri);
 assert(j.images.length===3&&j.images.every(i=>i.bufferView!==undefined&&!i.uri));
 assert(j.meshes.length===1&&m.primitives.length===1&&p.targets.length===2&&j.animations[0].name==='Survey');
 exact[file]={hash:createHash('sha256').update(b).digest('hex'),bytes:b.length,triangles:j.accessors[p.indices].count/3};
}
const code=`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {loadVoyageGLTF,disposeVoyageObject} from ${JSON.stringify(resolve(game,'src/render/scene/asset-gltf.js'))};
import {createAberrationGaze} from './runtime.mjs';
const canvas=document.querySelector('canvas'),w=704,h=704;
const r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setSize(w,h);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.setClearColor(0x000000,0);
const scene=new T.Scene(),k=new T.DirectionalLight('#ffeacb',2.2),fill=new T.DirectionalLight('#9bc9ec',1.4),hemi=new T.HemisphereLight('#d5e9f1','#32445b',1.74);
k.position.set(-1.9,2.3,1.6);fill.position.set(1.5,1.25,-1.8);
scene.add(k,fill,hemi);
const cam=new T.OrthographicCamera(-.61,.61,.61,-.61,.04,10);
const vs={front:[0,0,2.4],quarter:[.96,.49,2.2],side:[2.4,0,0],rear:[.4,.22,-2.2],top:[.0,2.4,.001]};
function shot(root,v='quarter',fog=false){
 const close=v==='eye';
 cam.left=cam.bottom=close?-.118:-.61;cam.right=cam.top=close?.118:.61;cam.updateProjectionMatrix();
 cam.position.fromArray(close?[-.0053,.0681,2.4]:vs[v]);cam.up.set(0,1,0);cam.lookAt(...(close?[-.0053,.0681,0]:[0,0,0]));
 scene.fog=fog?new T.FogExp2(0x1a3742,.13):null;scene.background=fog?new T.Color(0x193741):null;
 scene.add(root);r.render(scene,cam);scene.remove(root);
 const g=r.getContext(),p=new Uint8Array(w*h*4);g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,p);
 return {img:canvas.toDataURL().split(',')[1],p,gl:g.getError(),tris:r.info.render.triangles,calls:r.info.render.calls};
}
function similarity(a,b){
 let m=0,j=0,delta=0;
 for(let i=3;i<a.length;i+=4){
  const x=a[i]>127,y=b[i]>127;if(x||y)j++;
  if(x&&y){m++;delta+=Math.abs(a[i-1]-b[i-1])+Math.abs(a[i-2]-b[i-2])+Math.abs(a[i-3]-b[i-3]);}
 }
 return {iou:m/j,meanArtChannelDelta:delta/(3*m)};
}
function change(a,b,eye){
 let changedInside=0,changedOutside=0,changedRobust=0;
 const rr=w*(eye?.080/.236:.080/1.22);
 const cx=w*(eye?.5:.5-.0053/1.22),cy=h*(eye?.5:.5+.0681/1.22);
 for(let i=0;i<a.length;i+=4){
  const p=i/4,x=p%w,y=Math.floor(p/w);
  const delta=Math.max(...[0,1,2,3].map(j=>Math.abs(a[i+j]-b[i+j])));
  if(delta>8){
   if(Math.hypot(x-cx,y-cy)<rr+3)changedInside++;else changedOutside++;
   if(delta>20)changedRobust++;
  }
 }
 return {changedInside,changedOutside,changedRobust};
}
const WT=m=>m.mesh.morphTargetInfluences.slice();
function centralDelta(m){
 const idx=m.mesh.geometry.attributes.position,a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3();
 let num=0;
 for(let i=0;i<idx.count;i++){
  a.fromBufferAttribute(idx,i);
  if(a.z<.49||Math.hypot(a.x+.0053,a.y-.0681)>.03)continue;
  m.mesh.getVertexPosition(i,b);c.add(b.sub(a));num++;
 }
 return {num,delta:c.divideScalar(num).toArray()};
}
function simpleTrack(a,screen,tweak={}){
 const result={};let g=0;
 const names={left:[-.9,0,1],right:[.9,0,1],up:[0,.9,1],down:[0,-.9,1],back:[0,0,-1],diag:[.9,.9,1]};
 for(const [k,[x,y,z]]of Object.entries(names)){
  a.setLookLocal(x,y,z);const initial=WT(a);a.update(1/120,0);const first=WT(a);
  for(let i=0;i<65;i++)a.update(1/60,0);
  result[k]={firstStep:Math.hypot(first[0]-initial[0],first[1]-initial[1]),weight:WT(a),central:centralDelta(a)};
  if(tweak.takeImages&&(['left','right','up','down'].includes(k))){
   const q=shot(a.root,'eye');const full=shot(a.root,'front');
   screen[k]={img:q.img,full:full.img,p:q.p,fullPx:full.p};g+=q.gl+full.gl;
  }
 }
 return {result,error:g};
}
window.audit=async()=>{
 const pre=new AbortController();pre.abort(new DOMException('fixture-pre','AbortError'));
 const preAbort=await loadVoyageGLTF('/model.glb',pre.signal).then(()=>false,e=>e===pre.signal.reason);
 const inFlight=new AbortController();
 const delayed=loadVoyageGLTF('/slow-model.glb',inFlight.signal).then(()=>false,e=>e===inFlight.signal.reason);
 while(!await fetch('/slow-model-started').then(r=>r.json()))await new Promise(r=>setTimeout(r,5));
 inFlight.abort(new DOMException('fixture-inflight','AbortError'));
 const fetchedAbort=await delayed;
 const base=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/source.glb');
 const n=await loadVoyageGLTF('/model.glb'),f=await loadVoyageGLTF('/lod-2.glb');
 base.scene.rotation.y=-Math.PI/2;
 const images={},metrics={};let gl=0;
 for(const v of [...Object.keys(vs),'eye']){
  const a=shot(base.scene,v),b=shot(n.scene,v),c=shot(f.scene,v);
  gl+=a.gl+b.gl+c.gl;
  metrics[v]={near:similarity(a.p,b.p),far:similarity(a.p,c.p),triangles:[a.tris,b.tris,c.tris],calls:[a.calls,b.calls,c.calls]};
  if(['front','quarter','side','eye'].includes(v))Object.assign(images,{['source-'+v]:a.img,['near-'+v]:b.img,['far-'+v]:c.img});
 }
 const a=createAberrationGaze(n,{phaseSeconds:0}),b=createAberrationGaze(n,{phaseSeconds:2}),l=createAberrationGaze(f);
 const i=WT(b), own=a.mesh.morphTargetInfluences!==b.mesh.morphTargetInfluences;
 const rNear={},rFar={};
 const ma=simpleTrack(a,rNear,{takeImages:true}),mf=simpleTrack(l,rFar);
 gl+=ma.error+mf.error;
 const loop=createAberrationGaze(n,{phaseSeconds:8.96});loop.update(.1);
 const wk=WT(loop);const loopOK=Math.abs(loop.getPhase()-.06)<1e-8;
 loop.update(.4,0);const pauseOK=Math.abs(loop.getPhase()-.06)<1e-8&&WT(loop).every((x,i)=>x===wk[i]);
 loop.dispose();const stopped=WT(loop);loop.dispose();loop.update(.4);const idempotent=WT(loop).every((x,i)=>x===stopped[i]);
 const independent=WT(b).every((x,j)=>i[j]===x);
 for(const [k,z]of Object.entries(rNear))images['track-'+k]=z.img;
 const leftRightClose=change(rNear.left.p,rNear.right.p,true);
 const leftRightFull=change(rNear.left.fullPx,rNear.right.fullPx,false);
 const upDownClose=change(rNear.up.p,rNear.down.p,true);
 const hero=shot(n.scene,'quarter',true);gl+=hero.gl;images.hero=hero.img;
 a.dispose();l.dispose();
 b.update(1.2);const activeAfterRelease=WT(b).some((x,j)=>i[j]!==x);b.dispose();
 const pg=n.scene.getObjectByName('AberrationSkin');
 let geom=0,material=0,textures=0;
 pg.geometry.addEventListener('dispose',()=>geom++);pg.material.addEventListener('dispose',()=>material++);
 for(const p of new Set(Object.values(pg.material).filter(x=>x?.isTexture)))p.addEventListener('dispose',()=>textures++);
 disposeVoyageObject(n.scene);disposeVoyageObject(f.scene);disposeVoyageObject(base.scene);
 return {images,metrics,gl,own,independent,activeAfterRelease,idempotent,abort:{preAbort,fetchedAbort},loopOK,pauseOK,
  motion:{near:ma.result,far:mf.result},leftRightClose,leftRightFull,upDownClose,release:{geom,material,textures}};
};
`;
const js=(await build({stdin:{contents:code,resolveDir:local},bundle:true,write:false,format:'iife',nodePaths:[deps]})).outputFiles[0].text;
let seenSlow=false,slowClosed=false;
const server=http.createServer((q,r)=>{
 if(q.url==='/'){r.setHeader('Content-Type','text/html; charset=utf-8');return r.end('<canvas></canvas><script>window.LoneSailCover={readAssetFile:()=>null};</script><script src="/qa.js"></script>');}
 if(q.url==='/qa.js'){r.setHeader('Content-Type','application/javascript; charset=utf-8');return r.end(js);}
 if(q.url==='/slow-model-started')return r.end(JSON.stringify(seenSlow));
 if(q.url==='/slow-model.glb'){
  seenSlow=true;
  const timer=setTimeout(()=>{r.setHeader('Content-Type','model/gltf-binary');r.end(files['/model.glb']);},8000);
  r.on('close',()=>{slowClosed=!r.writableFinished;clearTimeout(timer);});
  return;
 }
 if(files[q.url]){r.setHeader('Content-Type','model/gltf-binary');return r.end(files[q.url]);}
 r.statusCode=404;r.end();
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));mkdirSync(out,{recursive:true});
let browser;
try{
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:768,height:768}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));await page.goto('http://127.0.0.1:'+server.address().port);
 const v=await page.evaluate(()=>window.audit());
 for(const [n,p]of Object.entries(v.images))writeFileSync(resolve(out,n+'.png'),Buffer.from(p,'base64'));delete v.images;
 writeFileSync(resolve(out,'verify.json'),JSON.stringify({...v,errors,assets:exact},null,2)+'\n');console.log(JSON.stringify(v,null,2));
 assert.deepEqual(errors,[]);assert.equal(v.gl,0);assert(v.own&&v.independent&&v.activeAfterRelease&&v.idempotent);
 assert.deepEqual(v.abort,{preAbort:true,fetchedAbort:true});
 assert(v.loopOK&&v.pauseOK&&seenSlow&&slowClosed);assert.deepEqual(v.release,{geom:1,material:1,textures:3});
 for(const q of [v.motion.near,v.motion.far]){
  assert(q.left.central.delta[0]<-.007&&q.right.central.delta[0]>.007);
  assert(q.up.central.delta[1]>.006&&q.down.central.delta[1]<-.006);
  assert(Math.hypot(...q.back.weight)<.01&&Math.hypot(...q.diag.weight)<=1.001);
  assert(Object.values(q).every(x=>x.firstStep<.1));
 }
 for(const m of Object.values(v.metrics)){
  assert.deepEqual(m.calls,[1,1,1]);assert.deepEqual(m.triangles,[11986,11986,4800]);
  assert(m.near.iou>.995&&m.far.iou>.955,JSON.stringify(m));
  assert(m.near.meanArtChannelDelta<20,JSON.stringify(m));
 }
 assert(v.leftRightClose.changedInside>1000&&v.upDownClose.changedInside>1000);
 assert(v.leftRightFull.changedInside>175&&v.leftRightFull.changedOutside<10);
 assert(exact['/model.glb'].bytes<1200000&&exact['/lod-2.glb'].bytes<450000);
}finally{await browser?.close();await new Promise(r=>server.close(r));}
