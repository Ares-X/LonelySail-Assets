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
assert.equal(createHash('sha256').update(files['/source.glb']).digest('hex'),'c0760b50e40fa4ef802c3ab3b83cd5f22c222450d68aef7230a87a5a71d8fdde');
const exact={};
for(const [file,b]of Object.entries(files).slice(1)){
 const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),m=j.meshes[0],p=m.primitives[0];
 assert(!j.extensionsRequired?.length&&j.buffers.length===1&&!j.buffers[0].uri);
 assert(j.images.length===3&&j.images.every(i=>i.bufferView!==undefined&&!i.uri));
 assert(j.meshes.length===1&&m.primitives.length===1&&p.targets.length===1&&j.animations[0].name==='Crest');
 exact[file]={hash:createHash('sha256').update(b).digest('hex'),bytes:b.length,triangles:j.accessors[p.indices].count/3};
}
const code=`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {loadVoyageGLTF,disposeVoyageObject} from ${JSON.stringify(resolve(game,'src/render/scene/asset-gltf.js'))};
import {createSpikedCrest} from './runtime.mjs';
const canvas=document.querySelector('canvas'),w=768,h=768;
const r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setSize(w,h);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.setClearColor(0x000000,0);
const scene=new T.Scene(),k=new T.DirectionalLight('#fff0d5',2.7),fill=new T.DirectionalLight('#9bc9ec',1.75),hemi=new T.HemisphereLight('#d5e9f1','#405262',2.1);
k.position.set(-1.9,2.3,1.6);fill.position.set(1.5,1.25,-1.8);
scene.add(k,fill,hemi);
const cam=new T.OrthographicCamera(-.65,.65,.65,-.65,.04,10);
const vs={front:[0,0,2.4],quarter:[-1.35,.93,2.2],side:[2.4,0,0],rear:[.8,.35,-2.2],top:[.0,2.4,.001]};
function shot(root,v='quarter',fog=false){
 cam.position.fromArray(vs[v]);cam.up.set(0,1,0);cam.lookAt(0,0,0);
 scene.fog=fog?new T.FogExp2(0x153342,.17):null;scene.background=fog?new T.Color(0x153342):null;
 scene.add(root);r.render(scene,cam);scene.remove(root);
 const g=r.getContext(),p=new Uint8Array(w*h*4);g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,p);
 return {img:canvas.toDataURL().split(',')[1],p,gl:g.getError(),tris:r.info.render.triangles,calls:r.info.render.calls};
}
function silhouette(a,b){
 let n=0,d=0,x0=w,x1=-1,y0=h,y1=-1,delta=0;
 for(let i=3;i<a.length;i+=4){
  const x=a[i]>127,y=b[i]>127;
  if(x||y){d++;const q=(i-3)/4,px=q%w,py=Math.floor(q/w);x0=Math.min(x0,px);x1=Math.max(x1,px);y0=Math.min(y0,py);y1=Math.max(y1,py);}
  if(x&&y){n++;delta+=Math.abs(a[i-1]-b[i-1])+Math.abs(a[i-2]-b[i-2])+Math.abs(a[i-3]-b[i-3]);}
 }
 return {iou:n/d,minMargin:Math.min(x0,y0,w-1-x1,h-1-y1),meanArtChannelDelta:delta/(3*n)};
}
function maskDifference(a,b){
 let n=0;for(let i=3;i<a.length;i+=4){if((a[i]>127)!==(b[i]>127))n++;}return n;
}
function neutral(data){data.scene.traverse(o=>{if(o.isMesh&&o.morphTargetInfluences)o.morphTargetInfluences.fill(0);});}
function subMotion(o){
 const v=o.mesh.geometry.attributes.position,a=new T.Vector3(),b=new T.Vector3();let peak=0,core=0,rise=-Infinity,fall=Infinity;
 for(const t of [0,.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,6.5]){
  o.setAmbient(t);
  for(let i=0;i<v.count;i++){
   a.fromBufferAttribute(v,i);o.mesh.getVertexPosition(i,b);
   const dist=a.distanceTo(b);
   if(a.x>.273&&a.y>.118&&a.z>-.14){peak=Math.max(peak,dist);rise=Math.max(rise,b.y-a.y);fall=Math.min(fall,b.y-a.y);}
   if(a.x<.15||a.z<-.14)core=Math.max(core,dist);
  }
 }
 return {peak,core,rise,fall};
}
window.audit=async()=>{
 const pre=new AbortController();pre.abort(new DOMException('fixture-pre','AbortError'));
 const preAbort=await loadVoyageGLTF('/model.glb',pre.signal).then(()=>false,e=>e===pre.signal.reason);
 const inFlight=new AbortController();
 const delayed=loadVoyageGLTF('/slow-model.glb',inFlight.signal).then(()=>false,e=>e===inFlight.signal.reason);
 while(!await fetch('/slow-model-started').then(r=>r.json())) await new Promise(r=>setTimeout(r,5));
 inFlight.abort(new DOMException('fixture-inflight','AbortError'));
 const fetchedAbort=await delayed;
 const base=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/source.glb');
 const n=await loadVoyageGLTF('/model.glb'),f=await loadVoyageGLTF('/lod-2.glb');
 base.scene.rotation.y=-Math.PI/2;neutral(n);neutral(f);
 const images={},metrics={};let g=0;
 for(const v of Object.keys(vs)){
  const a=shot(base.scene,v),b=shot(n.scene,v),c=shot(f.scene,v);
  g+=a.gl+b.gl+c.gl;
  metrics[v]={near:silhouette(a.p,b.p),far:silhouette(a.p,c.p),triangles:[a.tris,b.tris,c.tris],calls:[a.calls,b.calls,c.calls]};
  if(v==='front'||v==='quarter'||v==='side'||v==='top')Object.assign(images,{['source-'+v]:a.img,['near-'+v]:b.img,['far-'+v]:c.img});
 }
 const a=createSpikedCrest(n,{ambient:true,phaseSeconds:.55}),b=createSpikedCrest(n,{ambient:true,phaseSeconds:3.3}),l=createSpikedCrest(f);
 const receipt1=b.mesh.morphTargetInfluences.slice();
 const own=a.mesh.morphTargetInfluences!==b.mesh.morphTargetInfluences;
 const hd=a.mesh.geometry.boundingSphere.radius;
 a.update(.45);
 const independent=b.mesh.morphTargetInfluences.every((x,i)=>x===receipt1[i]);
 const nm=subMotion(a),fm=subMotion(l);
 a.setAmbient(6.95);a.update(.10);
 const loopOK=Math.abs(a.phase()-.05)<1e-10;
 const bakedPose=a.mesh.morphTargetInfluences[0];a.update(.42,0);
 const pauseOK=a.mesh.morphTargetInfluences[0]===bakedPose;
 const once=createSpikedCrest(n);
 const freshIdle=once.mesh.morphTargetInfluences[0]===0;
 once.start();once.update(2.25);const started=once.mesh.morphTargetInfluences[0]>.88;
 once.update(8);const rested=once.mesh.morphTargetInfluences[0]===0&&once.phase()===7;
 once.start();once.update(1.6);once.stop();
 const stopped=once.mesh.morphTargetInfluences[0]===0&&once.mesh.geometry.boundingSphere.radius===hd;
 once.dispose();once.dispose();once.update(.1);
 const phase=[],frames=[];
 for(const [i,t]of [.35,1.6,3,5.3].entries()){
  a.setAmbient(t);
  const z=shot(a.root,'front'),q=shot(a.root,'quarter');
  images['crest-front-'+i]=z.img;images['crest-quarter-'+i]=q.img;frames.push(z.p);
  g+=z.gl+q.gl;phase.push(a.mesh.morphTargetInfluences[0]);
 }
 const hero=shot(n.scene,'quarter',true);images.hero=hero.img;g+=hero.gl;
 a.dispose();const stoppedWeight=a.mesh.morphTargetInfluences[0];a.dispose();a.update(.4);const releaseIdempotent=a.mesh.morphTargetInfluences[0]===stoppedWeight;
 b.update(.75);const activeAfterRelease=b.mesh.morphTargetInfluences.some((x,i)=>x!==receipt1[i]);b.dispose();l.dispose();
 const pg=n.scene.children.find(x=>x.isMesh)??n.scene.getObjectByName('KrakenSkin');let geom=0,material=0,textures=0;
 pg.geometry.addEventListener('dispose',()=>geom++);pg.material.addEventListener('dispose',()=>material++);
 for(const p of new Set(Object.values(pg.material).filter(x=>x?.isTexture)))p.addEventListener('dispose',()=>textures++);
 disposeVoyageObject(n.scene);disposeVoyageObject(f.scene);disposeVoyageObject(base.scene);
 return {metrics,images,error:g,nearMotion:nm,farMotion:fm,phase,silhouettePhasePixelDiff:maskDifference(frames[0],frames[2]),onceOK:freshIdle&&started&&rested&&stopped,own,independent,activeAfterRelease,releaseIdempotent,abort:{preAbort,fetchedAbort},loopOK,pauseOK,release:{geom,material,textures}};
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
 assert.deepEqual(errors,[]);assert.equal(v.error,0);assert(v.own&&v.independent&&v.activeAfterRelease);
 assert.deepEqual(v.abort,{preAbort:true,fetchedAbort:true});
 assert(v.loopOK&&v.pauseOK&&v.onceOK&&v.releaseIdempotent&&seenSlow&&slowClosed);
 assert.deepEqual(v.release,{geom:1,material:1,textures:3});
 assert(v.silhouettePhasePixelDiff>850);
 for(const q of [v.nearMotion,v.farMotion])assert(q.peak>.027&&q.rise>.012&&q.fall<-.005&&q.core===0,JSON.stringify(q));
 for(const m of Object.values(v.metrics)){
  assert.deepEqual(m.calls,[1,1,1]);assert(m.near.iou>.973&&m.far.iou>.94&&m.near.minMargin>18&&m.far.minMargin>18,JSON.stringify(m));
  assert(m.near.meanArtChannelDelta<24,JSON.stringify(m));
 }
 assert(exact['/model.glb'].triangles<36100&&exact['/lod-2.glb'].triangles<12100);
 assert(exact['/model.glb'].bytes<3800000&&exact['/lod-2.glb'].bytes<1500000);
}finally{await browser?.close();await new Promise(r=>server.close(r));}
