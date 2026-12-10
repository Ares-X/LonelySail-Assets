'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const repo=path.resolve(process.env.LS_RUNTIME_ROOT||'.');
const req=createRequire(path.join(repo,'package.json'));const {build}=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const A=path.join(repo,'src/render/scene/asset-gltf.js'), B=path.resolve(__dirname,'animate.mjs');
(async()=>{
 const compiled=(await build({stdin:{contents:`
 import {createDeepSeaFish} from ${JSON.stringify(B)};
 const cached=new Map();window.LoneSailCover={readAssetFile(url){return cached.get(url)??null}};
 const {loadVoyageGLTF,prepareVoyageModels,disposeVoyageObject}=await import(${JSON.stringify(A)});
 const meshes=(g)=>{let hit;g.scene.traverse(o=>{if(o.isSkinnedMesh)hit=o});if(!hit)throw Error('Missing actual skinned mesh');return hit};
 window.probe=async()=>{
  const v=await fetch('/near.glb');cached.set('/blob-near.glb',Promise.resolve(await v.blob()));
  await prepareVoyageModels(['/blob-near.glb']);
  const near=await loadVoyageGLTF('/blob-near.glb'),far=await loadVoyageGLTF('/far.glb');
  const inputs=[near,far], r=[];
  for(const g of inputs){
   const sk=meshes(g);if(!sk.geometry.attributes.skinWeight||!sk.material.map)throw Error('Animation textures or weights missing');
   const a=createDeepSeaFish(g,{phaseSeconds:.11}),b=createDeepSeaFish(g,{phaseSeconds:.65});
   if(a.skin.skeleton===b.skin.skeleton||a.skin.skeleton.bones[4]===b.skin.skeleton.bones[4])throw Error('Shared bones');
   const b0=b.action.time;a.update(.23);if(b.action.time!==b0||Math.abs(a.action.time-.34)>1e-7)throw Error('Inexact clip advance');
   let release=0;sk.material.map.addEventListener('dispose',()=>release++);
   a.dispose();b.update(.4);
   if(release!==0||Math.abs(b.action.time-1.05)>1e-7)throw Error('One instance disrupted another');
   b.dispose();disposeVoyageObject(g.scene);
   if(release!==1)throw Error('Sharing template lifetime leaked or freed twice');
   r.push({triangles:sk.geometry.index.count/3,joints:sk.skeleton.bones.length,loopSeconds:g.animations[0].duration,templateTextureReleased:release});
  }
  const c=new AbortController();c.abort('pre-abort');
  try{await loadVoyageGLTF('/never.glb',c.signal);}catch(e){if(e==='pre-abort')return {models:r,abortBeforeRequest:true};throw e;}
  throw Error('Pre-abort unexpectedly resolved');
 };
 `,resolveDir:repo,loader:'js',sourcefile:'fish-loader-proof.js'},nodePaths:[path.join(repo,'node_modules')],bundle:true,write:false,format:'esm'})).outputFiles[0].text;
 const file={'/near.glb':'model.glb','/far.glb':'lod-2.glb'},requests=[];
 const srv=http.createServer((q,r)=>{requests.push(q.url);if(q.url==='/'){r.setHeader('Content-Type','text/html; charset=utf-8');return r.end('<script type="module" src="/app.js"></script>');}if(q.url==='/app.js'){r.setHeader('content-type','text/javascript');return r.end(compiled);}
 if(file[q.url]){r.setHeader('content-type','model/gltf-binary');return fs.createReadStream(path.join(__dirname,'..',file[q.url])).pipe(r);}r.statusCode=404;r.end();});
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));let b;
 try{
  b=await chromium.launch({headless:true,...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),args:['--no-sandbox']});
  const p=await b.newPage(),errors=[];p.on('pageerror',e=>{errors.push(e.message);console.error(e.message);});
  await p.goto('http://127.0.0.1:'+srv.address().port);
  await p.waitForFunction(()=>typeof window.probe==='function',null,{timeout:9000});
  const x=await p.evaluate(()=>window.probe());assert.deepEqual(errors,[]);
  assert.deepEqual(x.models.map(m=>m.triangles),[24000,7000]);
  assert(requests.includes('/near.glb')&&requests.includes('/far.glb')&&!requests.includes('/blob-near.glb')&&!requests.includes('/never.glb'));
  const out={baseCommit:require('node:child_process').execFileSync('git',['-C',repo,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),requests,errors,...x};
  fs.writeFileSync(path.join(__dirname,'game-loader-proof.json'),JSON.stringify(out,null,2)+'\n');console.log(out);
 }finally{await b?.close();srv.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
