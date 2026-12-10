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
 const js=(await es.build({entryPoints:[path.resolve('preview-ship.mjs')],nodePaths:[path.join(root,'node_modules')],bundle:true,format:'esm',plugins:[plug],write:false})).outputFiles[0].text;
 const requests=[],srv=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<canvas></canvas><script type="module" src="/review.js"></script>');}
  if(q.url==='/review.js'){r.setHeader('Content-Type','text/javascript');return r.end(js);}
  const f={'/original.glb':'original.glb','/model.glb':'model.glb'};
  if(!f[q.url]){r.writeHead(404);return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(f[q.url]).pipe(r);
 });
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));let browser;
 try{
  browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await browser.newPage({viewport:{width:1000,height:760}}),errors=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
  await p.goto('http://127.0.0.1:'+srv.address().port);await p.waitForFunction(()=>!!window.boot);A(await p.evaluate(()=>window.isWebGL2));
  const R={commit,hash:{original:hash('original.glb'),detail:hash('model.glb')},load:await p.evaluate(()=>window.boot()),motion:await p.evaluate(()=>window.motion()),scenes:{},requests,errors};
  fs.writeFileSync('motion-positions.bin',Buffer.from(await p.evaluate(()=>window.motionArchive()),'base64'));
  async function snap(k,view,state,label){
   const {png,...r}=await p.evaluate(([k,v,w])=>window.frame(k,v,w),[k,view,state]);
   A.equal(r.gl,0);fs.writeFileSync(label+'.png',Buffer.from(png,'base64'));return r;
  }
  for(const view of ['broad','reverse','quarter','dusk','hoist','hoistBack']){
   const O=await snap('original',view,null,'original-'+view),D=await snap('detail',view,null,'detail-'+view);
   const masks=await p.evaluate(v=>window.silhouette(v),view);R.scenes[view]={original:O,detail:D,masks};
  }
  for(const [k,x,z,t]of [['port',7,-19,.49],['starboard',7,19,.49],['gust',12,20,1.48],['drawn',15,-14,2.11]])
   await snap('detail','hoist',{x,z,t},'motion-'+k);
  fs.writeFileSync('runtime-proof.json',JSON.stringify(R,null,2)+'\n');
  A(!requests.includes('/prepared.glb'));A.deepEqual(errors,[]);
  A(R.motion.maxDisplacement>.009&&R.motion.maxDisplacement<.028);
  A(R.load.original.triangles===1000312 && R.load.detail.meshes===3);
  A(Object.values(R.scenes).every(v=>v.detail.calls===(v.original.calls+2)));
  for(const v of ['broad','reverse','quarter','dusk'])A(R.scenes[v].masks.iou>.970);
  console.log(JSON.stringify(R,null,2));
 }finally{await browser?.close();srv.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
