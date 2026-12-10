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
window.checkPier=async()=>{
 const response=await fetch('/new-pier.glb');if(!response.ok)throw Error('candidate bytes unavailable');
 cached.set('/prepared-pier.glb',Promise.resolve(await response.blob()));
 await prepareVoyageModels(['/prepared-pier.glb']);
 const [x,y,z]=await Promise.all([loadVoyageGLTF('/prepared-pier.glb'),loadVoyageGLTF('/new-pier.glb'),loadVoyageSolid('/prepared-pier.glb',()=>5)]);
 const visual=o=>o.scene.getObjectByName('PierVisual');
 const walk=x.scene.getObjectByName('PierWalkDatum');
 const m=visual(x),m1=visual(y);
 const tris=m.geometry.index.count/3;
 if(tris<7000||tris>=8400||z.indices.length!==tris*3)throw Error('triangle counts wrong');
 if(!walk||walk.userData.halfWidth!==.086||walk.userData.maxPlankGap>=.006)throw Error('walk data missing');
 if(!x.scene.getObjectByName('PierSocket_Start')||!x.scene.getObjectByName('PierSocket_End')
    ||!x.scene.getObjectByName('PierLanternAnchor_End'))throw Error('module anchors missing');
 const maps=[m.material.map.image.width,m.material.normalMap.image.width,m.material.roughnessMap.image.width];
 if(maps.some(n=>n!==1024))throw Error('timber map dimensions changed');
 let colors=[1,0];for(const v of z.colors){if(!Number.isFinite(v)||v<0||v>1)throw Error('color fallback invalid');colors[0]=Math.min(colors[0],v);colors[1]=Math.max(colors[1],v);}
 if(colors[1]-colors[0]<.2)throw Error('packed-color fallback missing');
 let d=0;m.material.normalMap.addEventListener('dispose',()=>d++);
 if(m.material.normalMap===m1.material.normalMap)throw Error('map unexpectedly shared');
 disposeVoyageObject(x.scene);if(d!==1||m1.material.normalMap.image.width!==1024)throw Error('independent texture scope broken');
 disposeVoyageObject(y.scene);
 return {tris,decoderProvided:false,preparedAndHttpPath:true,maps,walkDatumAndSockets:true,packedColorRange:colors,textureDisposals:d};
};
`,get resolveDir(){return root},loader:'js',sourcefile:'asset-loader-integration.js'},bundle:true,write:false,format:'esm',plugins:[plugin]})).outputFiles[0].text;
 const requests=[];
 const server=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<script type="module" src="/loader.js"></script>');}
  if(q.url==='/loader.js'){r.setHeader('Content-Type','text/javascript');return r.end(compiled);}
  const files={'/new-pier.glb':'model.glb'};
  if(!files[q.url]){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);
 });
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage(),pageErrors=[];p.on('pageerror',e=>pageErrors.push(e.message));
  await p.goto('http://127.0.0.1:'+server.address().port+'/');
  await p.waitForFunction(()=>typeof window.checkPier==='function');
  const stats=await p.evaluate(()=>window.checkPier());
  assert.deepEqual(pageErrors,[]);
  assert.equal(requests.filter(x=>x==='/new-pier.glb').length,2);
  assert(!requests.includes('/prepared-pier.glb'));
  fs.writeFileSync('game-loader-proof.json',JSON.stringify({commit,stats,requests,pageErrors},null,2)+'\n');
  console.log(stats);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
