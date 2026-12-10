'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const hash=require('node:crypto').createHash; const fingerprint=f=>hash('sha256').update(fs.readFileSync(f)).digest('hex');
const root=path.resolve(process.env.LS_RUNTIME_ROOT||'.'),req=createRequire(path.join(root,'package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const commit='b270e3a6c52b9add60f51040ef9847a43adde294';
const game=process.env.LS_PINNED_LOADER_DIR||'game',paths={};
for(const f of ['asset-gltf.js','gltf-resource.js','cover-state.js'])paths[f]=fs.readFileSync(path.join(game,f),'utf8');
const plugin={name:'pinned-loader',setup(b){b.onResolve({filter:/(game:asset-gltf\.js$|\/gltf-resource\.js$|\/cover-state\.js$)/},a=>({path:a.path.startsWith('game:')?a.path.slice(5):path.basename(a.path),namespace:'game'}));
b.onLoad({filter:/.*/,namespace:'game'},x=>({loader:'js',contents:paths[x.path],resolveDir:root}));}};
(async()=>{
 const code=(await es.build({stdin:{contents:`
 const cache=new Map();
 window.LoneSailCover={readAssetFile(url){return cache.get(url)??null;}};
 const {loadVoyageGLTF,loadVoyageSolid,prepareVoyageModels,disposeVoyageObject}=await import('game:asset-gltf.js');
 window.verify=async()=>{
  const resp=await fetch('/near.glb');if(!resp.ok)throw Error('asset bytes missing');
  cache.set('/cached.glb',Promise.resolve(await resp.blob()));
  await prepareVoyageModels(['/cached.glb']);
  const [a,b,c,d,e]=await Promise.all([loadVoyageGLTF('/cached.glb'),loadVoyageGLTF('/near.glb'),loadVoyageGLTF('/far.glb'),loadVoyageSolid('/cached.glb',()=>3),loadVoyageSolid('/far.glb',()=>3)]);
  const visual=o=>o.scene.getObjectByName('ShrineVisual');
  const seat=o=>o.scene.getObjectByName('ShrineSeat').position.toArray();
  const mats=[a,b,c].map(o=>visual(o).material);
  const nodes=[a,b,c].map(o=>visual(o));
  const tris=nodes.map(x=>x.geometry.index.count/3), maps=mats.map(m=>[m.map.image.width,m.normalMap?.image.width??0,m.roughnessMap?.image.width??0]);
  if(tris[0]!==tris[1]||tris[0]<50000||tris[0]>52100||tris[2]<9800||tris[2]>10100)throw Error('wrong triangle budget');
  if(JSON.stringify(maps)!=='[[1024,1024,512],[1024,1024,512],[512,0,0]]')throw Error('wrong maps');
  if(JSON.stringify(seat(a))!==JSON.stringify(seat(c)))throw Error('LOD seat drift');
  if(mats.some(m=>m.metalness!==0||m.roughness<.88||m.emissive.getHex()!=0))throw Error('unexpected luminous/metal stone');
  const packed=[d,e].map((o,i)=>{
   const count=o.indices.length/3;
   if(count!==tris[i===0?0:2])throw Error('packed count mismatch');
   let lo=1,hi=0;for(const v of o.colors){if(!Number.isFinite(v)||v<0||v>1)throw Error('fallback color bad');hi=Math.max(v,hi);lo=Math.min(v,lo);}
   if(hi-lo<.10)throw Error('packed diffuse flattened');
   return {count,color:[lo,hi]};
  });
  if(mats[0].map===mats[1].map||mats[0].map===mats[2].map)throw Error('unexpected shared map');
  const disposals=[0,0,0]; for(let i=0;i<3;i++)mats[i].map.addEventListener('dispose',()=>disposals[i]++);
  disposeVoyageObject(a.scene);
  if(JSON.stringify(disposals)!=='[1,0,0]'||mats[1].map.image.width!==1024||mats[2].map.image.width!==512)throw Error('independent disposal failed');
  disposeVoyageObject(b.scene);disposeVoyageObject(c.scene);
  if(JSON.stringify(disposals)!=='[1,1,1]')throw Error('map disposal missing');
  return {tris,maps,seat:seat(a),packed,disposals,decoderSupplied:false};
 };
 `,resolveDir:root,sourcefile:'pinned-game-loader-test.mjs',loader:'js'},format:'esm',bundle:true,plugins:[plugin],write:false})).outputFiles[0].text;
 const requests=[],server=http.createServer((q,r)=>{requests.push(q.url);
 if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<script type="module" src="/loader.js"></script>');}
 if(q.url==='/loader.js'){r.setHeader('Content-Type','text/javascript');return r.end(code);}
 const files={'/near.glb':'model.glb','/far.glb':'model-lod.glb'};
 if(!files[q.url]){r.writeHead(404);return r.end();}
 r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);});
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
 b=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await b.newPage(),errs=[];page.on('pageerror',e=>errs.push(e.message));
 await page.goto('http://127.0.0.1:'+server.address().port);await page.waitForFunction(()=>!!window.verify);
 const result=await page.evaluate(()=>window.verify());assert.deepEqual(errs,[]);assert(!requests.includes('/cached.glb'));
 fs.writeFileSync('game-loader-proof.json',JSON.stringify({commit,sha256:{detail:fingerprint('model.glb'),distance:fingerprint('model-lod.glb')},result,requests,errs},null,2)+'\n');console.log(result);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

