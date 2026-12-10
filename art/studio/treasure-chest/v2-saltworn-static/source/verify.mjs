// Usage: CHROMIUM_PATH=/tmp/chromium node verify.mjs <v1.glb> <near.glb> <far.glb> <results> <pinned-game>
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import http from 'node:http';
import {build} from 'esbuild';
import {chromium} from 'playwright-core';
const [source,near,far,out,game]=process.argv.slice(2);
assert(game&&out);
const local=dirname(fileURLToPath(import.meta.url)),deps=resolve(dirname(createRequire(import.meta.url).resolve('three')),'../..');
const files={'/source.glb':readFileSync(source),'/model.glb':readFileSync(near),'/lod-2.glb':readFileSync(far)};
const pins={'src/render/scene/asset-gltf.js':'55b0405ac894000d7d2028a34a343263dee15496','src/render/scene/gltf-resource.js':'13674d85070ce2608188063747acdd3cd4f36418','src/startup/cover-state.js':'c2a0b5b78bb675f6cb639e98bedab07a63b545e3'};
for(const [p,want]of Object.entries(pins)){
 const a=readFileSync(resolve(game,p));assert.equal(createHash('sha1').update('blob '+a.length+'\0').update(a).digest('hex'),want,p);
}
assert.equal(createHash('sha256').update(files['/source.glb']).digest('hex'),'7b245f2896d61262487ce9bb23b07c0dfad89057384fe25694ad2e631f485b2b');
const inspect={};
for(const [url,b]of Object.entries(files)){
 const g=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));
 const prim=g.meshes[0].primitives[0];
 assert(g.meshes.length===1&&g.meshes[0].primitives.length===1);
 assert(g.buffers.length===1&&!g.buffers[0].uri&&!g.extensionsRequired?.length);
 assert(!g.skins?.length&&!g.animations?.length,'static candidate must not have a placeholder clip');
 assert(g.images.length===3&&g.images.every(i=>i.bufferView!==undefined&&!i.uri));
 inspect[url]={sha256:createHash('sha256').update(b).digest('hex'),bytes:b.length,triangles:g.accessors[prim.indices].count/3,vertices:g.accessors[prim.attributes.POSITION].count,skinCount:0,animationCount:0};
}
const src=`
import * as T from 'three';
import {loadVoyageGLTF,disposeVoyageObject} from ${JSON.stringify(resolve(game,'src/render/scene/asset-gltf.js'))};
const canvas=document.querySelector('canvas'),w=864,h=576;
const r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,preserveDrawingBuffer:true});
r.setSize(w,h);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;r.setClearColor(0x000000,0);
const scene=new T.Scene(),key=new T.DirectionalLight(0xfff0da,2.4);
key.position.set(-2.3,3.5,2.6);scene.add(key,key.target);
scene.add(new T.HemisphereLight(0xd8edf7,0x4d4d44,2.0));
const fill=new T.DirectionalLight(0xa2cad6,.67);fill.position.set(3,1,-1.7);scene.add(fill);
key.shadow.mapSize.set(1024,1024);
Object.assign(key.shadow.camera,{left:-2,right:2,top:2,bottom:-2,near:.1,far:13}); key.shadow.camera.updateProjectionMatrix();
key.shadow.bias=-.00018;key.shadow.normalBias=.003;
const floor=new T.Mesh(new T.PlaneGeometry(5,5),new T.MeshStandardMaterial({color:0x6a7978,roughness:.95}));
floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;floor.position.y=-.007;scene.add(floor);
const camera=new T.OrthographicCamera(-.85,.85,.567,-.567,.02,20);
const cameras={front:[.0,1.05,3],quarter:[1.6,1.35,2.3],rear:[1.6,1.20,-2.25],end:[3.0,.77,0],top:[.005,3,.005]};
function snap(object,view='quarter',ground=false){
 const half=view==='top'?.94:.82;
 Object.assign(camera,{left:-half,right:half,top:half*h/w,bottom:-half*h/w});
 camera.position.fromArray(cameras[view]);camera.lookAt(0,.29,0);camera.updateProjectionMatrix();
 floor.visible=ground;key.castShadow=ground;r.shadowMap.needsUpdate=true;
 scene.add(object);r.render(scene,camera);scene.remove(object);
 const gl=r.getContext(),pix=new Uint8Array(w*h*4);
 gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pix);
 return {img:canvas.toDataURL('image/png').split(',')[1],pix,triangles:r.info.render.triangles,calls:r.info.render.calls,error:gl.getError()};
}
function compare(a,b){
 let inter=0,union=0,visible=0,colDelta=0,lumaOff=0,darkV1=0,darkV2=0,minX=w,minY=h,maxX=-1,maxY=-1;
 for(let i=0;i<a.length;i+=4){
  const on=a[i+3]>127,now=b[i+3]>127;
  if(on||now){
   union++;
   const p=i/4,x=p%w,y=Math.floor(p/w);minX=Math.min(x,minX);maxX=Math.max(x,maxX);minY=Math.min(y,minY);maxY=Math.max(y,maxY);
  }
  if(on&&now){
   inter++;
   if(a[i+3]>248&&b[i+3]>248){
    visible++;
    const luma=(x,i)=>.2126*x[i]+.7152*x[i+1]+.0722*x[i+2];
    colDelta+=(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]))/3;
    lumaOff+=luma(b,i)-luma(a,i);
    darkV1+=luma(a,i)<50;darkV2+=luma(b,i)<50;
   }
  }
 }
 return {iou:inter/Math.max(1,union),rgbaMargin:Math.min(minX,minY,w-1-maxX,h-1-maxY),meanChDelta:colDelta/visible,lumaDelta:lumaOff/visible,darkPixelFractionV1:darkV1/visible,darkPixelFractionV2:darkV2/visible};
}
window.run=async()=>{
 const o=await loadVoyageGLTF('/source.glb'),n=await loadVoyageGLTF('/model.glb'),f=await loadVoyageGLTF('/lod-2.glb');
 o.scene.rotation.y=-Math.PI/2;o.scene.position.y=.3173251450061798;o.scene.updateMatrixWorld(true);
 const aabb={};for(const [name,asset]of [['source',o],['near',n],['far',f]]){
  const b=new T.Box3().setFromObject(asset.scene,true);aabb[name]=[...b.min.toArray(),...b.max.toArray()];
 }
 const images={},vs={};let gl=0;
 for(const name of Object.keys(cameras)){
  const [a,b,c]=[o,n,f].map(x=>snap(x.scene,name));
  vs[name]={near:compare(a.pix,b.pix),far:compare(a.pix,c.pix),renderTriangles:[a.triangles,b.triangles,c.triangles],calls:[a.calls,b.calls,c.calls]};
  gl+=a.error+b.error+c.error;
  if(['quarter','front','rear'].includes(name)){
   images['source-'+name]=a.img;images['near-'+name]=b.img;images['far-'+name]=c.img;
  }
 }
 n.scene.traverse(x=>{if(x.isMesh)x.castShadow=true;});
 const hero=snap(n.scene,'quarter',true);images.hero=hero.img;gl+=hero.error;
 const skin=[];n.scene.traverse(x=>{if(x.isMesh)skin.push(x);});
 let geo=0,mat=0,tex=0;skin[0].geometry.addEventListener('dispose',()=>geo++);skin[0].material.addEventListener('dispose',()=>mat++);
 for(const t of new Set(Object.values(skin[0].material).filter(x=>x?.isTexture)))t.addEventListener('dispose',()=>tex++);
 disposeVoyageObject(o.scene);disposeVoyageObject(n.scene);disposeVoyageObject(f.scene);
 return {gl,views:vs,aabb,release:{geo,mat,tex},images};
};
`;
const js=(await build({stdin:{contents:src,resolveDir:local},bundle:true,write:false,format:'iife',nodePaths:[deps]})).outputFiles[0].text;
const server=http.createServer((q,r)=>{
 if(q.url==='/'){r.setHeader('Content-Type','text/html; charset=utf-8');return r.end('<canvas></canvas><script>window.LoneSailCover={readAssetFile:()=>null};</script><script src="/qa.js"></script>');}
 if(q.url==='/qa.js'){r.setHeader('Content-Type','application/javascript; charset=utf-8');return r.end(js);}
 if(files[q.url]){r.setHeader('Content-Type','model/gltf-binary');return r.end(files[q.url]);}
 r.statusCode=404;r.end();
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));mkdirSync(out,{recursive:true});
let browser;
try{
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:864,height:576}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));await page.goto('http://127.0.0.1:'+server.address().port);
 const r=await page.evaluate(()=>window.run());
 for(const [n,p]of Object.entries(r.images))writeFileSync(resolve(out,n+'.png'),Buffer.from(p,'base64'));delete r.images;
 writeFileSync(resolve(out,'verify.json'),JSON.stringify({...r,errors,glb:inspect},null,2)+'\n');console.log(JSON.stringify({...r,glb:inspect},null,2));
 assert.deepEqual(errors,[]);assert.equal(r.gl,0);assert.deepEqual(r.release,{geo:1,mat:1,tex:3});
 for(const v of Object.values(r.views)){
  assert.deepEqual(v.calls,[1,1,1]);assert(v.near.iou>.983&&v.far.iou>.965&&v.near.rgbaMargin>=12&&v.far.rgbaMargin>=12,JSON.stringify(v));
  assert(v.near.meanChDelta<25&&Math.abs(v.near.lumaDelta)<18,JSON.stringify(v.near));
 }
 for(const k of ['near','far']){
  const delta=r.aabb.source.map((x,i)=>Math.abs(x-r.aabb[k][i]));assert(Math.max(...delta)<.012,JSON.stringify(delta));
  assert(Math.abs(r.aabb[k][1])<.006);
 }
 assert(inspect['/model.glb'].triangles<=28500&&inspect['/lod-2.glb'].triangles<=8500);
 assert(inspect['/model.glb'].bytes<6000000&&inspect['/lod-2.glb'].bytes<2400000);
}finally{await browser?.close();await new Promise(r=>server.close(r));}

