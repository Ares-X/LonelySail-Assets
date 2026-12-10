import * as T from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const W=960,H=740,c=document.querySelector('canvas'),r=new T.WebGLRenderer({canvas:c,antialias:true,preserveDrawingBuffer:true});
r.setSize(W,H,false);r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.08;
const s=new T.Scene(),bg=0x778187;s.background=new T.Color(bg);
const h=new T.HemisphereLight(0xd0e5ee,0x5f4838,1.43),k=new T.DirectionalLight(0xffe5bf,2.39),f=new T.DirectionalLight(0x8eb8dc,1.11);
k.position.set(2,4,3);f.position.set(-1,2,-2);s.add(h,k,f);
const env=new RoomEnvironment(),pm=new T.PMREMGenerator(r);s.environment=pm.fromScene(env,.065).texture;env.dispose();pm.dispose();
const cam=new T.PerspectiveCamera(35,W/H,.018,20),gl=r.getContext();
const pix=document.createElement('canvas');pix.width=W;pix.height=H;const ctx=pix.getContext('2d',{willReadFrequently:true});
const assets={},mesh={},cache=new Map();
window.LoneSailCover={readAssetFile:u=>cache.get(u)??null};
const {loadVoyageGLTF,prepareVoyageModels,disposeVoyageObject}=await import('game:asset-gltf.js');
window.openAll=async()=>{
 const resp=await fetch('/model.glb');cache.set('/prepared.glb',Promise.resolve(await resp.blob()));await prepareVoyageModels(['/prepared.glb']);
 let extra;
 [assets.original,assets.opt,assets.lite,extra]=await Promise.all(['/original.glb','/prepared.glb','/small.glb','/model.glb'].map(f=>loadVoyageGLTF(f)));
 for(const [k,v]of Object.entries(assets)){v.scene.traverse(o=>{if(o.isMesh)mesh[k]=o;});s.add(v.scene);}
 let tests=[0,0];const mt=mesh.opt.material.map,ex=extra.scene.getObjectByName(mesh.opt.name)?.material.map;
 if(!ex||ex===mt)throw Error('texture instance independence');
 mt.addEventListener('dispose',()=>tests[0]++);ex.addEventListener('dispose',()=>tests[1]++);
 disposeVoyageObject(extra.scene);if(String(tests)!=='0,1')throw Error('wrong disposal ownership');
 const geom=Object.fromEntries(Object.entries(mesh).map(([k,m])=>{
  const box=new T.Box3().setFromObject(m),maps=[m.material.map,m.material.normalMap,m.material.roughnessMap];
  for(const n of ['position','normal','uv','index']){
   const v=n==='index'?m.geometry.index:m.geometry.attributes[n];
   const ref=n==='index'?mesh.original.geometry.index:mesh.original.geometry.attributes[n];
   if(v.array.length!==ref.array.length||v.array.some((x,j)=>x!==ref.array[j]))throw Error('geometry changed: '+n);
  }
  return[k,{tris:m.geometry.index.count/3,box:[box.min.toArray(),box.max.toArray()],mapSizes:maps.map(x=>[x.image.width,x.image.height]),mapsThenDispose:tests}];
 }));
 return geom;
};
const views={hero:[[1.65,1.40,1.55],[.009,.007,.001]],face:[[1.67,.82,-.055],[.04,-.008,0]],engraving:[[1.18,.17,-.031],[.244,-.151,.024]],back:[[-1.89,-.85,.034],[.02,0,0]],dusk:[[1.57,.78,.94],[.033,-.015,.03]]};
function set(key,look){
 for(const [j,x]of Object.entries(assets))x.scene.visible=j===key;
 const [p,t]=views[look];cam.position.fromArray(p);cam.lookAt(...t);
 h.intensity=look==='dusk'?.72:1.43;k.intensity=look==='dusk'?1.41:2.39;f.intensity=look==='dusk'?1.48:1.11;
}
window.frame=(k,look)=>{
 set(k,look);r.render(s,cam);
 return{png:c.toDataURL('image/png').split(',')[1],gl:gl.getError(),calls:r.info.render.calls,tris:r.info.render.triangles};
};
const coverage=new T.MeshBasicMaterial({color:0xffffff,side:T.DoubleSide,toneMapped:false});
function pixels(){ctx.drawImage(c,0,0);return ctx.getImageData(0,0,W,H).data}
window.diff=(k,look)=>{
 set('original',look);const mat=mesh.original.material;s.background=new T.Color(0);mesh.original.material=coverage;r.render(s,cam);const mask=pixels();mesh.original.material=mat;s.background=new T.Color(bg);
 r.render(s,cam);const old=pixels();set(k,look);r.render(s,cam);const channel=pixels();
 let count=0,tot=0,max=0,over4=0,over12=0,hist=new Uint32Array(256);
 for(let j=0;j<mask.length;j+=4){
  if(mask[j]<251)continue;
  for(let z=0;z<3;z++){const d=Math.abs(old[j+z]-channel[j+z]);hist[d]++;max=Math.max(max,d);tot+=d;count++;if(d>4)over4++;if(d>12)over12++;}
 }
 let p95=0,acc=0;while(acc+hist[p95]<.95*count)acc+=hist[p95++];
 return{pixels:count/3,mae:tot/count,p95,max,channelFractionOver4:over4/count,channelFractionOver12:over12/count};
};
window.gl2=gl instanceof WebGL2RenderingContext;
