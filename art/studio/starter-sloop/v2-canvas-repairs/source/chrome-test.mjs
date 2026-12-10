import {build} from 'esbuild';
import {chromium} from 'playwright-core';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import http from 'node:http';
import {once} from 'node:events';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const base=readFileSync('inputs/model.glb'),candidate=readFileSync(process.argv[2]??'work/model.glb');
const h=b=>createHash('sha256').update(b).digest('hex');
assert.equal(h(base),'41034c6c1c1a4d38b0ea2ceb030ad41717e442c4682e6397b9268c86228e0b2f');
const gamePins={'src/render/scene/asset-gltf.js':'55b0405ac894000d7d2028a34a343263dee15496','src/render/scene/gltf-resource.js':'13674d85070ce2608188063747acdd3cd4f36418','src/startup/cover-state.js':'c2a0b5b78bb675f6cb639e98bedab07a63b545e3'};
for(const [p,sha]of Object.entries(gamePins)){
 const b=readFileSync('game/'+p);assert.equal(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex'),sha,p);
}
const od=process.argv[3]??'results';
const b=(await build({entryPoints:['browser.mjs'],bundle:true,write:false,format:'esm'})).outputFiles[0].contents;
const s=http.createServer((q,r)=>{r.setHeader('Content-Type',q.url.includes('.js')?'text/javascript':q.url.includes('.glb')?'model/gltf-binary':'text/html');
 r.end(q.url==='/baseline.glb'?base:q.url==='/version.glb'?candidate:q.url==='/app.js'?b:'<body><canvas></canvas><script>window.LoneSailCover={readAssetFile:function(){}}</script><script type="module" src="/app.js"></script>')});s.listen(0,'127.0.0.1');await once(s,'listening');
const rb=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox']});
try{
 const t=await rb.newPage({viewport:{width:900,height:660}});const errs=[];t.on('pageerror',e=>{errs.push(String(e));console.error(e)});
 await t.goto('http://127.0.0.1:'+s.address().port);await t.waitForFunction(()=>window.vTest?.completed,null,{timeout:24000});
 const data=await t.evaluate(()=>window.vTest); assert.deepEqual(errs,[]);mkdirSync(od,{recursive:true});
 for(const [k,f]of Object.entries(data.images)){writeFileSync(od+'/'+k+'.png',Buffer.from(f.url.split(',')[1],'base64'));delete f.url;}
 writeFileSync(od+'/browser.json',JSON.stringify({from:h(base),input:h(candidate),browser:rb.version(),...data},null,2)+'\n');
 console.log({...data,images:Object.fromEntries(Object.entries(data.images).map(([n,i])=>[n,[i.info.calls,i.info.triangles,i.err]]))});
}finally{await rb.close();s.close()}
