'use strict';
const fs=require('fs'),path=require('path'),http=require('http'),assert=require('assert/strict'),{createRequire}=require('module');
const base=path.resolve(process.env.LS_RUNTIME_ROOT||'.'), req=createRequire(path.join(base,'package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const source=process.argv[2]||'oil-lantern-v1.glb',candidate=process.argv[3]||'model.glb';
const out=es.buildSync({stdin:{contents:`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
`+fs.readFileSync(path.resolve(__dirname,'oil-lantern-runtime.mjs'),'utf8').replace("import { PointLight } from 'three';","const PointLight=T.PointLight;")+`
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),preserveDrawingBuffer:true,antialias:true});
r.setSize(840,720);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1;
const s=new T.Scene(), cam=new T.PerspectiveCamera(30,840/720,.02,20),hemi=new T.HemisphereLight(0xcddbe7,0x5d5250,1.8);
const key=new T.DirectionalLight(0xffead6,2.45),fill=new T.DirectionalLight(0xb3cdff,1.25);
key.position.set(-3,6,5);fill.position.set(3,2,-2);
const mount=new T.Mesh(new T.CylinderGeometry(.52,.54,.12,80),new T.MeshStandardMaterial({color:'#43392e',roughness:.96}));
mount.position.y=-.550;s.add(hemi,key,fill,mount);
let v1,v2,c;
const stats=o=>{
 const bounds=new T.Box3().setFromObject(o,true),mat=[];
 let triangles=0;
 o.traverse(n=>{if(n.isMesh){triangles+=(n.geometry.index?.count??n.geometry.attributes.position.count)/3;mat.push(n.material.name);}});
 return {bounds:[bounds.min.toArray(),bounds.max.toArray()],mat,triangles};
};
window.load=async()=>{
 v1=(await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/old.glb')).scene;
 v2=(await new GLTFLoader().loadAsync('/new.glb')).scene;
 const rawFlame=v2.getObjectByName('LanternFlame').material,rawGlass=v2.getObjectByName('LanternGlass').material;
 const baked={flameOpacity:rawFlame.opacity,glassOpacity:rawGlass.opacity,
   flameEmissive:rawFlame.emissive.toArray(),glassEmissive:rawGlass.emissive.toArray()};
 // Copy a loaded graph sharing original materials; controller attachments
 // must localize mutations instead of modifying the copy's glass and fire.
 const second=v2.clone(true);const d=attachOilLantern(second);
 c=attachOilLantern(v2,{pointLight:true});
 const unset=c.report(),otherBefore=d.report();
 c.setPower(1,6.1);const lit=c.report(),otherAfter=d.report();
 c.setPower(.36,6.1);const dim=c.report();
 c.setPower(0,6.1);const off=c.report();
 d.dispose();
 s.add(v1,v2);
 return {old:stats(v1),new:stats(v2),baked,unset,lit,dim,off,otherBefore,otherAfter};
};
window.frame=(old,p,onNight,side)=>{
 v1.visible=old;v2.visible=!old;
 hemi.color.set(onNight?'#9cacbc':'#cddbe7');hemi.intensity=onNight?.95:1.8;
 key.color.set(onNight?'#acbaca':'#ffead6');key.intensity=onNight?.93:2.45;
 fill.intensity=onNight?.51:1.25;
 s.background=new T.Color(onNight?'#29313a':'#6d7d84');mount.visible=onNight;
 c.setPower(p,6.1);
 cam.position.set(side?-1.58:1.48,.75,2.07);cam.lookAt(0,-.031,0);
 r.render(s,cam);
 return {image:r.domElement.toDataURL('image/png').split(',')[1],errors:r.getContext().getError(),
  isWebGL2:r.getContext() instanceof WebGL2RenderingContext,draws:r.info.render.calls};
};
`,resolveDir:base,sourcefile:'oil-lantern-review.mjs'},bundle:true,write:false,format:'iife'}).outputFiles[0].text;
(async()=>{
 const server=http.createServer((q,r)=>{
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<!doctype html><canvas></canvas><script src="/app.js"></script>');}
  if(q.url==='/app.js'){r.setHeader('Content-Type','text/javascript');return r.end(out);}
  if(q.url!=='/old.glb'&&q.url!=='/new.glb'){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(q.url==='/old.glb'?source:candidate).pipe(r);
 });
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,
   args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']});
  const p=await b.newPage({viewport:{width:840,height:720}}),errors=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  await p.goto('http://127.0.0.1:'+server.address().port+'/');
  await p.waitForFunction(()=>typeof window.frame==='function');
  const stats=await p.evaluate(()=>window.load());
  assert.deepEqual(stats.old.bounds,stats.new.bounds);assert.equal(stats.old.triangles,11316);assert.equal(stats.new.triangles,12512);
  assert.equal(stats.baked.flameOpacity,0);assert.deepEqual(stats.baked.flameEmissive,[0,0,0]);assert.deepEqual(stats.baked.glassEmissive,[0,0,0]);
  assert.deepEqual(stats.otherBefore,stats.otherAfter);assert.equal(stats.off.flameVisible,false);assert.equal(stats.off.pointIntensity,0);
  assert.deepEqual(stats.off.flameEmissive,[0,0,0]);assert.deepEqual(stats.off.glassEmissive,[0,0,0]);
  assert(stats.lit.flameVisible&&stats.lit.pointIntensity>stats.dim.pointIntensity&&stats.dim.pointIntensity>0);
  assert.equal(stats.lit.lights,1);
  const frames={};
  for(const [name,old,power,night,side] of [
    ['original-day',true,0,false,false],['candidate-day-off',false,0,false,false],
    ['original-night',true,0,true,false],['candidate-night-off',false,0,true,false],
    ['candidate-night-on',false,1,true,false],['candidate-night-on-rear',false,1,true,true]
  ]){
   const {image,...q}=await p.evaluate(args=>window.frame(...args),[old,power,night,side]);
   assert.equal(q.errors,0);assert(q.isWebGL2);assert(image.length>10000);
   frames[name]=q;fs.writeFileSync(name+'.png',Buffer.from(image,'base64'));
  }
  assert.deepEqual(errors,[]);
  fs.writeFileSync('review-proof.json',JSON.stringify({stats,frames,errors},null,2)+'\n');
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
