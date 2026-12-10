// Usage: node package/source/verify.mjs source.glb package/model.glb package/lod-2.glb work
// Requires Three r187, esbuild and playwright-core; Chrome path in CHROMIUM_PATH.
import assert from 'node:assert/strict';
import http from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {dirname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
const [source,near,low,out='work']=process.argv.slice(2);
const files=Object.fromEntries([['/source.glb',source],['/near.glb',near],['/low.glb',low]].map(([u,p])=>[u,readFileSync(p)]));
for(const f of [files['/near.glb'],files['/low.glb']]){
 const j=JSON.parse(f.subarray(20,20+f.readUInt32LE(12)));
 assert(!j.extensionsRequired?.length && j.buffers.length===1 && !j.buffers[0].uri);
 assert(j.images.length===3&&j.images.every(i=>i.bufferView!==undefined && !i.uri));
 assert(j.skins.length===1 && j.skins[0].joints.length===7);
 assert.equal(j.animations.length,1);assert.equal(j.animations[0].name,'Swim');
 assert.equal(j.meshes.length,1);assert.equal(j.meshes[0].primitives.length,1);
}
const sourceJS=`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {createDeepSeaFish} from './animate.mjs';
const canvas=document.querySelector('canvas');
const r=new T.WebGLRenderer({canvas,alpha:true,preserveDrawingBuffer:true,antialias:true});
const w=720,h=480;
r.setSize(w,h);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.setClearColor(0x000000,0);
const scene=new T.Scene();
scene.add(new T.HemisphereLight(0xe8edf3,0x636068,2.4));
const key=new T.DirectionalLight(0xffe1b2,2.2);key.position.set(2,5,3);scene.add(key);
const fill=new T.DirectionalLight(0x7baec2,1.5);fill.position.set(-3,2,-3);scene.add(fill);
const cam=new T.OrthographicCamera(-.74,.74,.74*h/w,-.74*h/w,.1,15);
const views={side:[2,.07,.02],angled:[1.6,.85,1.2],top:[0,2.2,.0001]};
const draw=(x,view='side')=>{
 const halfWidth=view==='top'?.87:.74;
 cam.left=-halfWidth;cam.right=halfWidth;cam.top=halfWidth*h/w;cam.bottom=-halfWidth*h/w;
 cam.updateProjectionMatrix();
 cam.position.fromArray(views[view]);cam.up.set(0,1,0);cam.lookAt(0,.025,0);cam.updateMatrixWorld(true);
 scene.add(x);r.render(scene,cam);scene.remove(x);
 const gl=r.getContext(),p=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,p);
 return {p,img:canvas.toDataURL('image/png').split(',')[1],gl:gl.getError(),drawCalls:r.info.render.calls,triangles:r.info.render.triangles};
};
function silhouettes(a,b){
 let u=0,x=0,countA=0,countB=0;
 for(let i=3;i<a.length;i+=4){
  const k=a[i]>127,l=b[i]>127;
  if(k||l)u++; if(k&&l)x++; if(k)countA++;if(l)countB++;
 }
 return {iou:x/Math.max(1,u),countA,countB};
}
const load=async(url,decode=false)=>{const l=new GLTFLoader();if(decode)l.setMeshoptDecoder(MeshoptDecoder);return l.loadAsync(url);};
function currentPositions(f){
 f.root.updateMatrixWorld(true);f.skin.skeleton.update();
 const p=f.skin.geometry.attributes.position,v=new T.Vector3(),data=new Float64Array(p.count*3);
 for(let i=0;i<p.count;i++){f.skin.getVertexPosition(i,v);v.toArray(data,i*3);}
 return data;
}
function distance(a,b,i){return Math.hypot(a[i*3]-b[i*3],a[i*3+1]-b[i*3+1],a[i*3+2]-b[i*3+2]);}
function stats(f){
 const p=f.skin.geometry.attributes.position,ix=f.skin.geometry.index.array;
 const rest=Float64Array.from(p.array),poses=[];
 const headIds=[],tailIds=[],finIds=[],seenPositions=new Map(),weldedPairs=[];
 for(let i=0;i<p.count;i++){const [x,y,z]=rest.slice(i*3,i*3+3);const key=x+':'+y+':'+z;if(seenPositions.has(key))weldedPairs.push([seenPositions.get(key),i]);else seenPositions.set(key,i);if(z>.285&&Math.abs(x)<.16)headIds.push(i);if(z<-.44)tailIds.push(i);if(Math.abs(x)>.31&&z>.14&&z<.29&&y<-.05)finIds.push(i);}
 let headDrift=0,tailDelta=0,finDelta=0,maxEdgeStretch=0,minEdgeStretch=1,sliverSkipped=0,boundsFinite=true,maxSeamGap=0;
 for(let k=0;k<=40;k++){
  const t=f.action.getClip().duration*k/40;
  f.action.time=t%f.action.getClip().duration;f.update(0);
  const v=currentPositions(f);if(!v.every(Number.isFinite))boundsFinite=false;
  poses.push(v);
  for(const [i,j] of weldedPairs)maxSeamGap=Math.max(maxSeamGap,Math.hypot(v[3*i]-v[3*j],v[3*i+1]-v[3*j+1],v[3*i+2]-v[3*j+2]));
  for(const i of headIds)headDrift=Math.max(headDrift,distance(rest,v,i));
  for(const i of tailIds)tailDelta=Math.max(tailDelta,distance(rest,v,i));
  for(const i of finIds)finDelta=Math.max(finDelta,distance(rest,v,i));
  for(let j=0;j<ix.length;j+=3)for(let e=0;e<3;e++){
   const a=ix[j+e]*3,b=ix[j+(e+1)%3]*3;
   const den=Math.hypot(rest[a]-rest[b],rest[a+1]-rest[b+1],rest[a+2]-rest[b+2]);
   if(den<1e-4){sliverSkipped++;continue;}
   const ratio=Math.hypot(v[a]-v[b],v[a+1]-v[b+1],v[a+2]-v[b+2])/den;
   maxEdgeStretch=Math.max(maxEdgeStretch,ratio);minEdgeStretch=Math.min(minEdgeStretch,ratio);
  }
 }
 let closed=0;
 for(let i=0;i<p.count;i++)closed=Math.max(closed,distance(poses[0],poses.at(-1),i));
 const trackClosure=Math.max(...f.action.getClip().tracks.map(t=>{
  const stride=t.getValueSize();
  return Math.hypot(...t.values.slice(0,stride).map((x,i)=>t.values.at(-stride+i)-x));
 }));
 return {headVertices:headIds.length,tailVertices:tailIds.length,finVertices:finIds.length,headDrift,tailDelta,finDelta,maxEdgeStretch,minEdgeStretch,boundsFinite,closed,trackClosure,sliverSkipped,maxSeamGap,seamPairs:weldedPairs.length};
}
window.run=async()=>{
 const src=await load('/source.glb',true),near=await load('/near.glb'),low=await load('/low.glb');
 src.scene.rotation.y=Math.atan2(-.99958539,.02879305);
 // Same transform as Blender; don't fit the A/B independently.
 src.scene.updateMatrixWorld(true);
 let lo=Infinity,hi=-Infinity;
 src.scene.traverse(o=>{if(!o.isMesh)return;const p=o.geometry.attributes.position;const v=new T.Vector3();for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld);lo=Math.min(lo,v.z);hi=Math.max(hi,v.z);}});
 src.scene.position.z=-(hi+lo)*.5/(hi-lo);src.scene.scale.setScalar(1/(hi-lo));
 const sourceInfo={length:hi-lo};
 const compare={},images={};
 let rendererErrors=0;
 for(const view of Object.keys(views)){
  const a=draw(src.scene,view),b=draw(near.scene,view),c=draw(low.scene,view);
  rendererErrors+=a.gl+b.gl+c.gl;
  compare[view]={near:silhouettes(a.p,b.p),low:silhouettes(a.p,c.p),sourceTriangles:a.triangles,nearTriangles:b.triangles,lowTriangles:c.triangles,nearDrawCalls:b.drawCalls,lowDrawCalls:c.drawCalls};
  if(view==='side'||view==='angled')Object.assign(images,{['source-'+view]:a.img,['near-'+view]:b.img,['low-'+view]:c.img});
 }
 const a=createDeepSeaFish(near,{phaseSeconds:.18}),b=createDeepSeaFish(near,{phaseSeconds:1.18}),c=createDeepSeaFish(low);
 const snapshot=currentPositions(b);
 for(let i=0;i<24;i++)a.update(1/60);
 const sameB=currentPositions(b).every((x,i)=>x===snapshot[i]);
 let separatePhase=0;
 function verifyDetached(){
  a.dispose();b.update(.1);
  return currentPositions(b).some((x,i)=>x!==snapshot[i]);
 }
 function phases(){
  for(const t of [0,.5,1,1.5]){
   a.action.time=t;a.update(0);const d=draw(a.root,'top');rendererErrors+=d.gl;images['swim-'+t]=d.img;
  }
 }
 let aPositions=null;
 // Position sampling is kept separate from the renderer and from render time.
 aPositions=currentPositions(a);
 for(let i=0;i<snapshot.length;i++)separatePhase=Math.max(separatePhase,Math.abs(aPositions[i]-snapshot[i]));
 const nearMotion=stats(a),lowMotion=stats(c);
 phases();
 const independent={uniqueBones:a.skin.skeleton.bones.every((x,i)=>x!==b.skin.skeleton.bones[i]),sameB,separatePhase,bAliveAfterAReleased:verifyDetached()};
 c.dispose();b.dispose();
 return {images,sourceInfo,compare,nearMotion,lowMotion,independent,rendererErrors,renderer:r.getContext().getParameter(r.getContext().RENDERER)};
};
`;
const js=(await build({stdin:{contents:sourceJS,resolveDir:dirname(fileURLToPath(import.meta.url))},write:false,bundle:true,format:'iife'})).outputFiles[0].text;
const server=http.createServer((q,r)=>{
 if(q.url==='/'){r.setHeader('Content-Type','text/html; charset=utf-8');r.end('<canvas></canvas><script src="/client.js"></script>');}
 else if(q.url==='/client.js'){r.setHeader('Content-Type','application/javascript');r.end(js);}
 else if(files[q.url]){r.setHeader('Content-Type','model/gltf-binary');r.end(files[q.url]);}
 else{r.statusCode=404;r.end();}
});
await new Promise(fn=>server.listen(0,'127.0.0.1',fn));
let browser;
try{
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const p=await browser.newPage({viewport:{width:720,height:480}}),errors=[];
 p.on('pageerror',e=>errors.push(String(e)));
 await p.goto('http://127.0.0.1:'+server.address().port);
 const q=await p.evaluate(()=>window.run());
 for (const [name,im]of Object.entries(q.images))writeFileSync(resolve(out,name+'.png'),Buffer.from(im,'base64'));
 delete q.images;writeFileSync(resolve(out,'verify.json'),JSON.stringify({...q,errors},null,2)+'\n');
 console.log(JSON.stringify(q,null,2));
 assert.deepEqual(errors,[]);
 assert.equal(q.rendererErrors,0);
 for(const r of Object.values(q.compare)){
  assert.equal(r.nearDrawCalls,1);assert.equal(r.lowDrawCalls,1);
  assert.ok(r.near.iou>.955&&r.low.iou>.925,JSON.stringify(r));
 }
 for(const r of [q.nearMotion,q.lowMotion]){
  assert(r.boundsFinite&&r.headVertices>20&&r.tailVertices>20);
  assert(r.headDrift<1e-5 && r.tailDelta>.04&&r.tailDelta<.21,JSON.stringify(r));
  assert(r.maxEdgeStretch<1.38 &&r.minEdgeStretch>.62,JSON.stringify(r));
  assert(r.finVertices>20&&r.finDelta>.008&&r.finDelta<.04,JSON.stringify(r));
  assert(r.seamPairs>0&&r.maxSeamGap<1e-6,JSON.stringify(r));
  assert(r.trackClosure<1e-6&&r.closed<1e-6);
 }
 assert(q.independent.uniqueBones&&q.independent.sameB&&q.independent.bAliveAfterAReleased&&q.independent.separatePhase>.03);
}finally{
 await browser?.close();
 await new Promise(fn=>server.close(fn));
}

