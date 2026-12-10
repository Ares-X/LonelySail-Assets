'use strict';
const fs=require('fs'),path=require('path'),http=require('http'),assert=require('assert/strict'),{createRequire}=require('module');
const base=path.resolve(process.env.LS_RUNTIME_ROOT||'.'), req=createRequire(path.join(base,'package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const source=process.argv[2]||'barnacles-v1.glb',candidate=process.argv[3]||'model.glb';
const entry=`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
`+fs.readFileSync(path.resolve(__dirname,'barnacle-instancing.mjs'),'utf8').replace(
 "import { InstancedMesh, Quaternion, Vector3, Matrix4, DynamicDrawUsage } from 'three';",
 "const {InstancedMesh,Quaternion,Vector3,Matrix4,DynamicDrawUsage}=T;"
)+`
const canvas=document.querySelector('canvas');
const W=960,H=720,r=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});
r.setSize(W,H);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.18;
const s=new T.Scene(),hemi=new T.HemisphereLight('#c8d6d4','#485353',1.25),
 key=new T.DirectionalLight('#f3dec8',2.0),fill=new T.DirectionalLight('#bacfe8',1.45);
key.position.set(4,6,-3);fill.position.set(5,-1,3);s.add(hemi,key,fill);
const cam=new T.PerspectiveCamera(38,W/H,.012,20);
s.background=new T.Color('#435154');
let original,current,instances;
const planeDatum=-.089630126953125;
const emb=.005;
function stoneFace(y,z){
 return .028*Math.sin(2.7*z+1.71*y)+.021*Math.sin(7.2*y-z*3.06)+.0094*Math.cos(z*11.7-y*8.4)+.0066*Math.sin(z*21.54+y*17.08);
}
function makeWall(rock){
 const g=new T.PlaneGeometry(3.55,2.12,91,69);const p=g.attributes.position,colors=[];
 const random=new T.Color();
 for(let i=0;i<p.count;i++){
  const yy=p.getY(i)-.028,zz=-p.getX(i),depth=rock?stoneFace(yy,zz):0.;
  p.setXYZ(i,depth,yy,zz);
  const m=.49+.13*Math.sin(yy*31.+4*zz+Math.sin(zz*9.+yy*15))+.16*Math.cos(zz*6-yy*13)+.095*Math.sin(yy*119-zz*127);
  const stain=Math.max(0,Math.sin(yy*12.+zz*17.)*Math.sin(zz*42+yy*23)-.37);
  const water=Math.max(0,1-Math.abs(yy+.48+.056*Math.sin(5*zz))/.16);
  random.setRGB(.050+.060*m+.009*water,.054+.061*m+.025*stain,.049+.055*m+.014*water);
  colors.push(random.r,random.g,random.b);
 }
 g.computeVertexNormals();g.setAttribute('color',new T.Float32BufferAttribute(colors,3));
 return new T.Mesh(g,new T.MeshStandardMaterial({vertexColors:true,roughness:.85}));
}
const mount=makeWall(false), wall=makeWall(true);s.add(mount,wall);
function clear(){for(const o of [original,current,instances.mesh,mount,wall])o.visible=false;}
function draw(){
 r.render(s,cam);return {image:r.domElement.toDataURL('image/png').split(',')[1],gl:r.getContext().getError(),
 draws:r.info.render.calls,triangles:r.info.render.triangles,isWebGL2:r.getContext() instanceof WebGL2RenderingContext};
}
window.load=async()=>{
 original=(await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/old')).scene;
 current=(await new GLTFLoader().loadAsync('/new')).scene;
 instances=createBarnacleInstances(current,64);s.add(original,current,instances.mesh);
 original.position.x=-planeDatum-.0018;current.position.x=-planeDatum-.0018;
 let worst=0,slope=0,ids=0;
 for(let j=0;j<8;j++)for(let i=0;i<8;i++){
  const sy=-.805+j*.22+.057*Math.sin(i*17+j*4),sz=-1.54+i*.43+.09*Math.cos(j*17+i*9);
  const xx=stoneFace(sy,sz),dy=(stoneFace(sy+.0005,sz)-stoneFace(sy-.0005,sz))/.001,dz=(stoneFace(sy,sz+.0005)-stoneFace(sy,sz-.0005))/.001;
  const norm=new T.Vector3(1,-dy,-dz).normalize(),onWall=new T.Vector3(xx,sy,sz);
  const size=.18+.090*(.5+.5*Math.sin(i*3.89+j*7.61)),roll=Math.sin(i*12.01+j*72.67)*1.8;
  instances.set(ids,onWall,norm,size,roll,emb);
  const matrix=new T.Matrix4();instances.mesh.getMatrixAt(ids++,matrix);
  const support=new T.Vector3(instances.mountPlaneX,0,0).applyMatrix4(matrix);
  const goal=onWall.clone().addScaledVector(norm,-emb);
  worst=Math.max(worst,support.distanceTo(goal));
  slope=Math.max(slope,1-norm.x);
 }
 instances.commit(64);
 const get=o=>{let tris=0;o.traverse(n=>{if(n.isMesh)tris+=(n.geometry.index?.count??n.geometry.attributes.position.count)/3;});return tris;};
 if(!(worst<1e-6&&slope>.01&&instances.mesh.boundingSphere.radius>1))throw Error('attachment/mount invariant '+worst+' '+slope);
 return {sourceTriangles:get(original),candidateTriangles:get(current),instancesPlaced:64,embedding:emb,
    maxMountWorldError:worst,largestNormalXDeficit:slope,borrowedMaterial:current.getObjectByName('BarnacleCluster_PositiveX').material===instances.mesh.material};
};
window.frame=mode=>{
 clear();s.fog=null;
 if(mode==='old'||mode==='new'){
  mount.visible=true;(mode==='old'?original:current).visible=true;
  cam.position.set(1.60,.27,.52);cam.lookAt(.0,.0,.0);
 }else{
  wall.visible=true;instances.commit(mode==='field-64'?64:16);instances.mesh.visible=true;
  cam.position.set(2.61,.19,1.27);cam.lookAt(0,mode==='field-64'?.0:-.61,0);
  s.fog=new T.FogExp2('#586464',.073);
 }
 return draw();
};
window.cleanup=()=>{
 const material=instances.mesh.material;let accidentallyDestroyed=0;material.addEventListener('dispose',()=>accidentallyDestroyed++);
 instances.dispose();return {detached:instances.mesh.parent===null,accidentallyDestroyed};
};
`;
const bundle=es.buildSync({stdin:{contents:entry,resolveDir:base,sourcefile:'barnacle-placement.mjs'},bundle:true,write:false,format:'iife'}).outputFiles[0].text;
(async()=>{
 const server=http.createServer((q,r)=>{
  if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<!doctype html><canvas></canvas><script src="/app.js"></script>');}
  if(q.url==='/app.js'){r.setHeader('Content-Type','text/javascript');return r.end(bundle);}
  if(q.url!=='/old'&&q.url!=='/new'){r.statusCode=404;return r.end();}
  r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(q.url==='/old'?source:candidate).pipe(r);
 });
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok));let b;
 try{
  b=await chromium.launch({...(process.env.CHROMIUM?{executablePath:process.env.CHROMIUM}:{}),headless:true,
   args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']});
  const p=await b.newPage({viewport:{width:960,height:720}}),errors=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  await p.goto('http://127.0.0.1:'+server.address().port+'/');await p.waitForFunction(()=>typeof window.load==='function');
  const stats=await p.evaluate(()=>window.load());
  assert.equal(stats.sourceTriangles,989908);assert(stats.candidateTriangles<=5000);assert(stats.borrowedMaterial);
  const frames={};
  for(const label of ['old','new','field-16','field-64']){
   const {image,...q}=await p.evaluate(k=>window.frame(k),label);assert.equal(q.gl,0);assert(q.isWebGL2);assert.equal(q.draws,2);
   const tris=label==='old'?stats.sourceTriangles:label==='new'?stats.candidateTriangles:stats.candidateTriangles*Number(label.split('-').at(-1));
   assert.equal(q.triangles,91*69*2+tris);assert(image.length>10000);
   fs.writeFileSync('wall-'+label+'.png',Buffer.from(image,'base64'));frames[label]=q;
  }
  const cleanup=await p.evaluate(()=>window.cleanup());assert(cleanup.detached&&!cleanup.accidentallyDestroyed);
  assert.deepEqual(errors,[]);fs.writeFileSync('placement-proof.json',JSON.stringify({stats,frames,cleanup,errors},null,2)+'\n');
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
