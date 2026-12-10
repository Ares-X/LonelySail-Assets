'use strict';
const fs=require('fs'),http=require('http'),path=require('path'),crypto=require('crypto'),A=require('node:assert/strict'),{createRequire}=require('module');
const root=path.resolve(process.env.LS_RUNTIME_ROOT||'.'),req=createRequire(path.join(root,'package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const PIN='b270e3a6c52b9add60f51040ef9847a43adde294';
const pins={'asset-gltf.js':'b92c1b3c9de572bc00df1ade5ba26fc5af05cefa27b0a174ac439419b0bbe1f2','gltf-resource.js':'e9383a4b57e31410303c7a9d33725907482ace9c9050c5f0e903a4c5f1ace057','cover-state.js':'ce0d80bdc09f22ba1fc82b288968ecb6555e8edbc79f1ad542b9bc91ac483db8'};
const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const src={};for(const [f,h]of Object.entries(pins)){A.equal(hash('game/'+f),h);src[f]=fs.readFileSync('game/'+f,'utf8');}
const routes={name:'exact pinned game',setup(b){
 b.onResolve({filter:/(game:asset-gltf\.js$|\/gltf-resource\.js$|\/cover-state\.js$)/},a=>({path:a.path.startsWith('game:')?a.path.slice(5):path.basename(a.path),namespace:'pinned'}));
 b.onLoad({filter:/.*/,namespace:'pinned'},a=>({loader:'js',contents:src[a.path],resolveDir:root}));
}};
(async()=>{
 const js=(await es.build({stdin:{contents:fs.readFileSync('preview-static.mjs','utf8'),resolveDir:root,loader:'js',sourcefile:'sextant-static.mjs'},bundle:true,format:'esm',plugins:[routes],write:false})).outputFiles[0].text;
 const requests=[],s=http.createServer((q,r)=>{
  requests.push(q.url);
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<canvas></canvas><script type="module" src="/review.js"></script>');}
  if(q.url==='/review.js'){r.setHeader('Content-Type','text/javascript');return r.end(js);}
  const valid=['/original.glb','/model.glb','/small.glb'];if(!valid.includes(q.url)){r.writeHead(404);return r.end();}r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(q.url.slice(1)).pipe(r);
 });
 await new Promise(x=>s.listen(0,'127.0.0.1',x));let b;
 try{
  b=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const page=await b.newPage({viewport:{width:960,height:740}}),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
  await page.goto('http://127.0.0.1:'+s.address().port);await page.waitForFunction(()=>typeof window.openAll==='function',{},{timeout:90000});A(await page.evaluate(()=>window.gl2));
  const result={commit:PIN,sha:Object.fromEntries(['original','model','small'].map(k=>[k,hash(k+'.glb')])),models:await page.evaluate(()=>window.openAll()),modes:{},requests,errors};
  A.equal(result.sha.original,'d884664fca06516c16621aa20d56f9c80a059aa66e892ffee65c8e00035b72a0');
  for(const look of ['hero','face','engraving','back','dusk']){
   const q={render:{}};
   for(const stem of ['original','opt','lite']){
    const {png,...stats}=await page.evaluate(([stem,look])=>window.frame(stem,look),[stem,look]);A.equal(stats.gl,0);A.equal(stats.calls,1);A.equal(stats.tris,23156);
    fs.writeFileSync(stem+'-'+look+'.png',Buffer.from(png,'base64'));q.render[stem]=stats;
   }
   for(const stem of ['opt','lite'])q[stem]=await page.evaluate(([stem,look])=>window.diff(stem,look),[stem,look]);
   console.log(look,q.opt,q.lite);result.modes[look]=q;
  }
  A.deepEqual(errors,[]);A(!requests.includes('/prepared.glb'));fs.writeFileSync('runtime-proof.json',JSON.stringify(result,null,2)+'\n');
 }finally{await b?.close();s.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
