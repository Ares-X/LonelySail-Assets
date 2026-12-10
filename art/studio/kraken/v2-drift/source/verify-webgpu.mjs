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
assert.equal(createHash('sha256').update(files['/source.glb']).digest('hex'),'80d6cb9ed83901f474e1e3c62cdc85a857bc4a581701d47cf71cf84d4bf56448');
const exact={};
for(const [file,b]of Object.entries(files).slice(1)){
 const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),m=j.meshes[0],p=m.primitives[0];
 assert(!j.extensionsRequired?.length&&j.buffers.length===1&&!j.buffers[0].uri);
 assert(j.images.length===3&&j.images.every(i=>i.bufferView!==undefined&&!i.uri));
 assert(j.meshes.length===1&&m.primitives.length===1&&p.targets.length===2&&j.animations[0].name==='Drift');
 exact[file]={hash:createHash('sha256').update(b).digest('hex'),bytes:b.length,triangles:j.accessors[p.indices].count/3};
}
const code=`
import * as T from 'three/webgpu';
import {loadVoyageGLTF,disposeVoyageObject} from ${JSON.stringify(resolve(game,'src/render/scene/asset-gltf.js'))};
import {makeKrakenDrift} from '../package/source/runtime.mjs';
const canvas=document.querySelector('canvas'),w=256,h=256;
const r=new T.WebGPURenderer({canvas,alpha:true,antialias:false});
r.setSize(w,h);r.setClearColor(0x000000,0);await r.init();
const scene=new T.Scene(),k=new T.DirectionalLight('#fff0d5',2.95),hemi=new T.HemisphereLight('#d5e9f1','#405262',2.1);
k.position.set(-1.9,2.3,1.6);scene.add(k,hemi);
const cam=new T.OrthographicCamera(-.65,.65,.65,-.65,.04,10);
cam.position.set(1.42,.63,2.2);cam.lookAt(0,0,0);
const rt=new T.RenderTarget(w,h,{depthBuffer:true});
function change(a,b){
 let n=0;for(let i=3;i<a.length;i+=4)if((a[i]>127)!==(b[i]>127))n++;return n;
}
window.audit=async()=>{
 const a=await navigator.gpu.requestAdapter();
 const glbNear=await loadVoyageGLTF('/model.glb'),glbFar=await loadVoyageGLTF('/lod-2.glb');
 const near=makeKrakenDrift(glbNear),far=makeKrakenDrift(glbFar);
 let aa=[];
 for(const work of [near,far]){
  scene.add(work.root);r.setRenderTarget(rt);
  let p=[],tris,calls;
  for(const t of [0,2,4,6]){
   work.action.time=t;work.update(0);r.render(scene,cam);
   tris=r.info.render.triangles;calls=r.info.render.drawCalls;
   p.push(await r.readRenderTargetPixelsAsync(rt,0,0,w,h));
  }
  scene.remove(work.root);
  aa.push({triangles:tris,calls,changedPixels24:change(p[1],p[2]),changedPixels26:change(p[1],p[3]),changedPixels04:change(p[0],p[2]),nonTransparentPixels:Array.from(p[0]).filter((x,i)=>i%4===3&&x>127).length});
 }
 near.dispose();far.dispose();disposeVoyageObject(glbNear.scene);disposeVoyageObject(glbFar.scene);rt.dispose();
 const info={backend:r.backend.constructor.name,nativeWebGPU:r.backend.isWebGPUBackend===true,fallbackAdapter:a.info.isFallbackAdapter,vendor:a.info.vendor};
 r.dispose();
 return {info,assets:aa};
};
`;
const js=(await build({stdin:{contents:code,resolveDir:local},bundle:true,write:false,format:'esm',nodePaths:[deps]})).outputFiles[0].text;
let seenSlow=false,slowClosed=false;
const server=http.createServer((q,r)=>{
 if(q.url==='/'){r.setHeader('Content-Type','text/html; charset=utf-8');return r.end('<canvas></canvas><script>window.LoneSailCover={readAssetFile:()=>null};</script><script type="module" src="/qa.js"></script>');}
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
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-unsafe-webgpu']});
 const page=await browser.newPage({viewport:{width:768,height:768}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));await page.goto('http://127.0.0.1:'+server.address().port);
 await page.waitForFunction(()=>typeof window.audit==='function');
 const v=await page.evaluate(()=>window.audit());
 writeFileSync(resolve(out,'webgpu.json'),JSON.stringify({...v,errors,assetsHashes:exact},null,2)+'\n');console.log(JSON.stringify(v,null,2));
 assert.deepEqual(errors,[]);assert(v.info.nativeWebGPU);assert(v.info.fallbackAdapter);
 assert(v.assets.every(x=>x.changedPixels04>100&&x.changedPixels26>100&&x.nonTransparentPixels>6000));
 assert.deepEqual(v.assets.map(x=>x.triangles),[35988,10978]);
 assert(v.assets.every(x=>x.calls===1));
}finally{await browser?.close();await new Promise(r=>server.close(r));}
