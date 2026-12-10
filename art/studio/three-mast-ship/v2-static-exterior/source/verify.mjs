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
const [source,near,out,game]=process.argv.slice(2);
assert(game&&out);
const local=dirname(fileURLToPath(import.meta.url)),deps=resolve(dirname(createRequire(import.meta.url).resolve('three')),'../..');
const files={'/source.glb':readFileSync(source),'/model.glb':readFileSync(near)};
const pins={'src/render/scene/asset-gltf.js':'55b0405ac894000d7d2028a34a343263dee15496','src/render/scene/gltf-resource.js':'13674d85070ce2608188063747acdd3cd4f36418','src/startup/cover-state.js':'c2a0b5b78bb675f6cb639e98bedab07a63b545e3'};
for(const [p,want]of Object.entries(pins)){
 const a=readFileSync(resolve(game,p));assert.equal(createHash('sha1').update('blob '+a.length+'\0').update(a).digest('hex'),want,p);
}
assert.equal(createHash('sha256').update(files['/source.glb']).digest('hex'),'005c9995e1b887e28f6833788c4504734e3da9c9ddfcd3fc400941b9080d5058');
const exact={};
for(const [file,b]of Object.entries(files).slice(1)){
 const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),m=j.meshes[0],p=m.primitives[0];
 assert(!j.extensionsRequired?.length&&j.buffers.length===1&&!j.buffers[0].uri);
 assert(j.images.length===1&&j.images.every(i=>i.bufferView!==undefined&&!i.uri));
 assert(j.meshes.length===1&&m.primitives.length===1&&!p.targets&&!(j.animations?.length));
 exact[file]={hash:createHash('sha256').update(b).digest('hex'),bytes:b.length,triangles:j.accessors[p.indices].count/3};
}
const code=`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {loadVoyageGLTF,disposeVoyageObject} from ${JSON.stringify(resolve(game,'src/render/scene/asset-gltf.js'))};
const canvas=document.querySelector('canvas'),w=768,h=768;
const r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setSize(w,h);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.setClearColor(0x000000,0);
const scene=new T.Scene(),k=new T.DirectionalLight('#ffe8c7',2.55),fill=new T.DirectionalLight('#afdbeb',1.65),hemi=new T.HemisphereLight('#dbe9ef','#465354',1.83);
k.position.set(2.4,1.8,1.7);fill.position.set(1.4,1.0,-1.7);
scene.add(k,fill,hemi);
const cam=new T.OrthographicCamera(-.64,.64,.64,-.64,.03,10);
const vs={front:[0,0,2.4],quarter:[2.2,.71,1.6],side:[2.4,0,0],rear:[0,0,-2.4],other:[-1.56,.64,-2.0],top:[.0,2.4,.001],distance:[2.2,.56,1.6]};
function shot(root,v='quarter',fog=false){
 const wide=v==='distance'?1.61:.64;
 cam.left=cam.bottom=-wide;cam.right=cam.top=wide;cam.updateProjectionMatrix();
 cam.position.fromArray(vs[v]);cam.up.set(...(v==='top'?[0,0,-1]:[0,1,0]));cam.lookAt(0,0,0);
 scene.fog=fog?new T.FogExp2(0x243f47,.17):null;scene.background=fog?new T.Color(0x263d43):null;
 scene.add(root);r.render(scene,cam);scene.remove(root);
 const g=r.getContext(),p=new Uint8Array(w*h*4);g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,p);
 return {img:canvas.toDataURL().split(',')[1],p,gl:g.getError(),tris:r.info.render.triangles,calls:r.info.render.calls};
}
function compare(a,b){
 let i=0,j=0,delta=0;
 for(let q=3;q<a.length;q+=4){
  const x=a[q]>127,y=b[q]>127;if(x||y)j++;
  if(x&&y){i++;delta+=Math.abs(a[q-1]-b[q-1])+Math.abs(a[q-2]-b[q-2])+Math.abs(a[q-3]-b[q-3]);}
 }
 return {iou:i/j,meanRGBDelta:delta/(3*i)};
}
window.audit=async()=>{
 const pre=new AbortController();pre.abort(new DOMException('fixture-pre','AbortError'));
 const preAbort=await loadVoyageGLTF('/model.glb',pre.signal).then(()=>false,e=>e===pre.signal.reason);
 const inFlight=new AbortController();
 const delayed=loadVoyageGLTF('/slow-model.glb',inFlight.signal).then(()=>false,e=>e===inFlight.signal.reason);
 while(!await fetch('/slow-model-started').then(r=>r.json()))await new Promise(r=>setTimeout(r,5));
 inFlight.abort(new DOMException('fixture-inflight','AbortError'));
 const fetchedAbort=await delayed;
 const rejectedOriginal=await loadVoyageGLTF('/source.glb').then(()=>null,e=>String(e));
 const base=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/source.glb');
 const n=await loadVoyageGLTF('/model.glb');
 const images={},metrics={};let g=0;
 for(const v of Object.keys(vs)){
  const a=shot(base.scene,v,v==='distance'),b=shot(n.scene,v,v==='distance');
  // Compare silhouette of the transparent foreground, not the fog preview background.
  const masks=v==='distance'?[shot(base.scene,v),shot(n.scene,v)]:[a,b];
  g+=a.gl+b.gl+masks[0].gl+masks[1].gl;
  metrics[v]={near:compare(masks[0].p,masks[1].p),triangles:[a.tris,b.tris],calls:[a.calls,b.calls]};
  if(['front','quarter','side','rear','distance'].includes(v))Object.assign(images,{['source-'+v]:a.img,['near-'+v]:b.img});
 }
 const hero=shot(n.scene,'quarter',true);images.hero=hero.img;g+=hero.gl;
 const twin=await loadVoyageGLTF('/model.glb');
 const m=n.scene.children.find(o=>o.isMesh),m2=twin.scene.children.find(o=>o.isMesh);
 const independent=m.geometry!==m2.geometry&&m.material!==m2.material&&m.material.map!==m2.material.map;
 let geom=0,material=0,textures=0;
 m.geometry.addEventListener('dispose',()=>geom++);m.material.addEventListener('dispose',()=>material++);
 for(const t of new Set(Object.values(m.material).filter(x=>x?.isTexture)))t.addEventListener('dispose',()=>textures++);
 const before=shot(twin.scene,'quarter');
 disposeVoyageObject(n.scene);
 const after=shot(twin.scene,'quarter');
 const activeAfterRelease=before.p.every((x,i)=>x===after.p[i]);
 g+=before.gl+after.gl;
 for(const other of [twin,base])disposeVoyageObject(other.scene);
 return {metrics,rejectedOriginal,images,error:g,abort:{preAbort,fetchedAbort},independent,activeAfterRelease,release:{geom,material,textures}};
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
 assert.deepEqual(errors,[]);assert.equal(v.error,0);
 assert.deepEqual(v.abort,{preAbort:true,fetchedAbort:true});assert(seenSlow&&slowClosed);
 assert(v.independent&&v.activeAfterRelease);assert(/meshopt.*decoder/i.test(v.rejectedOriginal),v.rejectedOriginal);
 assert.deepEqual(v.release,{geom:1,material:1,textures:1});
 for(const m of Object.values(v.metrics)){
  assert.deepEqual(m.calls,[1,1]);assert.deepEqual(m.triangles,[931450,exact['/model.glb'].triangles]);
  assert(m.near.iou>.983&&m.near.meanRGBDelta<15,JSON.stringify(m));
 }
 assert(v.metrics.distance.near.iou>.991);
 assert(exact['/model.glb'].bytes<5100000&&exact['/model.glb'].triangles<111000);
}finally{await browser?.close();await new Promise(r=>server.close(r));}
