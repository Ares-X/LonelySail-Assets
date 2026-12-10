// Usage: CHROMIUM_PATH=/tmp/chromium node verify.mjs source.glb model.glb lod-2.glb results GAME_SNAPSHOT
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import http from 'node:http';
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
const [source,near,far,output,game]=process.argv.slice(2);
assert(game,'expected pinned source snapshot or exact game checkout');
const local=dirname(fileURLToPath(import.meta.url));
const deps=resolve(dirname(createRequire(import.meta.url).resolve('three')),'../..');
const files={'/source.glb':readFileSync(source),'/model.glb':readFileSync(near),'/lod-2.glb':readFileSync(far)};
const fixtures={
 'src/render/scene/asset-gltf.js':'55b0405ac894000d7d2028a34a343263dee15496',
 'src/render/scene/gltf-resource.js':'13674d85070ce2608188063747acdd3cd4f36418',
 'src/startup/cover-state.js':'c2a0b5b78bb675f6cb639e98bedab07a63b545e3',
};
for(const [p,want]of Object.entries(fixtures)){
 const b=readFileSync(resolve(game,p)),sha=createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
 assert.equal(sha,want,p);
}
for(const [p,b]of Object.entries(files).slice(1)){
 const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));
 assert(!j.extensionsRequired?.length&&!j.buffers[0].uri,p);
 assert(j.meshes.length===1&&j.meshes[0].primitives.length===1&&j.skins[0].joints.length===7,p);
 assert(j.images.length===3&&j.images.every(x=>x.bufferView!==undefined&&!x.uri),p);
 assert(j.animations.length===1&&j.animations[0].name==='Swim',p);
}
const client=`
import * as T from 'three';
import {loadVoyageGLTF,disposeVoyageObject} from ${JSON.stringify(resolve(game,'src/render/scene/asset-gltf.js'))};
import {createHumpback,loadHumpback} from './runtime.mjs';

const canvas=document.querySelector('canvas'),w=864,h=576;
const r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setSize(w,h);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;r.setClearColor(0x000000,0);
const scene=new T.Scene();
scene.add(new T.HemisphereLight(0xd2e7f8,0x424f55,2.2));
const key=new T.DirectionalLight(0xe4f0ff,2.1);key.position.set(-15,30,15);scene.add(key,key.target);
key.castShadow=true;key.shadow.mapSize.set(1024,1024);
Object.assign(key.shadow.camera,{left:-17,right:17,top:17,bottom:-17,near:2,far:70});key.shadow.camera.updateProjectionMatrix();
key.shadow.bias=-.00019;key.shadow.normalBias=.045;
const fill=new T.DirectionalLight(0xa5bce1,.85);fill.position.set(12,4,-5);scene.add(fill);
const plane=new T.Mesh(new T.PlaneGeometry(52,52),new T.MeshStandardMaterial({color:0x6c8d9c,roughness:.93}));
plane.rotation.x=-Math.PI/2;plane.position.y=-6.5;plane.receiveShadow=true;scene.add(plane);
const cam=new T.OrthographicCamera(-11.4,11.4,7.6,-7.6,.1,95);
const views={side:{pos:[28,1.4,.45],half:11.4},quarter:{pos:[17,9,20],half:11.4},dorsal:{pos:[.001,25,-.6],half:14.8},shadow:{pos:[10,22,10],half:19.2}};
function draw(object,view='side',shadow=false){
 const s=views[view];cam.position.fromArray(s.pos);cam.up.set(0,1,0);cam.lookAt(0,shadow?-2.4:0,-.95);cam.left=-s.half;cam.right=s.half;cam.top=s.half*h/w;cam.bottom=-cam.top;cam.updateProjectionMatrix();
 plane.visible=shadow;key.castShadow=shadow;r.shadowMap.needsUpdate=true;
 scene.add(object);r.render(scene,cam);scene.remove(object);
 const gl=r.getContext(),pixels=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
 return {pixels,img:canvas.toDataURL('image/png').split(',')[1],glError:gl.getError(),triangles:r.info.render.triangles,calls:r.info.render.calls};
}
function iou(a,b){
 let n=0,u=0,p=0,q=0,minX=w,maxX=-1,minY=h,maxY=-1;const W=w;
 for(let i=3;i<a.length;i+=4){
  const x=a[i]>127,y=b[i]>127;
  if(x||y)u++;if(x&&y)n++;if(x)p++;if(y)q++;
  if(x||y){const id=(i-3)/4,a=id%W,b=Math.floor(id/W);minX=Math.min(minX,a);maxX=Math.max(maxX,a);minY=Math.min(minY,b);maxY=Math.max(maxY,b);}
 }
 return {iou:n/Math.max(1,u),basePixels:p,variantPixels:q,margin:Math.min(minX,w-1-maxX,minY,h-1-maxY)};
}
function positions(f){
 f.root.updateMatrixWorld(true);f.skin.skeleton.update();
 const p=f.skin.geometry.attributes.position,v=new T.Vector3(),out=new Float64Array(p.count*3);
 for(let i=0;i<p.count;i++)f.skin.getVertexPosition(i,v).toArray(out,i*3);
 return out;
}
function motion(f,port=0,starboard=0){
 const g=f.skin.geometry,base=Float64Array.from(g.attributes.position.array),ix=g.index.array;
 const head=[],tail=[],fin=[],edges=[],pairs=[],known=new Map();
 for(let i=0;i<base.length;i+=3){
  const [x,y,z]=base.slice(i,i+3);
  if(z>4.5&&Math.abs(x)<1.5)head.push(i);
  if(z<-7.7)tail.push(i);
  if(Math.abs(x)>3.6&&z>.14&&z<3.5&&y<-1.75)fin.push(i);
  const k=x+','+y+','+z;if(known.has(k))pairs.push([known.get(k),i]);else known.set(k,i);
 }
 const diff=(a,b,i,j)=>Math.hypot(a[i]-b[j],a[i+1]-b[j+1],a[i+2]-b[j+2]);
 for(let i=0;i<ix.length;i+=3)for(let j=0;j<3;j++){
  const a=3*ix[i+j],b=3*ix[i+(j+1)%3],l=diff(base,base,a,b);
  if(l>.002)edges.push([a,b,l]);
 }
 const report={seamPairs:pairs.length,seamGap:0,headSamples:head.length,tailSamples:tail.length,finSamples:fin.length,headM:0,tailYM:0,tailXM:0,finM:0,minEdge:1,maxEdge:1,maxDisplacementM:0,finite:true};
 let start;
 for(let p=0;p<=48;p++){
  f.action.time=(f.action.getClip().duration*p/48)%f.action.getClip().duration;f.update(0,{port,starboard});
  const x=positions(f);report.finite&&=x.every(Number.isFinite);
  if(!p)start=x;
  for(const i of head)report.headM=Math.max(report.headM,diff(x,base,i,i));
  for(const i of tail){report.tailYM=Math.max(report.tailYM,Math.abs(x[i+1]-base[i+1]));report.tailXM=Math.max(report.tailXM,Math.abs(x[i]-base[i]));}
  for(const i of fin)report.finM=Math.max(report.finM,diff(x,base,i,i));
  for(const [i,j]of pairs)report.seamGap=Math.max(report.seamGap,diff(x,x,i,j));
  for(const [a,b,l]of edges){const v=diff(x,x,a,b)/l;report.minEdge=Math.min(report.minEdge,v);report.maxEdge=Math.max(report.maxEdge,v);}
  for(let i=0;i<x.length;i+=3)report.maxDisplacementM=Math.max(report.maxDisplacementM,diff(x,base,i,i));
  if(p===48)report.loopPoseDeltaM=Math.max(...x.map((v,i)=>Math.abs(v-start[i])));
 }
 report.trackClosure=Math.max(...f.action.getClip().tracks.map(t=>{const k=t.getValueSize();return Math.hypot(...t.values.slice(0,k).map((x,i)=>x-t.values.at(-k+i)));}));
 return report;
}
function differences(a,b){let n=0;for(let i=0;i<a.length;i+=4)if(Math.max(...a.slice(i,i+3).map((v,k)=>Math.abs(v-b[i+k])))>7)n++;return n;}
window.run=async()=>{
 const s=await loadVoyageGLTF('/source.glb'),near=await loadVoyageGLTF('/model.glb'),far=await loadVoyageGLTF('/lod-2.glb');
 const scale=16.7/(.489274174+.492081791);
 s.scene.rotation.y=Math.PI;s.scene.scale.setScalar(scale);s.scene.position.z=-.95+scale*(.489274174-.492081791)/2;
 const compare={},images={};let renderError=0;
 for(const view of ['side','quarter','dorsal']){
  const a=draw(s.scene,view),b=draw(near.scene,view),c=draw(far.scene,view);
  images['source-'+view]=a.img;images['near-'+view]=b.img;images['far-'+view]=c.img;
  compare[view]={near:iou(a.pixels,b.pixels),far:iou(a.pixels,c.pixels),triangles:[a.triangles,b.triangles,c.triangles],drawCalls:[a.calls,b.calls,c.calls]};
  renderError+=a.glError+b.glError+c.glError;
 }
 const a=createHumpback(near,{phaseSeconds:.6,castShadow:true}),b=createHumpback(near,{phaseSeconds:2.7}),l=createHumpback(far);
 const exactScale=new T.Box3().setFromObject(near.scene,true).getSize(new T.Vector3()).toArray();
 const beforeB=positions(b);a.update(.17);
 const identicalB=positions(b).every((x,i)=>x===beforeB[i]);const distinctBones=a.skin.skeleton.bones.every((x,i)=>x!==b.skin.skeleton.bones[i]);
 const aMotion=motion(a),lowMotion=motion(l),manualMotion=[];
 for(const i of [-.12,.12])for(const j of [-.12,.12])for(const [lod,f]of [['near',a],['far',l]])
  manualMotion.push({lod,requested:[i,j],...motion(f,i,j)});
 a.update(0);
 const port=a.skin.skeleton.bones.find(x=>x.name==='Pectoral_Port'),star=a.skin.skeleton.bones.find(x=>x.name==='Pectoral_Starboard');
 const q=port.quaternion.clone().normalize(),other=star.quaternion.clone().normalize();
 const angle=(a,b)=>a.clone().normalize().angleTo(b);
 a.update(0,{port:.12});const manual=angle(port.quaternion,q),opposite=angle(star.quaternion,other);
 const one=port.quaternion.clone().normalize();
 for(let i=0;i<12;i++)a.update(0,{rate:0,port:.12});
 const noDrift=angle(port.quaternion,one);a.update(0,{rate:0});
 const returned=angle(port.quaternion,q);
 for(const [i,t]of [0,1.425,2.85,4.275].entries()){
  a.action.time=t;a.update(0);const s=draw(a.root,'side');
  images['swim-'+i]=s.img;renderError+=s.glError;
 }
 a.action.time=1.425;a.update(0);const withShadow=draw(a.root,'shadow',true);
 a.skin.castShadow=false;const noShadow=draw(a.root,'shadow',true);a.skin.castShadow=true;
 const shadowPixels=differences(withShadow.pixels,noShadow.pixels);images.shadow=withShadow.img;renderError+=withShadow.glError+noShadow.glError;
 a.dispose();b.update(.12);
 const remainingB=positions(b).some((x,i)=>x!==beforeB[i]);b.dispose();l.dispose();
 disposeVoyageObject(s.scene);disposeVoyageObject(near.scene);disposeVoyageObject(far.scene);

 const stale=new AbortController();stale.abort();
 const pending=new AbortController();
 const opts={loadVoyageGLTF,disposeVoyageObject};
 const abort=async (url,signal,delay)=>{try{const p=loadHumpback(url,{...opts,signal:signal.signal});if(delay)setTimeout(()=>signal.abort(),delay);await p;return false;}catch(e){return e.name==='AbortError';}};
 const preAborted=await abort('/model.glb',stale,0),midFetchAborted=await abort('/slow.glb',pending,35);
 const saved=await fetch('/model.glb').then(r=>r.arrayBuffer());
 window.voyageBuffers.set('/retained.glb',Promise.resolve({arrayBuffer:async()=>saved}));
 const owned=await loadHumpback('/retained.glb',opts);
 const tex=new Set();for(const v of Object.values(owned.skin.material))if(v?.isTexture)tex.add(v);
 let geo=0,disposeTex=0,disposeMat=0;
 owned.skin.geometry.addEventListener('dispose',()=>geo++);
 owned.skin.material.addEventListener('dispose',()=>disposeMat++);
 for(const x of tex)x.addEventListener('dispose',()=>disposeTex++);
 scene.add(owned.root);owned.dispose();owned.dispose();window.voyageBuffers.clear();
 return {compare,exactScale,nearMotion:aMotion,farMotion:lowMotion,manualMotion,renderError,shadowPixels,
  independent:{identicalB,distinctBones,remainingB},pectoral:{manual,opposite,noDrift,returned},
  lifecycle:{preAborted,midFetchAborted,geometryReleased:geo,texturesReleased:disposeTex,materialReleased:disposeMat,objectDetached:!owned.root.parent},images};
};
`;
const js=(await build({stdin:{contents:client,resolveDir:local},bundle:true,write:false,format:'iife',nodePaths:[deps]})).outputFiles[0].text;
const server=http.createServer((q,r)=>{
 if(q.url==='/'){r.setHeader('Content-Type','text/html; charset=utf-8');return r.end('<canvas></canvas><script>window.voyageBuffers=new Map();window.LoneSailCover={readAssetFile:u=>window.voyageBuffers.get(u)};</script><script src="/qa.js"></script>');}
 if(q.url==='/qa.js'){r.setHeader('Content-Type','application/javascript; charset=utf-8');return r.end(js);}
 if(q.url==='/slow.glb'){setTimeout(()=>{if(!r.destroyed){r.setHeader('Content-Type','model/gltf-binary');r.end(files['/model.glb']);}},300);return;}
 if(files[q.url]){r.setHeader('Content-Type','model/gltf-binary');return r.end(files[q.url]);}
 r.statusCode=404;r.end();
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
mkdirSync(output,{recursive:true});
let browser;
try{
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:864,height:576}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:'+server.address().port);
 const q=await page.evaluate(()=>window.run());
 for(const [n,b]of Object.entries(q.images))writeFileSync(resolve(output,n+'.png'),Buffer.from(b,'base64'));
 delete q.images;writeFileSync(resolve(output,'verify.json'),JSON.stringify({...q,errors},null,2)+'\n');console.log(JSON.stringify(q,null,2));
 assert.deepEqual(errors,[]);assert.equal(q.renderError,0);
 for(const c of Object.values(q.compare)){assert(c.near.iou>.984&&c.far.iou>.965&&c.near.margin>6&&c.far.margin>6,JSON.stringify(c));assert.deepEqual(c.drawCalls,[1,1,1]);assert.equal(c.triangles[1],18960);assert(c.triangles[2]>=4750&&c.triangles[2]<=5050);}
 assert(Math.abs(q.exactScale[2]-16.7)<.005,JSON.stringify(q.exactScale));
 for(const m of [q.nearMotion,q.farMotion]){
  assert(m.finite&&m.headSamples>20&&m.finSamples>20&&m.tailSamples>20,JSON.stringify(m));
  assert(m.headM<.0001&&m.tailYM>.6&&m.tailYM<2.8&&m.tailXM<.0001&&m.finM>.14,JSON.stringify(m));
  assert(m.minEdge>.62&&m.maxEdge<1.38&&m.seamPairs>0&&m.seamGap<.00001,JSON.stringify(m));
  assert(m.maxDisplacementM<2.8&&m.loopPoseDeltaM<.000001&&m.trackClosure<.000001,JSON.stringify(m));
 }
 assert.equal(q.manualMotion.length,8);
 for(const m of q.manualMotion)assert(m.finite&&m.minEdge>.62&&m.maxEdge<1.38&&m.seamGap<.00001&&m.maxDisplacementM<2.8,JSON.stringify(m));
 assert(q.shadowPixels>100,JSON.stringify(q.shadowPixels));
 assert(q.independent.identicalB&&q.independent.distinctBones&&q.independent.remainingB);
 assert(Math.abs(q.pectoral.manual-.06)<.0001&&q.pectoral.opposite<.0001&&q.pectoral.noDrift<.0001&&q.pectoral.returned<.0001,JSON.stringify(q.pectoral));
 assert.deepEqual(q.lifecycle,{preAborted:true,midFetchAborted:true,geometryReleased:1,texturesReleased:3,materialReleased:1,objectDetached:true});
}finally{
 await browser?.close();
 await new Promise(r=>server.close(r));
}

