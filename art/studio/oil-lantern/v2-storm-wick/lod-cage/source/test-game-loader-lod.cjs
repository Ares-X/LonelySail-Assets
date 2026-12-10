'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module'),{execFileSync}=require('node:child_process');
const {locateRuntime,browserOptions}=require('./runtime-config.cjs');
const {root,require:req}=locateRuntime(__dirname), es=req('esbuild');
const {chromium}=req('playwright-core');
const commit='b270e3a6c52b9add60f51040ef9847a43adde294';
const exact={
 'asset-gltf.js':'55b0405ac894000d7d2028a34a343263dee15496',
 'gltf-resource.js':'13674d85070ce2608188063747acdd3cd4f36418',
 'cover-state.js':'c2a0b5b78bb675f6cb639e98bedab07a63b545e3'
};
const expectedLOD='fd913a12a09556724944a9243e271fda2e58ab40980e233dd4a08e69261e822e';
const hash=require('node:crypto').createHash;
const [lodGLB,outputDirectory]=process.argv.slice(2);
if (!lodGLB||!outputDirectory) throw Error('Usage: node test-game-loader-lod.cjs <lod.glb> <output-dir>');
const model=path.resolve(lodGLB),output=path.resolve(outputDirectory);
fs.mkdirSync(output,{recursive:true});
assert.equal(hash('sha256').update(fs.readFileSync(model)).digest('hex'),expectedLOD);
const sources={
 'asset-gltf.js':'src/render/scene/asset-gltf.js',
 'gltf-resource.js':'src/render/scene/gltf-resource.js',
 'cover-state.js':'src/startup/cover-state.js'
};
const source={};
for(const [f,repoPath] of Object.entries(sources)){
 // An archive checkout may supply the three exact, checksum-verified text blobs
 // instead of a Git history. Never choose source based on an unverified branch.
 const blobFolder=process.env.LS_ASSET_TEST_SOURCE_DIR;
 const b=blobFolder
   ? fs.readFileSync(path.join(path.resolve(blobFolder),f))
   : execFileSync('git',['-C',process.env.LS_ASSET_TEST_REPO??root,'show',commit+':'+repoPath]);

 assert.equal(hash('sha1').update('blob '+b.length+'\0').update(b).digest('hex'),exact[f]);
 source[f]=b.toString('utf8');
}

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
 const lodTris=root=>{let total=0;root.traverse(o=>{if(o.isMesh)total+=o.geometry.index.count/3;});return total;}; if(lodTris(x.scene)!==3712||lodTris(y.scene)!==3712)throw Error('wrong actual loader geometry');
 const mark=x.scene.getObjectByName('WickAnchor'), flame=x.scene.getObjectByName('LanternFlame'), glass=x.scene.getObjectByName('LanternGlass');
 const m0=x.scene.getObjectByName('LanternHousing'),m1=y.scene.getObjectByName('LanternHousing');
 const mapSizes=[m0.material.map.image.width,m0.material.roughnessMap.image.width,m0.material.normalMap.image.width];
 if(mapSizes.toString()!=='512,256,256')throw Error('wrong map sizes');
 if(m0.material.map===m1.material.map||!m0.material.map||!m1.material.map)throw Error('instances share disposal');
 if(flame.material.opacity!==0||flame.material.emissive.getHex()!==0||glass.material.emissive.getHex()!==0||mark.position.y!==-.092)
   throw Error('incorrect baked off defaults');
 let disposed=0;m0.material.map.addEventListener('dispose',()=>disposed++);
 disposeVoyageObject(x.scene);
 if(disposed!==1||m1.material.map.image.width!==512)throw Error('dispose touched surviving lantern');
 disposeVoyageObject(y.scene);
 const canceled=new AbortController();canceled.abort('fixture early abort');
 let backed=false;try{await loadVoyageGLTF('/never-fetch.glb',canceled.signal);}catch(e){backed=e==='fixture early abort';}
 if(!backed)throw Error('already-aborted read unexpectedly succeeded');
 return {decoderProvided:false,preparedAndHttpPath:true,namedWick:mark.name,mapSizes,realImportedOffDefaults:true,
   independentTextureDisposal:disposed===1,abortBeforeRequest:backed, trianglesPerAsset:lodTris(y.scene)};
};
`,get resolveDir(){return root},loader:'js',sourcefile:'asset-loader-integration.js'},bundle:true,write:false,format:'esm',plugins:[plugin]})).outputFiles[0].text;
 const requests=[];
 const server=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<script type="module" src="/loader.js"></script>');}
  if(q.url==='/loader.js'){r.setHeader('Content-Type','text/javascript');return r.end(compiled);}
  const files={'/lantern.glb':model};
  if(!files[q.url]){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);
 });
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
  b=await chromium.launch(browserOptions());
  const p=await b.newPage(),pageErrors=[];p.on('pageerror',e=>pageErrors.push(e.message));
  await p.goto('http://127.0.0.1:'+server.address().port+'/');
  await p.waitForFunction(()=>typeof window.checkLantern==='function');
  const stats=await p.evaluate(()=>window.checkLantern());
  assert.deepEqual(pageErrors,[]);
  assert.equal(requests.filter(x=>x==='/lantern.glb').length,2);
  assert(!requests.includes('/prepared-lantern.glb'));assert(!requests.includes('/never-fetch.glb'));
  fs.writeFileSync(path.join(output,'game-loader-proof.json'),JSON.stringify({commit,exactLoaderSourceBlobs:exact,shaLOD:expectedLOD,stats,requests,pageErrors},null,2)+'\n');
  console.log(stats);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
