'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {chromium}=require('playwright-core');
const fs=require('node:fs');
const path=require('node:path');

async function startServer(t){
  const root=path.resolve(__dirname,'../..');
  const child=spawn(process.execPath,['tools/build-assets.cjs','--serve'],{cwd:root,stdio:['ignore','pipe','pipe']});
  t.after(()=>child.kill());
  let output='';
  await new Promise((resolve,reject)=>{
    child.stdout.on('data',chunk=>{output+=chunk;if(output.includes('http://127.0.0.1:4174/'))resolve();});
    child.stderr.on('data',chunk=>{output+=chunk;});
    child.once('error',reject);child.once('exit',code=>reject(Error('Studio server exited '+code+': '+output)));
  });
}
function pngStats(data){
  return new Promise((resolve,reject)=>{
    const img=new Image();
    img.onerror=reject;
    img.onload=()=>{
      const canvas=document.createElement('canvas');canvas.width=img.width;canvas.height=img.height;
      const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);
      const {width:w,height:h}=canvas;
      const pixels=ctx.getImageData(0,0,w,h).data;
      const colors=[new Set(),new Set()];
      for(let y=2;y<h-2;y+=4)for(let x=2;x<w-2;x+=4){
        const offset=(y*w+x)*4;
        colors[x<w/2?0:1].add((pixels[offset]>>3)*1024+(pixels[offset+1]>>3)*32+(pixels[offset+2]>>3));
      }
      resolve({width:w,height:h,colors:colors.map(c=>c.size)});
    };
    img.src=data;
  });
}
test('real WebGPU gallery thumbnail, model inspection, comparison, LOD and snapshot', {timeout:240000}, async t=>{
  await startServer(t);
  // Chromium's software adapter is explicitly requested for CI only. No device
  // simulation in app, and no FPS or hardware claim is inferred from this test.
  const browser=await chromium.launch({channel:'chrome',headless:true,args:[
    '--enable-unsafe-webgpu','--use-webgpu-adapter=swiftshader','--use-angle=swiftshader',
    '--enable-unsafe-swiftshader','--use-vulkan=swiftshader','--enable-features=Vulkan','--disable-vulkan-surface'
  ]});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1280,height:800},deviceScaleFactor:1});
  page.setDefaultTimeout(60000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const consoleErrors=[];page.on('console',m=>{if(m.type()==='error')consoleErrors.push(m.text());});
  // Test-only LOD record points to a second genuine published GLB. This exercises
  // explicit file selection, not the visual validity of those unrelated models as LOD.
  await page.route('**/manifest.json',async route=>{
    const response=await route.fetch();const manifest=await response.json();
    const a=manifest.assets.find(a=>a.id==='coiled-rope'),b=manifest.assets.find(a=>a.id==='oak-barrel');
    a.lods=[{level:'lod-test',...b.model}];
    await route.fulfill({response,json:manifest});
  });
  await page.goto('http://127.0.0.1:4174/');
  await page.locator('#gallery-grid .gallery-card').first().waitFor({state:'visible'});
  await page.locator('#search').fill('coiled-rope');
  await page.locator('#gallery-grid .gallery-card').scrollIntoViewIfNeeded();
  await page.locator('#gallery-grid img[data-generated=true]').waitFor({state:'visible'});
  const thumbnail=await page.locator('#gallery-grid img[data-generated=true]').evaluate(async img=>{
    await img.decode();
    const canvas=document.createElement('canvas');canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;
    const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);const data=ctx.getImageData(0,0,canvas.width,canvas.height).data;
    const unique=new Set();
    for(let i=0;i<data.length;i+=16)unique.add((data[i]>>3)*1024+(data[i+1]>>3)*32+(data[i+2]>>3));
    return {width:canvas.width,height:canvas.height,colors:unique.size};
  });
  console.log('Rendered GLB thumbnail:',thumbnail);
  assert.equal(thumbnail.width,320);assert.equal(thumbnail.height,200);assert.ok(thumbnail.colors>10);

  await page.goto('http://127.0.0.1:4174/?asset=coiled-rope');
  const adapter=await page.evaluate(async()=>{const a=await navigator.gpu?.requestAdapter();return a?{description:a.info?.description||'available'}:null;});
  assert.ok(adapter,'Actual WebGPU adapter required in CI');
  console.log('WebGPU CI adapter:',adapter.description);
  await page.locator('#model-controls').waitFor({state:'visible'});
  await page.waitForFunction(()=>document.querySelector('#runtime').textContent.includes('WebGPU'));
  assert.match(await page.locator('#runtime').textContent(),/纹理估算/);
  assert.ok(await page.locator('#inspect-node option').count()>1);
  assert.ok(await page.locator('#inspect-material option').count()>0);
  assert.match(await page.locator('#material-info').textContent(),/Roughness/);
  await page.locator('#inspect-node').selectOption({index:1});
  assert.match(await page.locator('#node-info').textContent(),/可见 Mesh/);
  await page.locator('#inspect-node').selectOption('-1');
  await page.locator('#wire').click();
  assert.equal(await page.locator('#wire').getAttribute('aria-pressed'),'true');
  await page.locator('#wire').click();
  await page.locator('#compare-target').selectOption('oak-barrel');
  await page.locator('#stage-labels').waitFor({state:'visible'});
  await page.waitForFunction(()=>document.querySelector('#runtime').textContent.includes('B ·'));
  assert.equal(await page.locator('#stage canvas').count(),1);
  assert.match(await page.locator('#slot-b-label').textContent(),/橡木桶/);
  const downloadPromise=page.waitForEvent('download');
  await page.locator('#download-snapshot').click();
  const download=await downloadPromise;
  const screenshot=fs.readFileSync(await download.path());
  const stats=await page.evaluate(pngStats,'data:image/png;base64,'+screenshot.toString('base64'));
  console.log('Rendered comparison screenshot:',stats);
  assert.ok(stats.width>200&&stats.height>200);
  assert.ok(stats.colors.every(count=>count>10),'Both halves must contain rendered, non-uniform pixels');
  await page.locator('#compare-target').selectOption('');
  await page.locator('#model-controls').waitFor({state:'visible'});
  await page.locator('#lod-a').selectOption('lod-test');
  await page.locator('#model-controls').waitFor({state:'visible'});
  await page.waitForFunction(()=>document.querySelector('#runtime').textContent.includes('WebGPU'));
  assert.equal(await page.locator('#lod-a').inputValue(),'lod-test');
  // Genuine model with skin animation; playback control must be available.
  await page.goto('http://127.0.0.1:4174/?asset=green-sea-turtle');
  await page.locator('#clip-row').waitFor({state:'visible'});
  assert.ok(await page.locator('#clips option').count()>0);
  await page.locator('#play').click();
  assert.equal(await page.locator('#play').getAttribute('aria-pressed'),'true');
  // This published candidate requires EXT_meshopt_compression.
  await page.goto('http://127.0.0.1:4174/?asset=gothic-church--v1');
  await page.waitForFunction(()=>document.querySelector('#hero').naturalWidth>0);
  await page.locator('#show-model').click();
  await page.locator('#model-controls').waitFor({state:'visible'});
  await page.waitForFunction(()=>document.querySelector('#runtime').textContent.includes('纹理估算'));
  assert.ok(await page.locator('#inspect-node option').count()>1);
  assert.deepEqual(errors,[]);
  assert.deepEqual(consoleErrors.filter(e=>/WebGPU|GPUValidationError|THREE\./.test(e)),[]);
});
