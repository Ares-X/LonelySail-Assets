'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const req=createRequire(path.resolve(process.env.LS_RUNTIME_ROOT || '.', 'package.json'));
const es=req('esbuild'),{chromium}=process.env.LS_PLAYWRIGHT_ADAPTER ? require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)) : req('playwright-core');
const baseline=path.resolve(process.argv[2]||'sea-castle-v1.glb'),candidate=path.resolve(process.argv[3]||process.argv[2]||'sea-castle-v1.glb');
const js=es.buildSync({stdin:{contents:`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const W=840,H=720;
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),preserveDrawingBuffer:true,antialias:true});
r.setSize(W,H,false);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1;
const s=new T.Scene(), cam=new T.PerspectiveCamera(34,W/H,.01,20), hemi=new T.HemisphereLight(0xcddbe7,0x5d5250,1.8);
const key=new T.DirectionalLight(0xffead6,2.45),fill=new T.DirectionalLight(0xb3cdff,1.25);
s.add(hemi,key,fill);s.background=new T.Color('#6d7d84');key.position.set(-3,6,5);fill.position.set(3,2,-2);
const gl=r.getContext();
const slot={};
const views={harbor:[1.48,.70,2.07],headland:[-1.58,.39,1.92],rear:[-1.45,.67,-2.15],dusk:[1.48,.70,2.07],tide:[1.49,-.275,1.97]};
const seaMesh=new T.Mesh(new T.PlaneGeometry(27,27,200,200).rotateX(-Math.PI/2),
new T.ShaderMaterial({side:T.FrontSide,
vertexShader:\`
uniform float time;
varying vec3 w;
void main(){
  w=(modelMatrix*vec4(position,1.)).xyz;
  vec2 p=w.xz;
  w.y += .012*sin(dot(p,vec2(5.,9.65))+time*.66)+.005*sin(dot(p,vec2(-17.5,14.2))-time*.91)+.003*sin(dot(p,vec2(31.2,-22.3))+time*.2);
  gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);
}\`,
fragmentShader:\`
varying vec3 w;
void main(){
  vec3 p=cameraPosition-w;
  float d=length(p), nY=.36+.62*pow(1.-abs(normalize(p).y),2.);
  vec3 n=normalize(cross(dFdx(w),dFdy(w)));
  float silk=pow(max(0.,dot(n,normalize(vec3(-.12,1.,.29)))),15.);
  // Thinner waveface sparkle at the wind lead; macroscopic color stays cold gray-blue.
  float seam=pow(.5+.5*sin(w.x*21.4+w.z*44.2+sin(w.z*12.9)),9.);
  vec3 wave=mix(vec3(.026,.054,.058),vec3(.094,.149,.152),.52*silk*nY)+.005*seam;
  vec3 mist=vec3(.125,.181,.184);
  wave=mix(wave,mist,1.-exp(-0.093*d*d));
  gl_FragColor=vec4(wave,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}\`,uniforms:{time:{value:4.3}}
}));
seaMesh.position.y=-.446;seaMesh.visible=false;s.add(seaMesh);
const fogColor=new T.Color('#778d8d');
const marine=new T.FogExp2(fogColor,.179);
window.measure=async function(file){
 const g=await new GLTFLoader().loadAsync('/'+file),root=g.scene;slot[file]=root;
 const bounds=new T.Box3().setFromObject(root);let count=0,vertices=0,triangles=0,usesColor=false;
 root.traverse(o=>{if(o.isMesh){const p=o.geometry.attributes.position;count++;vertices+=p.count;triangles+=(o.geometry.index?.count??p.count)/3;usesColor ||= !!o.geometry.attributes.color;}});
 s.add(root);root.visible=false;
 return {meshCount:count,vertices,triangles,usesColor,bounds:[bounds.min.toArray(),bounds.max.toArray()],clips:g.animations.length};
};
window.frame=function(file,mode){
 for(const [k,o] of Object.entries(slot))o.visible=k===file;
 const dusk=mode==='dusk', tide=mode==='tide';
 seaMesh.visible=tide;s.fog=tide?marine:null;
 s.background.set(tide?fogColor:dusk?'#2f3949':'#6d7d84');
 hemi.color.set(tide?'#adc5c7':'#cddbe7');
 hemi.intensity=tide?.98:dusk?.96:1.8;
 key.color.set(tide?'#c7d8d2':'#ffead6');key.intensity=tide?1.18:dusk?.70:2.45;
 fill.color.set(tide?'#adc8cc':'#b3cdff');fill.intensity=tide?.75:dusk?1.05:1.25;
 cam.position.fromArray(views[mode]);cam.lookAt(0,tide?-.112:-.02,0);
 r.render(s,cam);
 return {image:r.domElement.toDataURL('image/png').split(',')[1],gl:gl.getError(),calls:r.info.render.calls,triangles:r.info.render.triangles,isWebGL2:gl instanceof WebGL2RenderingContext,renderer:gl.getParameter(gl.RENDERER)};
};
`,resolveDir:process.env.LS_RUNTIME_ROOT || process.cwd(),sourcefile:'castle-preview.mjs'},bundle:true,write:false,format:'iife'}).outputFiles[0].text;
const server=http.createServer((q,r)=>{
 const p=q.url;if(p==='/index.html'){r.setHeader('Content-Type','text/html; charset=utf-8');return r.end('<!doctype html><canvas></canvas><script src="/app.js"></script>');}
 if(p==='/app.js'){r.setHeader('Content-Type','text/javascript');return r.end(js);}
 if(!['/v1.glb','/v2.glb'].includes(p)){r.statusCode=404;return r.end();}
 r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(p==='/v1.glb'?baseline:candidate).pipe(r);
});
(async()=>{
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage({viewport:{width:840,height:720}}),errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
  await p.goto('http://127.0.0.1:'+server.address().port+'/index.html');
  await p.waitForFunction(()=>typeof window.measure==='function');const report={};
  for(const v of (baseline===candidate?['v1']:['v1','v2'])){
   const f=v+'.glb';const measure=await p.evaluate(f=>window.measure(f),f);
   report[v]={...measure,frames:{}};
   for(const k of ['harbor','headland','rear','dusk','tide']){
    const {image,...stats}=await p.evaluate(([f,k])=>window.frame(f,k),[f,k]);assert.equal(stats.gl,0);assert(stats.isWebGL2);assert.equal(stats.calls,k==='tide'?2:1);assert.equal(stats.triangles,measure.triangles+(k==='tide'?80000:0));assert(image.length>10000);
    report[v].frames[k]=stats;fs.writeFileSync(v+'-'+k+'.png',Buffer.from(image,'base64'));
   }
  }
  assert.deepEqual(errors,[]);
  if(report.v2){assert(report.v2.vertices>=20000);assert(report.v2.bounds[1][1]<report.v1.bounds[1][1]-.09);assert(report.v2.usesColor);}
  fs.writeFileSync('runtime-ab.json',JSON.stringify(report,null,2)+'\n');
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
