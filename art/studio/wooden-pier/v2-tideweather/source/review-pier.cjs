'use strict';
const fs=require('fs'),path=require('path'),http=require('http'),assert=require('assert/strict'),{createRequire}=require('module');
const base=path.resolve(process.env.LS_RUNTIME_ROOT||'.'), req=createRequire(path.join(base,'package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const original=process.argv[2]||'input-model.glb',candidate=process.argv[3]||'model.glb';
const code=`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
` + fs.readFileSync(path.resolve(__dirname,'pier-walkway.mjs'),'utf8').replace("import { Matrix4, Vector3 } from 'three';","const {Matrix4,Vector3}=T;") + `
const cvs=document.querySelector('canvas'), W=960,H=720;
const r=new T.WebGLRenderer({canvas:cvs,antialias:true,preserveDrawingBuffer:true});
r.setSize(W,H);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.10;
const s=new T.Scene(),hem=new T.HemisphereLight('#c4d4db','#485350',1.47),
    k=new T.DirectionalLight('#ffebd6',2.18),f=new T.DirectionalLight('#bad1ed',1.34),
    camera=new T.PerspectiveCamera(30,W/H,.010,50);
k.position.set(-4,7,6);f.position.set(3,2,-4);s.add(hem,k,f);
const sea=new T.Mesh(new T.PlaneGeometry(24,24,170,170).rotateX(-Math.PI/2),
new T.ShaderMaterial({uniforms:{t:{value:3.4}},vertexShader:\`
varying vec3 w;
uniform float t;
void main(){w=(modelMatrix*vec4(position,1.)).xyz;
w.y+=.006*sin(dot(w.xz,vec2(6.7,17.7))+t*.6)+.0022*sin(dot(w.xz,vec2(-43.5,24.25))-t*1.06);
gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}
\`, fragmentShader:\`
varying vec3 w;
void main(){
  vec3 n=normalize(cross(dFdx(w),dFdy(w))),v=normalize(cameraPosition-w),l=normalize(vec3(-.43,.53,.74));
  float rim=pow(1.-abs(v.y),3.);
  float sparkle=pow(max(0.,dot(n,normalize(v+l))),66.);
  float ribbons=pow(.5+.5*sin(w.x*26.1+w.z*45.4+1.7*sin(w.z*9.3-w.x*4.5)),13.);
  vec3 c=mix(vec3(.015,.049,.044),vec3(.089,.130,.130),rim)+sparkle*.165 + .011*ribbons;
  float fog=1.-exp(-.092*length(cameraPosition-w)*length(cameraPosition-w));
  c=mix(c,vec3(.171,.227,.229),fog);
  gl_FragColor=vec4(c,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
\`}));
sea.position.y=-.170;sea.visible=false;s.add(sea);
let a,b,w;
const cams={front:[1.30,1.11,1.66],back:[-1.29,.64,-1.84],walking:[.14,.286,.881],
   tide:[1.55,.35,1.97],far:[3.75,.83,4.77]};
function measure(root){
 const g=new T.Box3().setFromObject(root,true);let m=0,tri=0;
 root.traverse(o=>{if(o.isMesh){m++;tri+=o.geometry.index.count/3;}});
 return {bounds:[g.min.toArray(),g.max.toArray()],meshCount:m,triangles:tri};
}
window.load=async()=>{
 a=(await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/old')).scene;
 b=(await new GLTFLoader().loadAsync('/new')).scene;
 s.add(a,b);s.updateMatrixWorld(true);
 w=createPierWalkway(b);
 return {old:measure(a),new:measure(b),xHalfWidth:w.halfWidth,
    zRange:[w.zMin,w.zMax],maxPlankGap:w.maxPlankGap,
    deckY:w.datum.getWorldPosition(new T.Vector3()).y};
};
window.probe=()=>{
 const ray=new T.Raycaster(),yAxis=new T.Vector3(0,-1,0),xsec=[-.084,-.045,0,.045,.084];
 ray.near=.001;ray.far=.095;
 const scan=(p)=>{ray.set(p.clone().add(new T.Vector3(0,.071,0)),yAxis);return ray.intersectObject(b,true);};
 const q={samples:0,maxStepY:0, unsupportedSingleRay:0, unsupportedFootprint:0, overheadHits:0,railHits:0,maxObservedGap:0};
 const N=481;
 for(const x of xsec){
  let streak=0;
  for(let i=0;i<N;i++){
   const z=w.zMin+.008+(w.zMax-w.zMin-.016)*i/(N-1),p=w.pointAt(z,x);
   if(!w.contains(p))throw Error('world/local walk datum disagreement');
   const direct=scan(p);
   const dy=direct.length?p.y-direct[0].point.y:Infinity;
   q.samples++;
   if(Math.abs(dy)>.0028){q.unsupportedSingleRay++;streak++;}
   else{
    q.maxStepY=Math.max(q.maxStepY,Math.abs(dy));
    q.maxObservedGap=Math.max(q.maxObservedGap,streak*(w.zMax-w.zMin)/(N-1));streak=0;
    continue;
   }
   if(![-.0076,.0076].some(dz=>scan(w.pointAt(z+dz,x)).some(h=>Math.abs(p.y-h.point.y)<.0028)))q.unsupportedFootprint++;
  }
 }
 const {y}=w.datum.getWorldPosition(new T.Vector3());
 q.endBayRays=0;q.endBayObstructions=0;
 for(const side of [-1,1])for(const x of [-.072,0,.065])for(const localY of [-.171,-.161]){
   const z=side<0?w.zMin:w.zMax,xp=w.pointAt(z,x),inward=new T.Vector3(0,0,-side).applyQuaternion(w.datum.getWorldQuaternion(new T.Quaternion())).normalize();
   xp.y=localY;xp.addScaledVector(inward,-.019);
   ray.near=.001;ray.far=.070;ray.set(xp,inward);
   if(ray.intersectObject(b,true).length)q.endBayObstructions++;
   q.endBayRays++;
 }
 for(const x of xsec)for(const dy of [.008,.04,.09,.145,.21,.36]){
  const p=w.pointAt(w.zMin+.001,x);p.y=y+dy;
  const t=w.pointAt(w.zMax-.001,x);t.y=p.y;
  const span=t.clone().sub(p);ray.near=.0001;ray.far=span.length();
  ray.set(p,span.normalize());if(ray.intersectObject(b,true).length)q.overheadHits++;
 }
 // A separate adjacent segment fits both snap sockets without bending the deck.
 const spacing=w.end.getWorldPosition(new T.Vector3()).sub(w.start.getWorldPosition(new T.Vector3()));
 const linked=b.clone(true);linked.position.add(spacing);linked.updateMatrixWorld(true);
 const pp=createPierWalkway(linked);
 q.socketTranslationGap=w.end.getWorldPosition(new T.Vector3()).distanceTo(pp.start.getWorldPosition(new T.Vector3()));
 q.plateJunctionHeightDelta=Math.abs(w.datum.getWorldPosition(new T.Vector3()).y-pp.datum.getWorldPosition(new T.Vector3()).y);
 q.zSeamWorld=spacing.length();
 return q;
};
window.draw=(newer,mode)=>{
 a.visible=!newer;b.visible=newer;sea.visible=['tide','far'].includes(mode);
 s.background=new T.Color(sea.visible?'#768584':'#6d7d84');
 s.fog=sea.visible?new T.FogExp2('#758685',.096):null;
 k.color.set(sea.visible?'#deecd3':'#ffebd6');k.intensity=sea.visible?1.62:2.18;
 hem.intensity=sea.visible?1.39:1.47;
 camera.position.fromArray(cams[mode]);camera.lookAt(0,-.083,0);
 r.render(s,camera);
 return {image:cvs.toDataURL('image/png').split(',')[1],gl:r.getContext().getError(),
   isWebGL2:r.getContext() instanceof WebGL2RenderingContext,calls:r.info.render.calls,triangles:r.info.render.triangles};
};
`;
const bundle=es.buildSync({stdin:{contents:code,resolveDir:base,sourcefile:'wet-pier-review.mjs'},bundle:true,write:false,format:'iife'}).outputFiles[0].text;
(async()=>{
 const server=http.createServer((q,r)=>{
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<!doctype html><canvas></canvas><script src="/app.js"></script>');}
  if(q.url==='/app.js'){r.setHeader('Content-Type','text/javascript');return r.end(bundle);}
  if(q.url!=='/old'&&q.url!=='/new'){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(q.url==='/old'?original:candidate).pipe(r);
 });
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,
   args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']});
  let p=await b.newPage({viewport:{width:960,height:720}}),errors=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  await p.goto('http://127.0.0.1:'+server.address().port+'/');await p.waitForFunction(()=>typeof window.load==='function');
  const stats=await p.evaluate(()=>window.load());
  assert.equal(stats.old.triangles,1980032);assert(stats.new.triangles<8400);
  const validation=await p.evaluate(()=>window.probe());
  const views={};
  for(const mode of ['front','back','walking','tide','far'])for(const newer of [false,true]){
   if(!newer&&mode==='walking')continue;
   const {image,...q}=await p.evaluate(args=>window.draw(...args),[newer,mode]);
   assert.equal(q.gl,0);assert(q.isWebGL2);assert.equal(q.calls,['tide','far'].includes(mode)?2:1);
   assert.equal(q.triangles,(newer?stats.new.triangles:stats.old.triangles)+(['tide','far'].includes(mode)?57800:0));
   const n=(newer?'v2':'v1')+'-'+mode;
   views[n]=q;fs.writeFileSync(n+'.png',Buffer.from(image,'base64'));
  }
  assert.deepEqual(errors,[]);
  fs.writeFileSync('review-proof.json',JSON.stringify({stats,validation,views,errors},null,2)+'\n');
  console.log(validation);
  assert.equal(validation.overheadHits,0);assert.equal(validation.unsupportedFootprint,0);assert(validation.endBayRays===12&&validation.endBayObstructions===0);
  assert(validation.socketTranslationGap<1e-8&&validation.plateJunctionHeightDelta<1e-8);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
