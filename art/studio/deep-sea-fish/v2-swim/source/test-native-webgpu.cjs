const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict'),http=require('node:http'),ws=process.cwd();
const repo=path.resolve(process.env.LS_RUNTIME_ROOT||'.'),data=path.resolve(process.argv[2]||path.join(os.tmpdir(),'lonelysail-fish-webgpu-proof'));
const pack=path.resolve(__dirname,'..');
fs.mkdirSync(data,{recursive:true});
const req=n=>require(path.join(repo,'node_modules',n));
(async()=>{
const entry=`
import * as T from 'three';
import {createDeepSeaFishLOD} from ${JSON.stringify(path.join(__dirname,'fish-lod.mjs'))};
import {loadVoyageGLTF,disposeVoyageObject} from './src/render/scene/asset-gltf.js';
import {prepareProps,drawProps} from './src/render/props.js';
import {makeTexture,makeTarget,withCommands,beginPass,endPass,copyTextureToBuffer} from './src/render/gpu.js';
import {device} from './src/render/context.js';
import {initializeStaticTargets} from './src/render/static-targets.js';
import {Waves} from './src/world/waves.js';
window.go=async()=>{
 const variants=[];
 Waves.init(20261204);initializeStaticTargets();
 const w=256,h=192;
 let errors=[];device.addEventListener('uncapturederror',e=>errors.push(e.error.message));
 const color=makeTexture({label:'Fish fixture color',size:[w,h],format:'rgba16float',target:true});
 const depth=makeTexture({label:'Fish fixture depth',size:[w,h],format:'depth24plus',target:true});
 const target=makeTarget({color:[color],depth});
 const read=device.createBuffer({size:w*h*8,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ});
 const conv=document.createElement('canvas');conv.width=w;conv.height=h;const ctx=conv.getContext('2d');
 const sky={scale:1,ready:0,cloudBase:300,sunDir:[.2,1,.32],moonDir:[.2,.9,-.3]};
 const camera=new T.PerspectiveCamera(34,w/h,.01,30);
 const stage=new T.Scene(),sun=new T.DirectionalLight(0xdbeaff,2.8),moon=new T.DirectionalLight(0x466b9a,.4),amb=new T.HemisphereLight(0x8bb9d6,0x1a3337,1.2);
 sun.position.set(.4,1,1.5);moon.position.set(-.5,.25,-1.2);stage.add(sun,moon,amb);
 async function frame(){
   withCommands(()=>{beginPass(target,{clear:[0,0,0,1],depth:1,label:'deep sea fish laboratory'});drawProps(stage,camera,sky);endPass();copyTextureToBuffer(color,read,w*8);});
   await read.mapAsync(GPUMapMode.READ);
   const pixels=new Float16Array(read.getMappedRange());
   const result=ctx.createImageData(w,h);let visible=0;
   for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const dest=(y*w+x)*4,src=((h-1-y)*w+x)*4;
    if(pixels[src]>.002||pixels[src+1]>.002||pixels[src+2]>.002)visible++;
    for(let k=0;k<3;k++)result.data[dest+k]=Math.round(255*Math.min(1,Math.pow(Math.max(0,pixels[src+k]),1/2.2)));
    result.data[dest+3]=255;
   }
   read.unmap();
   ctx.putImageData(result,0,0);return {visible,img:conv.toDataURL().split(',')[1]};
 }
 const sources={};
 for(const tier of ['near','far']) {
    const gltf=await loadVoyageGLTF('/'+tier+'-compatible.glb');let mesh;
    gltf.scene.traverse(o=>{if(o.isSkinnedMesh)mesh=o;});
    mesh.frustumCulled=false;
    mesh.material.userData.scene={storage:1,wet:0,fog:.18,fogColor:[.014,.025,.038],uniforms:{}};
    prepareProps(gltf.scene);
    sources[tier]=gltf;
 }
 const leases=[],drops=[];
 async function acquire(tier,{signal}){
    const seq=leases.length;leases.push(tier);
    await new Promise(resolve=>setTimeout(resolve,tier==='far'?25:15)); // deliberately ignore abort
    return {gltf:sources[tier],release:()=>drops.push(seq)};
 }
 const a=createDeepSeaFishLOD(acquire,{phaseSeconds:.31});
 const b=createDeepSeaFishLOD(acquire,{phaseSeconds:1.1});
 stage.add(a.root);
 await Promise.all([a.whenSettled(),b.whenSettled()]);
 camera.position.set(1.0,.14,1.3);camera.lookAt(0,0,0);camera.updateMatrixWorld(true);
 const snap=()=>{
  let skin; a.root.traverse(o=>{if(o.isSkinnedMesh&&o.parent.visible)skin=o;});
  if(!skin)throw Error('missing visible skin');
  return {tier:a.status.tier,phase:a.status.phaseSeconds,peer:b.status.phaseSeconds, q:skin.skeleton.bones.map(o=>o.quaternion.toArray()).flat()};
 };
 const a0=snap();a.setProjectedSize(50);a.update(.36,1);b.update(.19,1);
 const whilePending=snap();const near=await frame();
 await a.whenSettled();const farSnap=snap();const far=await frame();
 for(const n of [70,90,80,95,65])a.setProjectedSize(n);
 const hyster=snap();
 a.setProjectedSize(100);const back=snap();await a.whenSettled();const nearAgain=snap();
 a.setProjectedSize(40);const stale=a.whenSettled();await Promise.resolve();
 a.setProjectedSize(110);await stale;
 const reversed=snap();
 a.dispose();b.dispose();
 for(const gltf of Object.values(sources))disposeVoyageObject(gltf.scene);
 variants.push({file:'/active-lod.glb',frames:[near,far],a0,whilePending,farSnap,hyster,back,nearAgain,reversed,leases,drops});
 await window.LoneSailCover.preparedGraphics().device.queue.onSubmittedWorkDone();
 return {variants,errors};
};`;
const assembled=(await req('esbuild').build({stdin:{contents:entry,resolveDir:repo},loader:{'.wgsl':'text'},nodePaths:[path.join(repo,'node_modules')],bundle:true,write:false,format:'iife'})).outputFiles[0].text;

const server=http.createServer((q,r)=>{
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<!doctype html><canvas id="c"></canvas>');}
  if(['/near.glb','/near-compatible.glb','/far.glb','/far-compatible.glb'].includes(q.url))return fs.createReadStream(path.join(pack,q.url.includes('near')?'model.glb':'lod-2.glb')).pipe(r);
  if(q.url.startsWith('/assets/') && !q.url.includes('..') && fs.existsSync(path.join(repo,q.url.slice(1))))return fs.createReadStream(path.join(repo,q.url.slice(1))).pipe(r);
  r.statusCode=404;r.end();
});
await new Promise(y=>server.listen(0,'127.0.0.1',y));
const exe=process.env.CHROMIUM;
const browserChoice=exe?{executablePath:exe}:{channel:'chrome'};
const b=await req('playwright-core').chromium.launch({...browserChoice,headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-unsafe-webgpu','--disable-vulkan-surface']});
try{const p=await b.newPage();const errors=[];p.on('console',m=>console.error(m.type(),m.text()));p.on('pageerror',e=>{errors.push(e.message);console.error(e.stack)});await p.goto('http://127.0.0.1:'+server.address().port);await p.evaluate(async()=>{const adapter=await navigator.gpu.requestAdapter();if(!adapter)throw Error('no adapter');const device=await adapter.requestDevice();window.LoneSailCover={bootQuery:new URLSearchParams(),bootRoot:document.documentElement,readAssetFile:()=>null,imageReady:()=>null,preparedGraphics:()=>({adapter,device})};});await p.addScriptTag({content:assembled});await p.waitForFunction(()=>typeof window.go==='function',null,{timeout:5000});const result=await p.evaluate(()=>window.go());assert.deepEqual(errors,[]);assert.deepEqual(result.errors,[]);
const v=result.variants[0], eps=1e-12;
const equal=(a,b)=>Math.abs(a-b)<eps;
assert(v.a0.tier==='near'&&v.whilePending.tier==='near'&&v.farSnap.tier==='far'&&v.hyster.tier==='far'&&v.back.tier==='far'&&v.nearAgain.tier==='near'&&v.reversed.tier==='near');
assert(equal(v.a0.phase,.31)&&equal(v.whilePending.phase,.67)&&equal(v.farSnap.phase,.67)&&equal(v.nearAgain.phase,.67)&&equal(v.reversed.phase,.67));
assert(equal(v.a0.peer,1.1)&&equal(v.farSnap.peer,1.29)&&equal(v.reversed.peer,1.29));
assert.equal(new Set(v.drops).size,v.leases.length);assert.equal(v.drops.length,v.leases.length);
v.roundTripQuaternionMaxDelta=Math.max(...v.nearAgain.q.map((x,i)=>Math.abs(x-v.whilePending.q[i])));assert(v.roundTripQuaternionMaxDelta<eps);
v.quaternionMaxDelta=Math.max(...v.farSnap.q.map((x,i)=>Math.abs(x-v.whilePending.q[i])));
for(const k of ['a0','whilePending','farSnap','hyster','back','nearAgain','reversed'])delete v[k].q;
for(const v of result.variants)if(v.frames){
 assert(v.frames.every(i=>i.visible>300));assert.notEqual(v.frames[0].img,v.frames[1].img);
 for(const [i,item] of v.frames.entries())fs.writeFileSync(path.join(data,v.file.slice(1,-4)+'-frame'+i+'.png'),Buffer.from(item.img,'base64'));
 for(const fr of v.frames)delete fr.img;
}
fs.writeFileSync(path.join(data,'fish-lod-motion-proof.json'),JSON.stringify(result,null,2));console.log('FISH DRAW',JSON.stringify(result));}finally{await b.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
