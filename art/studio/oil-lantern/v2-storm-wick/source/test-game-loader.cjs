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
window.checkLantern=async()=>{
 const response=await fetch('/lantern.glb');if(!response.ok)throw Error('candidate response '+response.status);
 cached.set('/prepared-lantern.glb',Promise.resolve(await response.blob()));
 await prepareVoyageModels(['/prepared-lantern.glb']);
 const x=await loadVoyageGLTF('/prepared-lantern.glb'), y=await loadVoyageGLTF('/lantern.glb');
 const mark=x.scene.getObjectByName('WickAnchor'), flame=x.scene.getObjectByName('LanternFlame'), glass=x.scene.getObjectByName('LanternGlass');
 const m0=x.scene.getObjectByName('LanternHousing'),m1=y.scene.getObjectByName('LanternHousing');
 const mapSizes=[m0.material.map.image.width,m0.material.roughnessMap.image.width,m0.material.normalMap.image.width];
 if(mapSizes.toString()!=='1024,512,512')throw Error('wrong map sizes');
 if(m0.material.map===m1.material.map||!m0.material.map||!m1.material.map)throw Error('instances share disposal');
 if(flame.material.opacity!==0||flame.material.emissive.getHex()!==0||glass.material.emissive.getHex()!==0||mark.position.y!==-.092)
   throw Error('incorrect baked off defaults');
 let disposed=0;m0.material.map.addEventListener('dispose',()=>disposed++);
 disposeVoyageObject(x.scene);
 if(disposed!==1||m1.material.map.image.width!==1024)throw Error('dispose touched surviving lantern');
 disposeVoyageObject(y.scene);
 const canceled=new AbortController();canceled.abort('fixture early abort');
 let backed=false;try{await loadVoyageGLTF('/never-fetch.glb',canceled.signal);}catch(e){backed=e==='fixture early abort';}
 if(!backed)throw Error('already-aborted read unexpectedly succeeded');
 return {decoderProvided:false,preparedAndHttpPath:true,namedWick:mark.name,mapSizes,realImportedOffDefaults:true,
   independentTextureDisposal:disposed===1,abortBeforeRequest:backed};
};
`,get resolveDir(){return root},loader:'js',sourcefile:'asset-loader-integration.js'},bundle:true,write:false,format:'esm',plugins:[plugin]})).outputFiles[0].text;
 const requests=[];
 const server=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<script type="module" src="/loader.js"></script>');}
  if(q.url==='/loader.js'){r.setHeader('Content-Type','text/javascript');return r.end(compiled);}
  const files={'/lantern.glb':'model.glb'};
  if(!files[q.url]){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);
 });
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage(),pageErrors=[];p.on('pageerror',e=>pageErrors.push(e.message));
  await p.goto('http://127.0.0.1:'+server.address().port+'/');
  await p.waitForFunction(()=>typeof window.checkLantern==='function');
  const stats=await p.evaluate(()=>window.checkLantern());
  assert.deepEqual(pageErrors,[]);
  assert.equal(requests.filter(x=>x==='/lantern.glb').length,2);
  assert(!requests.includes('/prepared-lantern.glb'));assert(!requests.includes('/never-fetch.glb'));
  fs.writeFileSync('game-loader-proof.json',JSON.stringify({commit,stats,requests,pageErrors},null,2)+'\n');
  console.log(stats);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
