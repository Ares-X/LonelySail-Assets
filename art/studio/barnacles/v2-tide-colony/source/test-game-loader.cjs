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
const cached=new Map();
window.LoneSailCover={readAssetFile(url){return cached.get(url)??null;}};
const {loadVoyageSolid,loadVoyageGLTF,prepareVoyageModels,disposeVoyageObject}=await import('game:asset-gltf.js');
window.checkBarnacles=async()=>{
 const response=await fetch('/model.glb');
 cached.set('/prepared-colony.glb',Promise.resolve(await response.blob()));
 await prepareVoyageModels(['/prepared-colony.glb']);
 const [x,y,z,solid]=await Promise.all([
  loadVoyageGLTF('/prepared-colony.glb'),loadVoyageGLTF('/model.glb'),loadVoyageGLTF('/lod-1.glb'),loadVoyageSolid('/prepared-colony.glb',()=>7)
 ]);
 const get=o=>o.scene.getObjectByName('BarnacleCluster_PositiveX');
 const close=get(x),other=get(y),low=get(z);
 const closeTriangles=close.geometry.index.count/3,lowTriangles=low.geometry.index.count/3;
 if(closeTriangles!==4962||lowTriangles>=2480||lowTriangles>=closeTriangles*.50)throw Error('LOD separation invalid');
 if(close.userData.mountPlaneX!==low.userData.mountPlaneX||close.userData.mountAxis!=='+X')throw Error('mount changed across tiers');
 if(!close.material.normalMap||low.material.normalMap||low.material.map.image.width!==256)throw Error('LOD map difference invalid');
 let colorSpread=[1,0];
 for(const q of solid.colors){if(!Number.isFinite(q)||q<0||q>1)throw Error('packed color range');
   colorSpread[0]=Math.min(colorSpread[0],q);colorSpread[1]=Math.max(colorSpread[1],q);}
 if(colorSpread[1]-colorSpread[0]<.1||solid.indices.length!==closeTriangles*3)throw Error('missing tinted fallback');
 if(close.material.map===other.material.map)throw Error('Shared texture lifetime');
 let disposal=0;
 close.material.map.addEventListener('dispose',()=>disposal++);
 disposeVoyageObject(x.scene);
 if(disposal!==1||other.material.map.image.width!==512)throw Error('Independent disposal broken');
 disposeVoyageObject(y.scene);disposeVoyageObject(z.scene);
 return {closeTriangles,lowTriangles,materialsHaveMaps:true,decoderProvided:false,colorSpread,disposeCount:disposal};
};
`,get resolveDir(){return root},loader:'js',sourcefile:'asset-loader-integration.js'},bundle:true,write:false,format:'esm',plugins:[plugin]})).outputFiles[0].text;
 const requests=[];
 const server=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<script type="module" src="/loader.js"></script>');}
  if(q.url==='/loader.js'){r.setHeader('Content-Type','text/javascript');return r.end(compiled);}
  const files={'/model.glb':'model.glb','/lod-1.glb':'lod-1.glb'};
  if(!files[q.url]){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);
 });
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage(),pageErrors=[];p.on('pageerror',e=>pageErrors.push(e.message));
  await p.goto('http://127.0.0.1:'+server.address().port+'/');
  await p.waitForFunction(()=>typeof window.checkBarnacles==='function');
  const stats=await p.evaluate(()=>window.checkBarnacles());
  assert.deepEqual(pageErrors,[]);
  assert(requests.includes('/model.glb'));assert(requests.includes('/lod-1.glb'));
  assert(!requests.includes('/prepared-colony.glb'));
  fs.writeFileSync('game-loader-proof.json',JSON.stringify({commit,stats,requests,pageErrors},null,2)+'\n');
  console.log(stats);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
