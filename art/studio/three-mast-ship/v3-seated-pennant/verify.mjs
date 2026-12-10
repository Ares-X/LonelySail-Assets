
import {createServer} from 'node:http';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const here=fileURLToPath(new URL('.',import.meta.url)), deps=process.env.LS_TEST_NODE_MODULES;
const {chromium}=createRequire(import.meta.url)(join(deps,'playwright-core'));
const root=join(deps,'three');
const exactInputs={'source.glb':'cbca11d438ef9d53dccdef118fca0c58165c89cc2846025f5836e1a6620bdf56',
 'prototype.glb':'88700910b948827b1286947b3867819362317ea86824e8ec0cbe1d5e4f246327'};
for(const [name,expected] of Object.entries(exactInputs)){
 const raw=await readFile(join(here,name));
 assert.equal(createHash('sha256').update(raw).digest('hex'),expected,name);
}
assert.equal(JSON.parse(await readFile(join(root,'package.json'),'utf8')).version,'0.187.0');
const home='<!doctype html><meta charset="utf-8"><script type="importmap">{"imports":{"three":"/three/three.module.js","three/addons/":"/addons/"}}</script><script type="module" src="/view.mjs"></script>';
const server=createServer(async(req,res)=>{
 const p=new URL(req.url,'http://localhost').pathname;
 if(p==='/'){res.setHeader('Content-Type','text/html');res.end(home);return}
 if(p==='/favicon.ico'){res.statusCode=204;res.end();return}
 const path=['/view.mjs','/source.glb','/prototype.glb'].includes(p)?join(here,p.slice(1)):
 p.startsWith('/three/')&&!p.includes('..')?join(root,'build',p.slice(7)):
 p.startsWith('/addons/')&&!p.includes('..')?join(root,'examples/jsm',p.slice(8)):null;
 if(!path){res.statusCode=404;res.end();return}
 try {const b=await readFile(path);res.setHeader('Content-Type',p.endsWith('.glb')?'model/gltf-binary':'text/javascript');res.end(b)}
 catch{res.statusCode=404;res.end()}
});
await new Promise(ok=>server.listen(0,'127.0.0.1',ok));let browser;
try {
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--no-sandbox','--disable-background-networking'],
 env:{...process.env,TMPDIR:here,TMP:here,TEMP:here,HOME:here}});
 const page=await browser.newPage();
 page.on('pageerror',e=>process.stderr.write(String(e)+'\n'));
 await page.goto('http://127.0.0.1:'+server.address().port);
 await page.waitForFunction(()=>!!window.shipQC,{timeout:18000});
 const {png,closePNG,wholePNG,...facts}=await page.evaluate(()=>window.shipQC);
 facts.chromium=browser.version();await writeFile(join(here,'compare-actual.png'),Buffer.from(png,'base64'));
 await writeFile(join(here,'preview-compare-close.png'),Buffer.from(closePNG,'base64'));
 await writeFile(join(here,'preview-compare-whole.png'),Buffer.from(wholePNG,'base64'));
 facts.inputHashes=exactInputs;
 await writeFile(join(here,'render-proof.json'),JSON.stringify(facts,null,2)+'\n');console.log(JSON.stringify(facts));
}finally{await browser?.close();server.closeAllConnections();await new Promise(ok=>server.close(ok));}


