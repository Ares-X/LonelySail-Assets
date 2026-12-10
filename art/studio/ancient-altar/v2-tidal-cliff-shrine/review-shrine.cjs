'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const hash=require('node:crypto').createHash; const fingerprint=f=>hash('sha256').update(fs.readFileSync(f)).digest('hex');
const req=createRequire(path.resolve(process.env.LS_RUNTIME_ROOT||'.','package.json')),es=req('esbuild');
const {chromium}=process.env.LS_PLAYWRIGHT_ADAPTER?require(path.resolve(process.env.LS_PLAYWRIGHT_ADAPTER)):req('playwright-core');
const js=es.buildSync({stdin:{contents:`
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
const W=960,H=720;
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),preserveDrawingBuffer:true,antialias:true});
r.setSize(W,H,false);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1;
const s=new T.Scene(), cam=new T.PerspectiveCamera(33,W/H,.01,28);
const hemi=new T.HemisphereLight(0xa6bbcb,0x4c5654,1.24), key=new T.DirectionalLight(0xdce1d9,2.33), fill=new T.DirectionalLight(0x7297ba,.94);
s.add(hemi,key,fill);key.position.set(2,5,5);fill.position.set(-3,2,-3);
const gl=r.getContext(), slot={}, stage=new T.Group();s.add(stage);
const silhouette=new T.MeshBasicMaterial({color:0xffffff,toneMapped:false});
const looks={
 front:[[2.04,1.03,1.21],[.018,-.065,.016]],
 portrait:[[1.97,1.46,.27],[.055,-.075,.013]],
 side:[[-.33,.98,2.0],[-.015,-.065,.018]],
 rear:[[-1.48,.99,-1.86],[-.04,-.064,0]],
 fog:[[2.21,.65,-1.30],[.011,-.119,.003]],
 far:[[4.40,1.51,1.88],[.04,-.13,.013]],
};
const waterGeo=new T.PlaneGeometry(58,58,1,1);waterGeo.rotateX(-Math.PI*.5);
const water=new T.Mesh(waterGeo,new T.ShaderMaterial({
 fog:true, uniforms:{...T.UniformsLib.fog,waterLow:{value:new T.Color(0x1e343c)},waterHigh:{value:new T.Color(0x2f4952)}},
 vertexShader:\`
 #include <common>
 #include <fog_pars_vertex>
 varying vec2 w;
 void main(){w=position.xz;vec4 mvPosition=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mvPosition;
 #include <fog_vertex>
 }
 \`,
 fragmentShader:\`
 #include <common>
 #include <fog_pars_fragment>
 uniform vec3 waterLow,waterHigh;
 varying vec2 w;
 void main(){
   float roll=sin(w.y*21.1+w.x*5.9+1.46*sin(w.x*5.6+w.y*3.8));
   float ripple=sin(-18.0*w.y+24.0*w.x+1.3*sin(12.0*w.x+1.8*w.y));
   float drift=sin(w.y*49.0+4.0*w.x+sin(w.x*22.3+w.y*13.4));
   float front=.56+roll*.13+ripple*.057+drift*.043;
   float tint=max(0.,1.-length(w*vec2(.22,.125)))*front;
   float lip=length((w+vec2(-.03,-.012))*vec2(1.0,1.2))-.53;
   lip+=.032*roll+.029*ripple;
   float surf=exp(-157.0*abs(lip))*smoothstep(.34,.85,.24+.42*roll+.37*ripple);
   gl_FragColor=vec4(mix(waterLow,waterHigh,tint)+vec3(.032,.046,.054)*surf,1.);
   #include <tonemapping_fragment>
   #include <colorspace_fragment>
   #include <fog_fragment>
 }
 \`}));
water.position.y=-.427;stage.add(water);
const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.95});
function slabs(pat){
 const [x,z,rx,rz,top,bottom,skew,rot]=pat,P=[],C=[],q=[];
 let n=13;
 for(let j=0;j<3;j++)for(let i=0;i<n;i++){
  const a=i*2*Math.PI/n+rot, rr=.88+.07*Math.sin(2.71*i+9*rot)+.048*Math.sin(4.91*i+.2*rot);
  const yy=.200+(j===2?top:j===1?top-.045-skew*.05:bottom);
  const shrink=j===1?1.04:j===0?1.17:.88;
  q.push([x+Math.cos(a)*rx*rr*shrink+Math.sin(i*6.4+rot)*.043*j,yj(yy,i,j),z+Math.sin(a)*rz*rr*shrink]);
 }
 function yj(y,i,j){return y+(.01+.012*skew)*Math.sin(19*i+rot)+(j===2?skew*.022*Math.sin(i):0);}
 const f=(a,b,c)=>{
  const t=.55+.12*Math.sin(a*8+c*3+rot*6);
  for(const v of [a,b,c]){const d=.79+.29*Math.sin(q[v][0]*43.+q[v][2]*15.);P.push(...q[v]);C.push(.122*t*d,.144*t*d,.147*t*d);}
 };
 // Top up; rings outward.
 const center=q.length;q.push([x,top+.216,z]);
 for(let i=0;i<n;i++) f(center,2*n+(i+1)%n,2*n+i);
 for(let j=0;j<2;j++) for(let i=0;i<n;i++){
  const a=j*n+i,b=j*n+(i+1)%n; f(a,a+n,b); f(b,a+n,b+n);
 }
 const G=new T.BufferGeometry();
 G.setAttribute('position',new T.Float32BufferAttribute(P,3));G.setAttribute('color',new T.Float32BufferAttribute(C,3));G.computeVertexNormals();
 stage.add(new T.Mesh(G,mat));
}
for(const kind of [
 [ -.053,-.015,.68,.67,-.534,-.73,.41,.48],
 [-.125,.214,.38,.287,-.541,-.643,.55,1.57],
 [-.045,-.175,.353,.181,-.505,-.651,.81,2.43],
 [-.39,.02,.35,.31,-.565,-.756,1.25,1.21],
 [ .22,.36,.39,.27,-.541,-.74,.94,2.22],
 [-.20,-.34,.43,.34,-.545,-.84,1.02,.72],
 [ .46,-.18,.28,.30,-.556,-.71,.92,2.35],
 [-.92,.59,.37,.27,-.602,-.83,1.21,.38],
 [ .81,-1.24,.75,.51,-.562,-.86,2.51,1.22],
 [-1.27,-1.4,.98,.48,-.585,-.90,2.03,2.04],
 [-1.62,-3.34,1.3,.67,-.541,-.95,2.11,.89],
 [ .05,-2.07,.54,.41,-.57,-.97,1.21,2.87],
 [-.47,.385,.18,.12,-.59,-.663,.5,.41], [-.26,.49,.17,.124,-.593,-.67,.8,1.2],
 [ .54,.27,.149,.078,-.578,-.733,.43,1.62], [.68,-.39,.19,.121,-.581,-.74,.46,2.3],
 [-.98,-.77,.24,.40,-.59,-.91,.82,3.10], [.44,-.84,.21,.27,-.59,-.88,1.16,1.03]
])slabs(kind);
window.loadShrine=async function(name){
 let loader=new GLTFLoader();if(name==='old')loader.setMeshoptDecoder(MeshoptDecoder);
 const g=await loader.loadAsync('/'+name+'.glb'),o=g.scene;slot[name]=o;
 const b=new T.Box3().setFromObject(o);let calls=0,vert=0,tri=0,material=null; 
 o.traverse(v=>{if(v.isMesh){calls++;vert+=v.geometry.attributes.position.count;tri+=(v.geometry.index?.count??v.geometry.attributes.position.count)/3; 
 material={metal:v.material.metalness,rough:v.material.roughness,emission:v.material.emissive?.toArray(),textures:[v.material.map?.image.width??0,v.material.normalMap?.image.width??0],color:!!v.geometry.attributes.color};}});
 s.add(o);o.visible=false;
 return {bounds:[b.min.toArray(),b.max.toArray()],draw:calls,tris:tri,vertices:vert,material,seat:o.getObjectByName('ShrineSeat')?.position?.toArray()??null};
};
function camera(k){
 const [p,t]=looks[k];cam.position.fromArray(p);cam.lookAt(...t);
}
function visible(n){for(const [key,g] of Object.entries(slot))g.visible=key===n}
window.frame=function(n,k){
 visible(n);stage.visible=k==='fog'||k==='far';camera(k);
 s.background=new T.Color(stage.visible?0x485d64:0x7b898b);s.fog=stage.visible?new T.Fog(0x485d64,1.95,8.1):null;
 hemi.intensity=stage.visible?1.22:1.65;key.intensity=stage.visible?1.78:2.24;fill.intensity=stage.visible?1.49:1.18;
 key.position.set(...(k==='rear'?[-2,4,-3]:stage.visible?[3,3,-1.5]:[3,5,3.5])); 
 r.render(s,cam);return{png:r.domElement.toDataURL().split(',')[1],gl:gl.getError(),calls:r.info.render.calls,tris:r.info.render.triangles};
}
window.compare=function(names,k){
 s.fog=null;s.background=new T.Color(0);stage.visible=false;camera(k);
 const ctx=document.createElement('canvas');ctx.width=W;ctx.height=H;const cx=ctx.getContext('2d',{willReadFrequently:true});
 const per=names.map(n=>{
  visible(n);const saved=[];slot[n].traverse(o=>{if(o.isMesh){saved.push([o,o.material]);o.material=silhouette}});
  r.render(s,cam);cx.drawImage(r.domElement,0,0);const data=cx.getImageData(0,0,W,H).data;
  saved.forEach(([o,m])=>o.material=m); return data;
 });
 let u=0,i=0,old=0,next=0;
 for(let j=0;j<per[0].length;j+=4){const a=per[0][j]>=128,b=per[1][j]>=128;u+=(a||b);i+=(a&&b);old+=a;next+=b;}
 return{sourcePixelArea:old,candidatePixelArea:next,overlapPixels:i,unionPixels:u,iou:i/u};
}
window.seatProof=function(){
 s.updateMatrixWorld(true);const seat=slot.near.getObjectByName('ShrineSeat').position;
 const coords=[];for(const x of [-.083,-.041,0,.041,.083])for(const z of [-.079,-.038,0,.038,.079])coords.push([x,z]);
 return coords.map(([x,z])=>{
  const rc=new T.Raycaster(new T.Vector3(seat.x+x,seat.y+.12,seat.z+z),new T.Vector3(0,-1,0),0,.22);
  const h=rc.intersectObjects(stage.children.filter(o=>o.material===mat),false)[0];
  const underlying=slot.near.getObjectByName('ShrineVisual');
  const original=underlying.material.side; underlying.material.side=T.DoubleSide;
  const fromBelow=new T.Raycaster(new T.Vector3(seat.x+x,seat.y-.08,seat.z+z),new T.Vector3(0,1,0),0,.16);
  const slab=fromBelow.intersectObject(underlying,false)[0];underlying.material.side=original;
  return {offset:[x,z],embedding:h&&slab?h.point.y-slab.point.y:null};
 });
};
window.reliefProof=function(){
 // +Z is the set of raised maritime panels in the fixed source, measure first front-face hit.
 s.updateMatrixWorld(true);
 const key=['old','near','far'];
 return key.map(id=>{
  const m=slot[id].children.find(x=>x.isMesh), old=m.material.side; m.material.side=T.DoubleSide;
  const pts=[];
  for(let iy=0;iy<11;iy++)for(let ix=0;ix<11;ix++){
   const z=(ix-5)*.056,y=(iy-5)*.042-.065;
   const ray=new T.Raycaster(new T.Vector3(1.4,y,z),new T.Vector3(-1,0,0),0,2.5);
   pts.push(ray.intersectObject(m,false)[0]?.point.x??null);
  }
  m.material.side=old;
  return pts;
 });
};
window.renderer=gl.getParameter(gl.RENDERER);window.isGL2=gl instanceof WebGL2RenderingContext;
`,resolveDir:process.env.LS_RUNTIME_ROOT||process.cwd(),sourcefile:'review-Shrine.mjs'},bundle:true,write:false,format:'iife'}).outputFiles[0].text;
const server=http.createServer((q,r)=>{
 if(q.url==='/'){r.setHeader('Content-Type','text/html; charset=utf-8');return r.end('<!doctype html><canvas></canvas><script src="/app.js"></script>');}
 if(q.url==='/app.js'){r.setHeader('Content-Type','text/javascript');return r.end(js);}
 const files={'/old.glb':'original.glb','/near.glb':'model.glb','/far.glb':'model-lod.glb'};
 if(!files[q.url]){r.writeHead(404);return r.end();}
 r.setHeader('Content-Type','model/gltf-binary');fs.createReadStream(files[q.url]).pipe(r);
});
(async()=>{
 await new Promise(fn=>server.listen(0,'127.0.0.1',fn));let b;
 try{
  b=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const pg=await b.newPage({viewport:{width:960,height:720}}),errors=[];
  pg.on('pageerror',e=>errors.push(e.message));pg.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
  await pg.goto('http://127.0.0.1:'+server.address().port); await pg.waitForFunction(()=>typeof window.loadShrine==='function');
  const report={sha256:{original:fingerprint('original.glb'),detail:fingerprint('model.glb'),distance:fingerprint('model-lod.glb')},gl2:await pg.evaluate(()=>window.isGL2),renderer:await pg.evaluate(()=>window.renderer),models:{},comparisons:{},frames:{}};
  assert(report.gl2);
  for(const name of ['old','near','far']){report.models[name]=await pg.evaluate(n=>window.loadShrine(n),name);assert.equal(report.models[name].draw,1);}
  for(const k of ['front','portrait','side','rear','fog','far']){
   for(const n of (['front','side','rear','far'].includes(k)?['old','near','far']:['old','near'])){
    const{png,...stats}=await pg.evaluate(([n,k])=>window.frame(n,k),[n,k]);
    assert.equal(stats.gl,0);assert(stats.calls>0);assert(png.length>6000);
    report.frames[n+'-'+k]=stats;fs.writeFileSync(n+'-'+k+'.png',Buffer.from(png,'base64'));
   }
   report.comparisons[k]={originalVsNear:await pg.evaluate(k=>window.compare(['old','near'],k),k),nearVsFar:await pg.evaluate(k=>window.compare(['near','far'],k),k)};
  }
  report.contextSeat=await pg.evaluate(()=>window.seatProof());
  console.log('support',report.contextSeat.map(a=>a.embedding));
  const relief=await pg.evaluate(()=>window.reliefProof());
  const summarize=(ref,model)=>{
   let edges=0,acc=0,max=0;
   for(let i=0;i<ref.length;i++)if(ref[i]!==null&&model[i]!==null){const error=Math.abs(ref[i]-model[i]);acc+=error*error;max=Math.max(max,error);edges++}
   return {bothHits:edges,depthDeltaRMS:Math.sqrt(acc/edges),depthDeltaMax:max};
  };
  report.relief={originalVsNear:summarize(relief[0],relief[1]),nearVsFar:summarize(relief[1],relief[2])};
  console.log(report.relief);

  assert.deepEqual(errors,[]);report.errors=errors;
  fs.writeFileSync('review-proof.json',JSON.stringify(report,null,2)+'\n');
  for(const [k,{originalVsNear:a,nearVsFar:c}] of Object.entries(report.comparisons))console.log(k,a.iou,c.iou);
 }finally{await b?.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

