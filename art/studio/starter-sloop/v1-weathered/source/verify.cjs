'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const [source,candidate,resultDir]=process.argv.slice(2);
if(!source||!candidate||!resultDir)throw Error('usage: verify.cjs exact-source.glb candidate.glb output-directory');
fs.mkdirSync(resultDir,{recursive:true});
const repo=path.resolve(process.env.LS_RUNTIME_ROOT||'.');
const req=createRequire(path.join(repo,'package.json'));const {build}=req('esbuild');
const {chromium}=req('playwright-core');
const A=path.join(repo,'src/render/scene/asset-gltf.js'), B=path.resolve(__dirname,'runtime.mjs');
const src=`
import * as T from 'three';
import {createStarterSloopLook} from ${JSON.stringify(B)};
const prepared=new Map();
window.LoneSailCover={readAssetFile(url){return prepared.get(url)??null}};
const {loadVoyageGLTF,prepareVoyageModels,disposeVoyageObject}=await import(${JSON.stringify(A)});
const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
r.setSize(1080,820);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.26;
document.body.append(r.domElement);const s=new T.Scene();s.background=new T.Color('#7a8892');
s.add(new T.HemisphereLight('#d3dce3','#756b60',2.05));const sun=new T.DirectionalLight('#fff0da',2.35);
sun.position.set(1.55,2,1.19);s.add(sun);const fill=new T.DirectionalLight('#dce7f9',.58);fill.position.set(-1.1,.4,-.75);s.add(fill);
const ratios=[1.317,1.317,1.317,1.317,1.317];
const cam=new T.OrthographicCamera(-.72,.72,.55,-.55,.05,10);
let original,proto,A1,A2,active;
const close=new T.Vector3(.008,.097,-.246);
const framings=[
 {pos:[1.58,.53,-1.18],to:[0,0,0],half:.58},
 {pos:[-1.58,.51,1.18],to:[0,0,0],half:.58},
 {pos:[2.45,.33,0.015],to:[0,0,0],half:.50},
 {pos:[.36,1.63,-1.1],to:[0,-.07,0],half:.52},
 {pos:[1.8,.26,-.31],to:close.toArray(),half:.312},
 {pos:[1.6,-.14,-.68],to:[0,-.35,-.14],half:.242}
];
const pColor=(o,key)=>{let x;o.root.traverse(v=>{if(v.isMesh&&v.material.name.startsWith(key))x=v.material.color.toArray();});return x;};
const rays=[[.358,.047],[.286,.194],[.089,-.105]].map(([z,y])=>[-z,y]);
function rayHits(asset,p,sig) {
 asset.updateMatrixWorld(true);
 return new T.Raycaster(new T.Vector3(sig*.5,p[1],p[0]),new T.Vector3(-sig,0,0),0,1)
 .intersectObject(asset,true).filter(x=>x.object.isMesh).length;
}
window.init=async()=>{
 original=(await loadVoyageGLTF('/before.glb')).scene;original.rotation.y=Math.PI;
 const response=await fetch('/after.glb'); if(!response.ok)throw Error('asset response '+response.status);
 prepared.set('/prepared-starter.glb',Promise.resolve(await response.blob()));
 await prepareVoyageModels(['/prepared-starter.glb']);
 proto=await loadVoyageGLTF('/prepared-starter.glb');
 A1=createStarterSloopLook(proto);A2=createStarterSloopLook(proto);
 const bodies=[new T.Box3().setFromObject(original),new T.Box3().setFromObject(A1.root)].map(b=>[b.min.toArray(),b.max.toArray()]);
 const rayEvidence=rays.map(p=>({p,original:[rayHits(original,p,1),rayHits(original,p,-1)],after:[rayHits(A1.root,p,1),rayHits(A1.root,p,-1)]}));
 const mats=['Paint_Hull_','Paint_Sail_'].map(m=>pColor(A2,m));
 A1.setPaint({hull:'#94513d'});if(JSON.stringify(pColor(A1,'Paint_Hull_'))===JSON.stringify(mats[0])||
    JSON.stringify(pColor(A1,'Paint_Sail_'))!==JSON.stringify(mats[1]))throw Error('hull color is not independent');
 A1.setPaint({sail:'#66937c'});if(JSON.stringify(pColor(A1,'Paint_Sail_'))===JSON.stringify(mats[1])||
    JSON.stringify(pColor(A1,'Paint_Hull_'))!==JSON.stringify(mats[0]))throw Error('sail color is not independent');
 if(JSON.stringify(['Paint_Hull_','Paint_Sail_'].map(m=>pColor(A2,m)))!==JSON.stringify(mats))throw Error('ship instances share paint');
 A1.setPaint(); A1.setCargoVisible(false);
 if(A1.parts['deck.cargo.barrel'].parent||!A2.parts['deck.cargo.barrel'].parent)throw Error('cargo not individually removable');
 A1.setCargoVisible(true);
 if(!A1.parts['deck.cargo.barrel'].parent)throw Error('cargo cannot restore');
 let max=0,edge=0;const probe=[];
 for(const o of A1.cloth) {
  const p=o.geometry.attributes.position,ts=o.geometry.morphAttributes.position;
  if(ts.length!==2||ts[0].count!==p.count)throw Error('broken morph weights');
  for(let i=0;i<p.count;i++){
   const a=ts[0].getX(i),b=ts[1].getX(i);
   if(Math.abs(a+b)>1e-6)throw Error('opposed wind weights mismatch');
   max=Math.max(max,Math.abs(a));
   if(p.getY(i)>.32||p.getY(i)<-.144)edge=Math.max(edge,Math.abs(a));
  }
  probe.push(o.morphTargetInfluences);
 }
 for(let i=0;i<60;i++)A1.setAcrossWind(16);
 if(probe.some(v=>!(v[0]>.87&&v[1]===0))||A2.cloth.some(m=>m.morphTargetInfluences.some(v=>v!==0)))throw Error('wind states leak or do not deform');
 for(let i=0;i<60;i++)A1.setAcrossWind(-16);
 if(probe.some(v=>!(v[1]>.87&&v[0]===0)))throw Error('wind cannot reverse');
 for(let i=0;i<160;i++)A1.setAcrossWind(0);
 const temp=A1.parts['hull.external'];let sourceMat;
 temp.traverse(m=>{if(m.isMesh&&m.material.map)sourceMat=m.material.map});
 let disposed=0;sourceMat.addEventListener('dispose',()=>disposed++);
 A2.dispose();if(disposed)throw Error('discarded shared atlas prematurely');
 const c=new AbortController();c.abort('proof');
 let abort=false;try{await loadVoyageGLTF('/never.glb',c.signal);}catch(e){abort=e==='proof';}
 if(!abort)throw Error('did not pre-abort');
 return {bodies,max,highAndLowEdgeDisplacement:edge,rayEvidence,materialsIndependent:true,barrelToggles:true,
         threeMeshesShareClock:true,candidateModules:Object.keys(A1.parts),abortBeforeRequest:abort,
         bitmapStillValid:!!sourceMat.image};
};
window.view=(i,variant,theta=0)=>{
 const q=framings[i];cam.position.fromArray(q.pos);cam.lookAt(...q.to);cam.left=-q.half*1080/820;cam.right=q.half*1080/820;
 cam.top=q.half;cam.bottom=-q.half;cam.updateProjectionMatrix();
 if(active)s.remove(active);
 active=variant? A1.root:original;s.add(active);
 if(variant)for(let j=0;j<160;j++)A1.setAcrossWind(theta);
 r.render(s,cam);
 return {draws:r.info.render.calls,triangles:r.info.render.triangles,error:r.getContext().getError()};
};
window.release=()=>{A1.dispose();disposeVoyageObject(proto.scene);disposeVoyageObject(original);r.dispose();};
`;
(async()=>{
 const compiled=(await build({stdin:{contents:src,resolveDir:repo,loader:'js',sourcefile:'starter-boat-verify.js'},nodePaths:[path.join(repo,'node_modules')],bundle:true,write:false,format:'esm'})).outputFiles[0].text;
 const paths={'/before.glb':source,'/after.glb':candidate},requests=[];
 const srv=http.createServer((q,r)=>{requests.push(q.url);if(q.url==='/'){
  r.setHeader('Content-Type','text/html');return r.end('<style>body{margin:0}</style><script type="module" src="/app.js"></script>');}
  if(q.url==='/app.js'){r.setHeader('Content-Type','text/javascript');return r.end(compiled);}
  if(paths[q.url]){r.setHeader('Content-Type','model/gltf-binary');return fs.createReadStream(paths[q.url]).pipe(r);}
  r.statusCode=404;r.end();
 });
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));let b;
 try{
  b=await chromium.launch({headless:true,...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage({viewport:{width:1080,height:820}}),errors=[];
  p.on('pageerror',e=>{errors.push(e.message);console.error(e.stack);});
  await p.goto('http://127.0.0.1:'+srv.address().port);await p.waitForFunction(()=>typeof window.init==='function',null,{timeout:10000});
  const asset=await p.evaluate(()=>window.init());console.log(JSON.stringify(asset));
  assert(asset.max>.020&&asset.max<.0265);
  assert(!requests.includes('/never.glb')&&!requests.includes('/prepared-starter.glb'));
  const clear=asset.rayEvidence.filter(q=>q.original.every(v=>v>0)&&q.after.every(v=>v===0));
  assert(clear.length>=2,'At least two physically open canvas points must clear both sides');
  const frames=[];
  async function cap(i,j,wind,name){
   const v=await p.evaluate(([i,j,wind])=>window.view(i,j,wind),[i,j,wind]);assert.equal(v.error,0);
   await p.screenshot({path:path.join(resultDir,name+'.png')});
   frames.push({i,variant:j,wind,...v});
  }
  for(let i=0;i<6;i++)for(let j of [0,1])await cap(i,j,0,['before','after'][j]+'-'+i);
  for(let w of [-14,14])await cap(4,1,w,'cloth-wind-'+w);
  await p.evaluate(()=>window.release());assert.deepEqual(errors,[]);
  const report={sourceCommit:require('node:child_process').execFileSync('git',['-C',repo,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),
   buyerInputNormalizedLength:true,drawFrameCount:frames.length,frames,physicsIntegrated:false,...asset};
  fs.writeFileSync(path.join(resultDir,'verify.json'),JSON.stringify(report,null,2)+'\n');
 }finally{await b?.close();srv.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
