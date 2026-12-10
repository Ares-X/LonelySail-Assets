'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module'),{execFileSync}=require('node:child_process');
const root=path.resolve(process.env.LS_RUNTIME_ROOT || '.');
const req=createRequire(path.join(root,'package.json')), es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const commit=process.env.LS_ASSET_TEST_COMMIT || 'b270e3a6c52b9add60f51040ef9847a43adde294';
const repo=process.env.LS_ASSET_TEST_REPO || root;
const sources={
 'asset-gltf.js':'src/render/scene/asset-gltf.js',
 'gltf-resource.js':'src/render/scene/gltf-resource.js',
 'cover-state.js':'src/startup/cover-state.js'
};
const source={};
for(const [f,loc] of Object.entries(sources)) source[f]=execFileSync('git',['-C',repo,'show',commit+':'+loc],{encoding:'utf8'});

const plugin={name:'exact-game-source',setup(build){
 build.onResolve({filter:/(^game:asset-gltf\.js$|\/gltf-resource\.js$|\/cover-state\.js$)/},arg=>{
  const base=arg.path.startsWith('game:')?arg.path.slice(5):path.basename(arg.path);
  return {path:base,namespace:'exact-game'};
 });
 build.onLoad({filter:/.*/,namespace:'exact-game'},arg=>({loader:'js',contents:source[arg.path],resolveDir:root}));
}};

(async()=>{
 const compiled=(await es.build({stdin:{contents:`
import {Box3, Raycaster, Vector3} from 'three';
const cached=new Map();
window.LoneSailCover={readAssetFile(url){return cached.get(url)??null;}};
const {loadVoyageSolid,loadVoyageGLTF,prepareVoyageModels,disposeVoyageObject}=await import('game:asset-gltf.js');
window.checkCastle=async()=>{
 const [a,response]=await Promise.all([loadVoyageSolid('/model-v1.glb',()=>7),fetch('/model-v2.glb')]);
 if(!response.ok)throw Error('candidate response '+response.status);
 cached.set('/cached-castle.glb',Promise.resolve(await response.blob()));
 await prepareVoyageModels(['/cached-castle.glb']);
 const b=await loadVoyageSolid('/cached-castle.glb',()=>7);
 if(a.indices.length!==44140*3||b.indices.length!==43582*3)throw Error('wrong source or candidate');
 if(!b.positions.every(Number.isFinite)||!b.normals.every(Number.isFinite))throw Error('geometry not finite');
 if(b.indices.some(i=>i>=b.positions.length/3))throw Error('index outside geometry');
 const va=b.colors.filter(Number.isFinite);
 let min=1,max=0;
 for(const v of va){min=Math.min(min,v);max=Math.max(max,v);}
 if(va.length!==b.colors.length||min<0||max>1||max-min<.10)throw Error('packed normalized tint missing or invalid');
 const [x,y]=await Promise.all([loadVoyageGLTF('/cached-castle.glb'),loadVoyageGLTF('/cached-castle.glb')]);
 let m0,m1;
 x.scene.traverse(o=>{if(o.isMesh)m0=o;});y.scene.traverse(o=>{if(o.isMesh)m1=o;});
 if(m0.material.map===m1.material.map||!m0.material.map||!m1.material.map)throw Error('instances share texture disposal or miss texture');
 const bounds=new Box3().setFromObject(x.scene);
 if(bounds.min.y!==-.496826171875 || bounds.max.y>.31)throw Error('mis-grounded origin or original crown');
 const gateAngle=-.14, cc=Math.cos(gateAngle), ss=Math.sin(gateAngle);
 const dir=new Vector3(ss,0,-cc),ray=new Raycaster();
 ray.near=.0;ray.far=.100;
 const shot=(x0,y0)=>{
  ray.set(new Vector3(.319+cc*x0-ss*.059,y0,.181+ss*x0+cc*.059),dir);
  return ray.intersectObject(y.scene,true).map(h=>Number(h.distance.toFixed(5)));
 };
 const pass=shot(0,-.331), postL=shot(-.044,-.331), postR=shot(.048,-.331), lintel=shot(0,-.273);
 if(pass.some(d=>d<.084) || !postL.length || !postR.length || !lintel.length)
  throw Error(JSON.stringify({pass,postL,postR,lintel}));
 let removed=0;
 m0.material.map.addEventListener('dispose',()=>removed++);
 disposeVoyageObject(x.scene);
 if(removed!==1||m1.material.map.image.width!==512)throw Error('dispose touched the remaining instance');
 disposeVoyageObject(y.scene);
 const canceled=new AbortController();canceled.abort('manual abort check');
 let backed=false;try{await loadVoyageGLTF('/never-fetch-castle.glb',canceled.signal);}catch(e){backed=e==='manual abort check';}
 if(!backed)throw Error('already-aborted load unexpectedly succeeded');
 return {triangles:b.indices.length/3,runtimeVertices:b.materials.length,gateRayMeters:{pass,postL,postR,lintel},
  normalizedPackedColors:va.length,colorMin:min,colorMax:max,finishKind:b.materials[0],
  preparedThenConsumed:true,independentReloadAndTextureDisposal:true,abortBeforeRequest:true};
};
`,get resolveDir(){return root},loader:'js',sourcefile:'asset-loader-integration.js'},bundle:true,write:false,format:'esm',plugins:[plugin]})).outputFiles[0].text;
 const requests=[];
 const server=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<script type="module" src="/loader.js"></script>');}
  if(q.url==='/loader.js'){r.setHeader('Content-Type','text/javascript');return r.end(compiled);}
  const files={'/model-v1.glb':process.env.LS_CASTLE_V1||'../sea-castle-v1.glb','/model-v2.glb':'model.glb'};
  if(!files[q.url]){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);
 });
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage(),pageErrors=[];p.on('pageerror',e=>pageErrors.push(e.message));
  await p.goto('http://127.0.0.1:'+server.address().port+'/');
  await p.waitForFunction(()=>typeof window.checkCastle==='function');
  const stats=await p.evaluate(()=>window.checkCastle());
  assert.deepEqual(pageErrors,[]);
  assert(requests.includes('/model-v1.glb'));assert(requests.includes('/model-v2.glb'));
  assert(!requests.includes('/cached-castle.glb'));assert(!requests.includes('/never-fetch-castle.glb'));
  fs.writeFileSync('game-loader-proof.json',JSON.stringify({commit,stats,requests,pageErrors},null,2)+'\n');
  console.log(stats);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
