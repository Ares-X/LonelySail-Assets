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
assert.equal(createHash('sha256').update(files['/source.glb']).digest('hex'),'ac10ae45691a01a63305030a82cffd89244b827d28bfbaf6d58c23db2af24a9a');
const exact={};
for(const [file,b]of Object.entries(files).slice(1)){
 const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),m=j.meshes[0],p=m.primitives[0];
 assert(!j.extensionsRequired?.length&&j.buffers.length===1&&!j.buffers[0].uri);
 assert(j.images.length===1&&j.images.every(i=>i.bufferView!==undefined&&!i.uri));
 assert(j.meshes.length===1&&m.primitives.length===1&&p.targets.length===3&&j.animations[0].name==='GlideTrimDemo');
 exact[file]={hash:createHash('sha256').update(b).digest('hex'),bytes:b.length,triangles:j.accessors[p.indices].count/3};
}
const code=`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {loadVoyageGLTF,disposeVoyageObject} from ${JSON.stringify(resolve(game,'src/render/scene/asset-gltf.js'))};
import {createSymmetricalWhaleGlide} from './runtime.mjs';
const canvas=document.querySelector('canvas'),w=768,h=768;
const r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setSize(w,h);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.setClearColor(0x000000,0);
const scene=new T.Scene(),k=new T.DirectionalLight('#fff0d5',2.7),fill=new T.DirectionalLight('#9bc9ec',1.75),hemi=new T.HemisphereLight('#d5e9f1','#405262',2.1),under=new T.DirectionalLight('#91c9e7',1.4);
k.position.set(-1.9,2.3,1.6);fill.position.set(1.5,1.25,-1.8);
under.position.set(.35,-1.5,1.3);scene.add(k,fill,hemi,under);
const cam=new T.OrthographicCamera(-.65,.65,.65,-.65,.04,10);
const vs={front:[0,0,2.4],quarter:[1.87,.86,1.35],side:[2.4,0,0],rear:[-.36,.26,-2.2],top:[.0,2.4,.001],underside:[.33,-2.4,.01]};
function shot(root,v='quarter',fog=false){
 cam.position.fromArray(vs[v]);cam.up.set(...((v==='top'||v==='underside')?[0,0,-1]:[0,1,0]));cam.lookAt(0,0,0);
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
function displacement(o){
 const p=o.mesh.geometry.attributes.position,a=new T.Vector3(),b=new T.Vector3();
 let tail=0,port=0,star=0,head=0,ts=0,ps=0,ss=0,tc=0,pc=0,sc=0;
 for(let i=0;i<p.count;i++){
  a.fromBufferAttribute(p,i);o.mesh.getVertexPosition(i,b);
  const d=a.distanceTo(b),y=b.y-a.y;
  if(a.z<-.4){tail=Math.max(tail,d);ts+=y;tc++;}
  if(a.x<-.145&&a.z>-.08){port=Math.max(port,d);ps+=y;pc++;}
  if(a.x>.145&&a.z>-.08){star=Math.max(star,d);ss+=y;sc++;}
  if(a.z>.261)head=Math.max(head,d);
 }
 return {tail,port,star,head,averageY:[ts/tc,ps/pc,ss/sc]};
}
const pose=o=>o.mesh.morphTargetInfluences.slice();
function tune(o,p,b,fps=60,seconds=2){
 o.setTrim(p,b);for(let i=0;i<fps*seconds;i++)o.update(1/fps);
}
function movement(o){
 tune(o,1,0);const pitchPositive=displacement(o);
 tune(o,-1,0);const pitchNegative=displacement(o);
 tune(o,0,1);const bankPositive=displacement(o);
 tune(o,0,-1);const bankNegative=displacement(o);
 tune(o,0,0,60,5);const neutral=displacement(o);
 return {pitchPositive,pitchNegative,bankPositive,bankNegative,neutral};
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
 neutral(n);neutral(f);
 const images={},metrics={};let g=0;
 for(const v of Object.keys(vs)){
  const a=shot(base.scene,v),b=shot(n.scene,v),c=shot(f.scene,v);
  g+=a.gl+b.gl+c.gl;
  metrics[v]={near:silhouette(a.p,b.p),far:silhouette(a.p,c.p),triangles:[a.tris,b.tris,c.tris],calls:[a.calls,b.calls,c.calls]};
  if(v==='front'||v==='quarter'||v==='side'||v==='top'||v==='underside')Object.assign(images,{['source-'+v]:a.img,['near-'+v]:b.img,['far-'+v]:c.img});
 }
 const a=createSymmetricalWhaleGlide(n),b=createSymmetricalWhaleGlide(n),l=createSymmetricalWhaleGlide(f);
 b.setDemo(3.3);
 const receipt1=pose(b);
 const own=a.mesh.morphTargetInfluences!==b.mesh.morphTargetInfluences;
 tune(a,.75,.4);
 const independent=pose(b).every((x,i)=>x===receipt1[i]);
 const mNear=movement(a),mFar=movement(l);
 const rates=[30,60,120].map(rate=>{
  const t=createSymmetricalWhaleGlide(n);tune(t,.86,-.35,rate,2);const z=pose(t);t.dispose();return z;
 });
 const orderError=Math.max(...rates[0].map((x,i)=>Math.max(Math.abs(x-rates[1][i]),Math.abs(x-rates[2][i]))));
 a.setDemo(3.5);const lastDemo=pose(a);a.setTrim(.8,.5);
 const cutError=Math.max(...pose(a).map((x,i)=>Math.abs(x-lastDemo[i])));
 a.setDemo(9.96);a.update(.1);
 const loopOK=Math.abs(a.phase()-.06)<1e-7;
 const paused=pose(a);a.update(.42,0);const pauseOK=pose(a).every((x,i)=>x===paused[i]);
 const phase=[],frames=[];
 for(const [i,t]of [0,3.55,5.75,7.2].entries()){
  a.setDemo(t);
  const p=shot(a.root,'side'),z=shot(a.root,'underside'),q=shot(a.root,'quarter');
  images['trim-side-'+i]=p.img;images['trim-under-'+i]=z.img;images['trim-quarter-'+i]=q.img;
  frames.push([p.p,z.p]);g+=p.gl+z.gl+q.gl;phase.push(pose(a));
 }
 const hero=shot(n.scene,'quarter',true);images.hero=hero.img;g+=hero.gl;
 a.dispose();const stoppedState=pose(a);a.dispose();a.update(.4);const releaseIdempotent=pose(a).every((x,i)=>x===stoppedState[i]);
 b.update(1.4);const activeAfterRelease=pose(b).some((x,i)=>x!==receipt1[i]);b.dispose();l.dispose();
 const pg=n.scene.children.find(x=>x.isMesh)??n.scene.getObjectByName('SymmetricalWhaleSkin');let geom=0,material=0,textures=0;
 pg.geometry.addEventListener('dispose',()=>geom++);pg.material.addEventListener('dispose',()=>material++);
 for(const p of new Set(Object.values(pg.material).filter(x=>x?.isTexture)))p.addEventListener('dispose',()=>textures++);
 disposeVoyageObject(n.scene);disposeVoyageObject(f.scene);disposeVoyageObject(base.scene);
 return {metrics,images,error:g,mNear,mFar,phase,sideTrimPixelDiff:maskDifference(frames[0][0],frames[1][0]),
  bankPixelDiff:maskDifference(frames[2][1],frames[3][1]),orderError,cutError,own,independent,activeAfterRelease,
  releaseIdempotent,abort:{preAbort,fetchedAbort},loopOK,pauseOK,release:{geom,material,textures}};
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
 assert(v.loopOK&&v.pauseOK&&v.releaseIdempotent&&seenSlow&&slowClosed);
 assert.deepEqual(v.release,{geom:1,material:1,textures:1});
 assert(v.sideTrimPixelDiff>150&&v.bankPixelDiff>65);
 assert(v.orderError<1e-10&&v.cutError===0);
 for(const q of [v.mNear,v.mFar]){
  assert(q.pitchPositive.averageY.every(x=>x>.007)&&q.pitchNegative.averageY.every(x=>x<-.007));
  assert(Math.abs(q.bankPositive.averageY[0])<.0003&&q.bankPositive.averageY[1]<-.005&&q.bankPositive.averageY[2]>.005);
  assert(Math.abs(q.bankNegative.averageY[0])<.0003&&q.bankNegative.averageY[1]>.005&&q.bankNegative.averageY[2]<-.005);
  assert(Object.values(q).every(p=>p.head===0)&&Math.max(q.neutral.tail,q.neutral.port,q.neutral.star)<1e-5);
 }
 for(const m of Object.values(v.metrics)){
  assert.deepEqual(m.calls,[1,1,1]);assert.deepEqual(m.triangles,[112170,20000,7200]);
  assert(m.near.iou>.98&&m.far.iou>.96&&m.near.meanArtChannelDelta<20,JSON.stringify(m));
 }
 assert(exact['/model.glb'].bytes<1450000&&exact['/lod-2.glb'].bytes<650000);
}finally{await browser?.close();await new Promise(r=>server.close(r));}
