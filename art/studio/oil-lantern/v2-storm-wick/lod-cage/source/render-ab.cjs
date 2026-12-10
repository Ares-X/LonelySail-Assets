const {createRequire}=require('node:module'),F=require('node:fs'),H=require('node:http'),P=require('node:path'),A=require('node:assert/strict');
const crc=require('node:crypto').createHash;
const {locateRuntime,browserOptions}=require('./runtime-config.cjs');
const {root:W,require:req}=locateRuntime(__dirname),es=req('esbuild'),{chromium}=req('playwright-core');
const [fullGLB,lodGLB,outputDirectory,runtimeModule]=process.argv.slice(2);
if (!fullGLB||!lodGLB||!outputDirectory) throw Error('Usage: node render-ab.cjs <exact-full.glb> <lod.glb> <output-dir> [original-oil-lantern-runtime.mjs]');
const D=P.resolve(outputDirectory),exact=P.resolve(fullGLB),lod=P.resolve(lodGLB);
const controller=runtimeModule?P.resolve(runtimeModule):P.join(P.dirname(exact),'source/oil-lantern-runtime.mjs');
F.mkdirSync(D,{recursive:true});
const hash=x=>crc('sha256').update(F.readFileSync(x)).digest('hex');
A.equal(hash(exact),'828eae517336a201a79fd06bc52ef4354c6b921ad6da7c95803bc02e21919d08');
const runtimeBytes=F.readFileSync(controller);
A.equal(crc('sha1').update('blob '+runtimeBytes.length+'\0').update(runtimeBytes).digest('hex'),
 '6d26ffbf5136a09901a475e429fc047bf0e96b54','controller must be original #453');
