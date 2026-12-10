'use strict';
const fs=require('node:fs'), path=require('node:path'), http=require('node:http'),
  assert=require('node:assert/strict'), crypto=require('node:crypto');
const {createRequire}=require('node:module');
const repo=path.resolve(process.env.LS_RUNTIME_ROOT||'../../LonelySail');
const dep=createRequire(path.join(repo,'package.json'));
const {build}=dep('esbuild'), {chromium}=dep('playwright-core');
const asset=path.resolve(process.argv[2]||path.join(__dirname,'../../model.glb'));
const target=path.resolve(process.argv[3]||__dirname);
const expected='41034c6c1c1a4d38b0ea2ceb030ad41717e442c4682e6397b9268c86228e0b2f';
const sha=()=>crypto.createHash('sha256').update(fs.readFileSync(asset)).digest('hex');
(async()=>{
  fs.mkdirSync(target,{recursive:true});assert.equal(sha(),expected);
  const bundle=(await build({entryPoints:[path.join(__dirname,'scene.mjs')],absWorkingDir:repo,nodePaths:[path.join(repo,'node_modules')],bundle:true,write:false,format:'esm'})).outputFiles[0].contents;
  const server=http.createServer((q,r)=>{
    if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<!doctype html><style>html,body{margin:0;padding:0;background:#000;overflow:hidden}canvas{display:block}</style><script type="module" src="/scene.js"></script>');}
    if(q.url==='/scene.js'){r.setHeader('Content-Type','text/javascript');return r.end(bundle);}
    if(q.url==='/model.glb'){r.setHeader('Content-Type','model/gltf-binary');return fs.createReadStream(asset).pipe(r);}
    if(q.url==='/favicon.ico'){r.statusCode=204;return r.end();}
    r.statusCode=404;r.end();
  });
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  let browser;
  try{
    browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM||undefined,
      args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
    const page=await browser.newPage({viewport:{width:1536,height:918}}), errors=[];
    page.on('pageerror',e=>{errors.push(e.message);console.error(e.stack);});
    page.on('console',msg=>{if(msg.type()==='error'){errors.push(msg.text());console.error(msg.text());}});
    await page.goto('http://127.0.0.1:'+server.address().port);
    await page.waitForFunction(()=>!!window.proof,null,{timeout:30000});
    const proof=await page.evaluate(()=>window.proof);
    assert.deepEqual(errors,[]);assert.equal(proof.glError,0);assert.equal(proof.modelLengthM,7);
    await page.screenshot({path:path.join(target,'preview-rain.png')});
    assert.equal(sha(),expected);
    fs.writeFileSync(path.join(target,'proof.json'),JSON.stringify({modelSha256:expected,modelUntouched:true,errors,...proof},null,2)+'\n');
    console.log(JSON.stringify(proof));
  }finally{await browser?.close();server.close();}
})().catch(e=>{console.error(e); process.exitCode=1;});
