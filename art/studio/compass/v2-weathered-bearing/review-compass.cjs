'use strict';
const fs=require('fs'),http=require('http'),path=require('path'),crypto=require('crypto'),A=require('node:assert/strict'),{createRequire}=require('module');
const root=path.resolve(process.env.LS_RUNTIME_ROOT||'.'),req=createRequire(path.join(root,'package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const PIN='b270e3a6c52b9add60f51040ef9847a43adde294',raw=fs.readFileSync('preview-compass.mjs','utf8');
function hash(f){return crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');}
const pins={'asset-gltf.js':'b92c1b3c9de572bc00df1ade5ba26fc5af05cefa27b0a174ac439419b0bbe1f2','gltf-resource.js':'e9383a4b57e31410303c7a9d33725907482ace9c9050c5f0e903a4c5f1ace057','cover-state.js':'ce0d80bdc09f22ba1fc82b288968ecb6555e8edbc79f1ad542b9bc91ac483db8'};
const source={};for(const [f,digest]of Object.entries(pins)){A.equal(hash('game/'+f),digest);source[f]=fs.readFileSync('game/'+f,'utf8');}
const plugin={name:'pinned-game',setup(b){
 b.onResolve({filter:/(game:asset-gltf\.js$|\/gltf-resource\.js$|\/cover-state\.js$)/},a=>({path:a.path.startsWith('game:')?a.path.slice(5):path.basename(a.path),namespace:'pinned'}));
 b.onLoad({filter:/.*/,namespace:'pinned'},a=>({loader:'js',contents:source[a.path],resolveDir:root}));
 b.onResolve({filter:/^local:motion$/},()=>({path:path.resolve('compass-motion.mjs')}));
}};
(async()=>{
 const js=(await es.build({stdin:{contents:raw,resolveDir:root,sourcefile:'proof.mjs',loader:'js'},bundle:true,format:'esm',plugins:[plugin],write:false})).outputFiles[0].text;
 const requests=[],server=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<canvas></canvas><script type="module" src="/preview.js"></script>');}
  if(q.url==='/preview.js'){r.setHeader('Content-Type','text/javascript');return r.end(js);}
  const files={'/original.glb':'original.glb','/model.glb':'model.glb'};if(!files[q.url]){r.writeHead(404);return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);
 });
 await new Promise(cb=>server.listen(0,'127.0.0.1',cb));let b;
 try{
  b=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const pg=await b.newPage({viewport:{width:920,height:740}}),errors=[];
  pg.on('pageerror',e=>errors.push(e.message));pg.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
  await pg.goto('http://127.0.0.1:'+server.address().port);await pg.waitForFunction(()=>!!window.boot);
  A(await pg.evaluate(()=>window.webgl));
  const st={pin:PIN,sha:{source:hash('original.glb'),candidate:hash('model.glb')},load:await pg.evaluate(()=>window.boot()),frames:{},errors,requests};
  A.equal(st.sha.source,'0c698bada552a02286339072c56b4f6d2ac398d5e1d5882ee2591db4f3c0471f');
  A.equal(st.load.detail.meshes,5);A(st.load.lensBlend);
  let cases=[];
  for(const o of ['old','new'])for(const look of ['hero','top','rear','cabin'])cases.push([o,look,0]);
  for(const a of [90,180,270])cases.push(['new','top',a]);
  for(const row of cases){
   const {png,...v}=await pg.evaluate(([o,l,a])=>window.frame(o,l,a),row);
   fs.writeFileSync(row.join('-')+'.png',Buffer.from(png,'base64'));A.equal(v.gl,0);st.frames[row.join('-')]=v;
  }
  fs.writeFileSync('frames-before-sweep.json',JSON.stringify(st,null,2)+'\n');
  st.mechanics=await pg.evaluate(()=>window.mechanics());
  const m=st.mechanics;console.log(st.load,m);
  fs.writeFileSync('runtime-proof.json',JSON.stringify(st,null,2)+'\n');
  for(const [k,f]of Object.entries(st.frames)){
   if(f.readback){console.log(k,f.readback);A(f.readback.samples>300&&f.readback.cosine>.965);}
  }
  A(m.maxTipError<2e-7&&m.mountedLocalError<1e-9&&m.staticDrift===0&&m.radialClearance>.040&&m.glassClearance>.0025&&m.dialClearance>.010);
  A(m.wrap[0]>359&&m.wrap[1]<1);A.deepEqual(errors,[]);A(!requests.includes('/ready.glb'));
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