const runtime=runtimeBytes.toString('utf8');
const body=`
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
`+runtime+`
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setSize(768,624);r.setClearColor(0,0);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1;
const s=new T.Scene(),cam=new T.PerspectiveCamera(36,768/624,.025,40),ambient=new T.HemisphereLight(0xcddbe7,0x5d5250,1.8),
 key=new T.DirectionalLight(0xffead6,2.45),fill=new T.DirectionalLight(0xb3cdff,1.25);
key.position.set(-3,6,5);fill.position.set(3,2,-2);s.add(ambient,key,fill);
const a=await new GLTFLoader().loadAsync('/full.glb'),b=await new GLTFLoader().loadAsync('/lod.glb');
const models=[a.scene,b.scene];
const stats=(o)=>{const bounds=new T.Box3().setFromObject(o,true),sub={},point=[];
 let triangles=0;
 o.traverse(n=>{if(n.isMesh){const tt=(n.geometry.index?.count??n.geometry.attributes.position.count)/3;triangles+=tt;
 sub[n.name]=[tt,n.material.name,n.material.emissive.toArray(),n.material.opacity,n.parent.name]};
 if(n.isPointLight)point.push(n.name);});
 return {bounds:[bounds.min.toArray(),bounds.max.toArray()],triangles,sub,points:point};
};
const arrivals=()=>models.map(o=>{
 const m=o.getObjectByName('LanternHousing'),old=m.material.side;m.material.side=T.DoubleSide;
 const results=[];const E=new T.Vector3(),W=new T.Vector3(),test=new T.Raycaster();
 o.updateMatrixWorld(true);
 for(const y of [-.163,-.149])for(let x=0;x<36;x++){
  E.set(0,y,0);W.set(Math.cos(x*2*Math.PI/36),0,Math.sin(x*2*Math.PI/36));test.set(E,W);
  const hits=test.intersectObject(m,false).filter(h=>h.distance>.114&&h.distance<.207);
  if(!hits.length)throw Error('missing imported collar contact '+y+' '+x);
  results.push(hits[0].distance);
 }
 m.material.side=old;return results;
});
const imported=models.map(stats),contacts=arrivals();
s.add(...models);const control=models.map(m=>attachOilLantern(m,{pointLight:false}));
const reporter=()=>control.map(q=>q.report());
const before=reporter();control[1].setPower(1,6.1);const single=reporter();control[1].setPower(0,6.1);const again=reporter();
window.qa={info:{imported,contacts,before,single,again,webgl2:r.getContext() instanceof WebGL2RenderingContext,three:T.REVISION},
 frame([i, angle, far, night, power]){
 for(let k=0;k<models.length;k++)models[k].visible=k===i;
 const rr=far?11.35:2.62;
 cam.position.set(rr*Math.sin(angle),rr*.228,rr*Math.cos(angle));cam.lookAt(0,-.017,0);
 ambient.color.set(night?'#9cacbc':'#cddbe7');ambient.intensity=night?.82:1.8;key.color.set(night?'#acbaca':'#ffead6');key.intensity=night?.64:2.45;fill.intensity=night?.46:1.25;
 control[i].setPower(power,6.1);r.render(s,cam);
 return {baseline:i,dim:[angle,far,night,power],state:control[i].report(),triangles:r.info.render.triangles,draws:r.info.render.calls,
  error:r.getContext().getError(),png:r.domElement.toDataURL('image/png').split(',')[1]};
 }};
`;
const js=es.buildSync({stdin:{contents:body,resolveDir:W},bundle:true,write:false,format:'esm'}).outputFiles[0].text;
const srv=H.createServer((q,r)=>{
 if(q.url==='/'){r.setHeader('Content-Type','text/html');return r.end('<!doctype html><meta charset=utf-8><link rel=icon href=data:,><canvas></canvas><script type=module src=/ab.js></script>');}
 if(q.url==='/ab.js'){r.setHeader('Content-Type','application/javascript');return r.end(js);}
 const f={'/full.glb':exact,'/lod.glb':lod}[q.url];if(!f){r.writeHead(404);return r.end();}
 r.writeHead(200,{'Content-Type':'model/gltf-binary','Content-Length':F.statSync(f).size});F.createReadStream(f).pipe(r);
});
(async()=>{
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));let b;
 try{
  b=await chromium.launch(browserOptions());
  const tab=await b.newPage({viewport:{width:770,height:630}}),errors=[];
  tab.on('pageerror',e=>{errors.push(e.message);console.error(e.message);});
  tab.on('console',e=>{if(e.type()==='error')errors.push(e.text());});
  await tab.goto('http://127.0.0.1:'+srv.address().port+'/');await tab.waitForFunction(()=>window.qa!==undefined);
  const o=await tab.evaluate(()=>qa.info);A.equal(o.three,'187');A(o.webgl2);
  A.deepEqual(o.imported[0].bounds,o.imported[1].bounds);
  A(o.imported.every(q=>q.sub.LanternFlame[3]===0&&q.sub.LanternFlame[4]==='WickAnchor'&&q.points.length===0));
  A.deepEqual(o.contacts[0].length,72);A.deepEqual(o.contacts[1].length,72);
  const errorCollar=Math.max(...o.contacts[0].map((p,i)=>Math.abs(o.contacts[1][i]-p)));A(errorCollar<1e-8);
  A.deepEqual(o.before,o.again);A.deepEqual(o.before[0],o.single[0]);A(o.single[1].flameVisible===true&&o.single[1].lights===0);
  const cases={'day-near':[.67,false,false,0],'day-far':[.67,true,false,0],'day-rear-far':[2.91,true,false,0],
   'night-near-off':[.67,false,true,0],'night-near-on':[.67,false,true,1],
   'night-far-off':[.67,true,true,0],'night-far-on':[.67,true,true,1],
   'night-far-reset':[.67,true,true,0]};
  const rows={};
  for(const [tag,args] of Object.entries(cases)){
    const both=[];
    for(let i=0;i<2;i++){
      const row=await tab.evaluate(x=>qa.frame(x),[i,...args]);A.equal(row.error,0);A.equal(row.state.lights,0);
      const file=tag+(i?'--lod':'--full')+'.png';const data=Buffer.from(row.png,'base64');
      F.writeFileSync(P.join(D,file),data);
      delete row.png;both.push({...row,file,sha:crc('sha256').update(data).digest('hex')});
    }rows[tag]=both;
  }
  A.deepEqual(rows['night-far-off'].map(x=>x.sha),rows['night-far-reset'].map(x=>x.sha));
  A.deepEqual(errors,[]);
  F.writeFileSync(P.join(D,'browser-proof.json'),JSON.stringify({fixture:'real standalone GLTFLoader/WebGL2/software, no gameplay/FPS claim',sha:[hash(exact),hash(lod)],browser:b.version(),maxCollarRadiusDeltaM:errorCollar,deviceLightBudget:0,imports:o.imported,state:{original:o.before,lodOnlyLit:o.single,reset:o.again},shots:rows,errors},null,2)+'\n');
  console.log(JSON.stringify({trianglesOff:rows['night-far-off'].map(x=>x.triangles),trianglesOn:rows['night-far-on'].map(x=>x.triangles),callsOff:rows['night-far-off'].map(x=>x.draws),callsOn:rows['night-far-on'].map(x=>x.draws),maxCollarRadiusDeltaM:errorCollar,exactOffRestore:true,browser:b.version()},null,2));
 }finally{await b?.close();srv.close();}
})().catch(e=>{console.error(e);srv.close();process.exitCode=1});
