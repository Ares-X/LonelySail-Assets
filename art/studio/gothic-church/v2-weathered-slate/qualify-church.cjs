'use strict';
const fs=require('fs'),http=require('http'),path=require('path'),{createRequire}=require('module'),crypto=require('crypto'),A=require('node:assert/strict');
const root=path.resolve(process.env.LS_RUNTIME_ROOT||'.'),req=createRequire(path.join(root,'package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const commit='b270e3a6c52b9add60f51040ef9847a43adde294',source={};
const pins={'asset-gltf.js':'b92c1b3c9de572bc00df1ade5ba26fc5af05cefa27b0a174ac439419b0bbe1f2','gltf-resource.js':'e9383a4b57e31410303c7a9d33725907482ace9c9050c5f0e903a4c5f1ace057','cover-state.js':'ce0d80bdc09f22ba1fc82b288968ecb6555e8edbc79f1ad542b9bc91ac483db8'};
const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
for(const [f,d]of Object.entries(pins)){A.equal(hash('game/'+f),d);source[f]=fs.readFileSync('game/'+f,'utf8')}
const plug={name:'pinned reader',setup(b){b.onResolve({filter:/(game:asset-gltf\.js$|\/gltf-resource\.js$|\/cover-state\.js$)/},a=>({path:a.path.startsWith('game:')?a.path.slice(5):path.basename(a.path),namespace:'pinned'}));
b.onLoad({filter:/.*/,namespace:'pinned'},a=>({loader:'js',contents:source[a.path],resolveDir:root}));}};
(async()=>{
 const js=(await es.build({stdin:{contents:fs.readFileSync('preview-church.mjs','utf8'),loader:'js',resolveDir:root,sourcefile:'gothic-church-preview.mjs'},bundle:true,format:'esm',plugins:[plug],write:false})).outputFiles[0].text;
 const requests=[],srv=http.createServer((q,r)=>{requests.push(q.url);
 if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<canvas></canvas><script type="module" src="/review.js"></script>');}
 if(q.url==='/review.js'){r.setHeader('Content-Type','text/javascript');return r.end(js);}
 const f={'/original.glb':'original.glb','/model.glb':'model.glb','/model-lod.glb':'model-lod.glb'};
 if(!f[q.url]){r.writeHead(404);return r.end();}
 r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(f[q.url]).pipe(r);});
 await new Promise(cb=>srv.listen(0,'127.0.0.1',cb));let b;
 try{
  b=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage({viewport:{width:920,height:780}}),errors=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
  await p.goto('http://127.0.0.1:'+srv.address().port);await p.waitForFunction(()=>!!window.boot);A(await p.evaluate(()=>window.isWebGL2));
  const R={commit,hash:{original:hash('original.glb'),detail:hash('model.glb'),distance:hash('model-lod.glb')},load:await p.evaluate(()=>window.boot()),scenes:{},errors,requests};
  for(const view of ['neutral','close','back','grain','fog','vista','gable','long','transition']){
   const D={draw:{}};
   for(const k of ['original','detail','distance']){
    const {png,...results}=await p.evaluate(([k,v])=>window.frame(k,v),[k,view]);A.equal(results.gl,0);
    if(view!=='fog'&&view!=='vista')A.equal(results.calls,1);
    D.draw[k]=results;fs.writeFileSync(k+'-'+view+'.png',Buffer.from(png,'base64'));
   }
   D.sourceVsDetail=await p.evaluate(v=>window.silhouette('original','detail',v),view);
   D.detailVsDistance=await p.evaluate(v=>window.silhouette('detail','distance',v),view);
   R.scenes[view]=D;
  }
  R.seating=await p.evaluate(()=>window.seating());
  const r=R.scenes.transition;R.protectedDistanceCase={fixedView:'transition',displayViewport:[920,780],meshScreenspaceOverlap:r.detailVsDistance.iou,notes:'Asset-only render, no device performance claim. Reject calls close enough to read stone joint detail.'};
  fs.writeFileSync('runtime-proof.json',JSON.stringify(R,null,2)+'\n');A.deepEqual(errors,[]);A(!requests.includes('/prepared.glb'));
  A(R.load.model.original.tris===9887);
  for(const v of Object.values(R.scenes)){A(v.sourceVsDetail.iou>.975);A(v.detailVsDistance.iou>.980);}
  A(Object.values(R.seating).every(a=>a.every(v=>v.embedding>.003&&v.embedding<.064)));
  console.log(Object.fromEntries(Object.entries(R.scenes).map(([k,v])=>[k,[v.sourceVsDetail.iou,v.detailVsDistance.iou]])),R.load,R.seating);
 }finally{await b?.close();srv.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
