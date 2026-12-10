import {build} from 'esbuild';
import {chromium} from 'playwright-core';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import http from 'node:http';
import {once} from 'node:events';
const targets={
 'assets/model.glb':'5b701a3b5cb2986ebf1ad93a6448350793d344e734bbd0924a4b4d534a061512',
 'assets/lod-2.glb':'ef2bf3d7e2bd5d789bca7f811c09defc9741123e5a4f1e6b165297324a790bdc',
 'animate.mjs':'1c65e022057589596caa8a15bd5cf933204b28ab70683ac714f05c9418932e0a',
};
for(const [p,k]of Object.entries(targets))assert.equal(createHash('sha256').update(readFileSync(p)).digest('hex'),k,p);
for(const [p,sha]of Object.entries({'assets/model.glb':'c8d40116fc615a16cfc47f39cfe631a5672de43a','assets/lod-2.glb':'736a99efc62265db964b93d875731f5159552638','animate.mjs':'696ff38ac5adc069f6c39a08bbc3b810a6d1d741'})){
 const data=readFileSync(p);
 assert.equal(createHash('sha1').update('blob '+data.length+'\0').update(data).digest('hex'),sha,p);
}
for(const [path,sha] of Object.entries({
 'src/render/scene/asset-gltf.js':'55b0405ac894000d7d2028a34a343263dee15496',
 'src/render/scene/gltf-resource.js':'13674d85070ce2608188063747acdd3cd4f36418',
 'src/startup/cover-state.js':'c2a0b5b78bb675f6cb639e98bedab07a63b545e3',
})){
 const f=readFileSync('pinned/'+path);
 assert.equal(createHash('sha1').update('blob '+f.length+'\0').update(f).digest('hex'),sha,path);
}
const files={'/model.glb':readFileSync('assets/model.glb'),'/lod-2.glb':readFileSync('assets/lod-2.glb')};
const app=(await build({entryPoints:['verify-lod-browser.mjs'],bundle:true,write:false,format:'esm',preserveSymlinks:true})).outputFiles[0].contents;
const html='<body><canvas></canvas><script>window.LoneSailCover={readAssetFile:function(){}}</script><script type="module" src="/app.js"></script>';
const s=http.createServer((q,r)=>{
  r.setHeader('Content-Type',q.url.endsWith('.glb')?'model/gltf-binary':q.url==='/app.js'?'text/javascript':'text/html');
  r.end(files[q.url]??(q.url==='/app.js'?app:html));
});
s.listen(0,'127.0.0.1');await once(s,'listening');
const C=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const p=await C.newPage({viewport:{width:854,height:494}}),errors=[];
 p.on('pageerror',e=>{errors.push(String(e));console.error(e);});
 await p.goto('http://127.0.0.1:'+s.address().port);
 await p.waitForFunction(()=>window.proof?.done,null,{timeout:16000});
 assert.deepEqual(errors,[]);
 const ans=await p.evaluate(()=>window.proof);mkdirSync('proof',{recursive:true});
 for(const [k,x]of Object.entries(ans.renderImages))writeFileSync('proof/'+k+'.png',Buffer.from(x.split(',')[1],'base64'));
 delete ans.renderImages;
 writeFileSync('proof/browser-qa.json',JSON.stringify({browser:C.version(),targets,...ans},null,2)+'\n');
 console.log(JSON.stringify({browser:C.version(),...ans},null,2));
}finally{await C.close();s.close();}
