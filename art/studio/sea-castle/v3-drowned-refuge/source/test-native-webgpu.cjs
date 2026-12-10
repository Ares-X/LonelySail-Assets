const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict'),http=require('node:http'),ws=process.cwd();
const repo=path.resolve(process.env.LS_RUNTIME_ROOT||'.'),data=path.resolve(process.argv[2]||path.join(os.tmpdir(),'lonelysail-castle-native-proof'));
const model=path.resolve(__dirname,'../model.glb');
fs.mkdirSync(data,{recursive:true});
const req=n=>require(path.join(repo,'node_modules',n));
(async()=>{
const entry=`
import * as T from 'three';
import {loadVoyageGLTF,disposeVoyageObject} from './src/render/scene/asset-gltf.js';
import {prepareProps,drawProps} from './src/render/props.js';
import {makeTexture,makeTarget,withCommands,beginPass,endPass,copyTextureToBuffer} from './src/render/gpu.js';
import {device} from './src/render/context.js';
import {initializeStaticTargets,shadowTex,shadowFBO,worksFBO} from './src/render/static-targets.js';
import {Waves} from './src/world/waves.js';
window.go=async()=>{
 const variants=[];
 Waves.init(20261204);initializeStaticTargets();
 withCommands(()=>{for(const f of [shadowFBO,worksFBO]){beginPass(f,{depth:1,label:'castle fixture cleared shadow layer'});endPass();}});
 const ident=new T.Matrix4().toArray();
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
 for(const file of ['/model.glb']){
 const {scene}=await loadVoyageGLTF(file);
 const signature=[];
 scene.traverse(o=>{
  if(!o.isMesh)return;
  o.frustumCulled=false;
  const p=o.geometry.attributes;
  const m=o.material;
  signature.push({indexed:!!o.geometry.index,triangles:(o.geometry.index?.count??p.position.count)/3,
   tangents:!!p.tangent,colors:!!p.color,normal:!!p.normal,uv:!!p.uv,physical:!!m.isMeshPhysicalMaterial,
   hasMap:!!m.map,alpha:m.transparent});
  m.userData.scene={storage:1,wet:0,fog:.18,fogColor:[.014,.025,.038],uniforms:{},shadow:()=>({shadow:shadowTex,vessel:ident,works:ident,ready:0,texel:0,depth:0})};
 });
 let error=null,frames=null;
 try{prepareProps(scene);}catch(e){error=e.message;}
 if(!error){
  stage.add(scene);scene.updateMatrixWorld(true);const box=new T.Box3().setFromObject(scene,true),center=box.getCenter(new T.Vector3()),dim=box.getSize(new T.Vector3());
  camera.position.copy(center).add(new T.Vector3(.80,.46,1.4).multiplyScalar(Math.max(dim.x,dim.z)));camera.lookAt(center);camera.updateMatrixWorld(true);
  frames=[await frame()];
  scene.traverse(o=>{if(o.isMesh)o.material.userData.scene.fog=.65;});
  frames.push(await frame());
  stage.remove(scene);
 }
 variants.push({file,signature,error,frames});
 disposeVoyageObject(scene);
 }
 await window.LoneSailCover.preparedGraphics().device.queue.onSubmittedWorkDone();
 return {variants,errors};
};`;
const assembled=(await req('esbuild').build({stdin:{contents:entry,resolveDir:repo},loader:{'.wgsl':'text'},bundle:true,write:false,format:'iife'})).outputFiles[0].text;

const server=http.createServer((q,r)=>{
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<!doctype html><canvas id="c"></canvas>');}
  if(['/model.glb'].includes(q.url))return fs.createReadStream(model).pipe(r);
  if(q.url.startsWith('/assets/') && !q.url.includes('..') && fs.existsSync(path.join(repo,q.url.slice(1))))return fs.createReadStream(path.join(repo,q.url.slice(1))).pipe(r);
  r.statusCode=404;r.end();
});
await new Promise(y=>server.listen(0,'127.0.0.1',y));
const exe=process.env.CHROMIUM; const browserChoice=exe?{executablePath:exe}:{channel:'chrome'};
const b=await req('playwright-core').chromium.launch({...browserChoice,headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-unsafe-webgpu','--disable-vulkan-surface']});
try{const p=await b.newPage();const errors=[];p.on('console',m=>console.error(m.type(),m.text()));p.on('pageerror',e=>{errors.push(e.message);console.error(e.stack)});await p.goto('http://127.0.0.1:'+server.address().port);await p.evaluate(async()=>{const adapter=await navigator.gpu.requestAdapter();if(!adapter)throw Error('no adapter');const device=await adapter.requestDevice();window.LoneSailCover={bootQuery:new URLSearchParams(),bootRoot:document.documentElement,readAssetFile:()=>null,imageReady:()=>null,preparedGraphics:()=>({adapter,device})};});await p.addScriptTag({content:assembled});await p.waitForFunction(()=>typeof window.go==='function',null,{timeout:5000});const result=await p.evaluate(()=>window.go());assert.deepEqual(errors,[]);assert.deepEqual(result.errors,[]);
assert(result.variants.length===1&&result.variants[0].error===null&&result.variants[0].frames?.length===2);
for(const v of result.variants)if(v.frames){
 assert(v.frames.every(i=>i.visible>300));assert.notEqual(v.frames[0].img,v.frames[1].img);
 for(const [i,item] of v.frames.entries())fs.writeFileSync(path.join(data,v.file.slice(1,-4)+'-frame'+i+'.png'),Buffer.from(item.img,'base64'));
 for(const fr of v.frames)delete fr.img;
}
fs.writeFileSync(path.join(data,'castle-native-proof.json'),JSON.stringify(result,null,2));console.log('CASTLE DRAW',JSON.stringify(result));}finally{await b.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
