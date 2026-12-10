import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {bindCompass} from 'local:motion';
const canvas=document.querySelector('canvas'),W=920,H=740;
const r=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});r.setSize(W,H,false);
r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.08;
const s=new T.Scene(),cam=new T.PerspectiveCamera(35,W/H,.01,80),top=new T.OrthographicCamera(-.564*W/H,.564*W/H,.564,-.564,.01,80);
const gl=r.getContext(),h=new T.HemisphereLight(0xc4ddea,0x665542,1.31),k=new T.DirectionalLight(0xffe6bd,2.4),f=new T.DirectionalLight(0x89a9cc,1.22);
k.position.set(1.9,3.6,3.0);f.position.set(-4.1,2.1,-2.0);s.add(h,k,f);
const env=new RoomEnvironment(),pm=new T.PMREMGenerator(r);s.environment=pm.fromScene(env,.055).texture;s.environmentIntensity=.53;
env.dispose();pm.dispose();
const wood=document.createElement('canvas');wood.width=512;wood.height=512;
const wc=wood.getContext('2d'),px=wc.createImageData(512,512);
for(let j=0;j<512;j++)for(let i=0;i<512;i++){
 const g=(Math.sin(j*.210+i*.025+.47*Math.sin(.028*i))+Math.sin(j*.321-i*.014)+.43*Math.sin(j*.451+i*.009));
 const p=(j+49)%128,seam=p<2?-.46:p>124?-.16:0,wear=(.57+.43*Math.sin(.043*i+.017*j))*(.64+.36*Math.sin(.081*j-.013*i));
 const b=.71+g*.044+wear*.37+seam;px.data.set([74*b,55*b,40*b,255],4*(j*512+i));
}
wc.putImageData(px,0,0);
const tex=new T.CanvasTexture(wood);tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(7,10);tex.colorSpace=T.SRGBColorSpace;
const bench=new T.Mesh(new T.PlaneGeometry(12,12),new T.MeshStandardMaterial({map:tex,roughness:.9}));bench.rotation.x=-Math.PI*.5;bench.position.y=-.4145;s.add(bench);
const pixC=document.createElement('canvas');pixC.width=W;pixC.height=H;const pix=pixC.getContext('2d',{willReadFrequently:true});
const cache=new Map();window.LoneSailCover={readAssetFile:p=>cache.get(p)??null};
const {loadVoyageGLTF,prepareVoyageModels,disposeVoyageObject}=await import('game:asset-gltf.js');
let old,root,control,bowl,glass,dial;
window.boot=async()=>{
 old=(await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/original.glb')).scene;s.add(old);
 const raw=await fetch('/model.glb');cache.set('/ready.glb',Promise.resolve(await raw.blob()));await prepareVoyageModels(['/ready.glb']);
 const [a,b]=await Promise.all([loadVoyageGLTF('/ready.glb'),loadVoyageGLTF('/model.glb')]);root=a.scene;s.add(root);
 control=bindCompass(root);bowl=root.getObjectByName('CompassBowl');glass=root.getObjectByName('CompassLens');dial=root.getObjectByName('CompassDial');
 const m1=bowl.material.map,m2=b.scene.getObjectByName('CompassBowl').material.map;
 const disposals=[0,0];m1.addEventListener('dispose',()=>disposals[0]++);m2.addEventListener('dispose',()=>disposals[1]++);
 if(m1===m2)throw Error('independent load failed');disposeVoyageObject(b.scene);
 if(String(disposals)!=='0,1'||m1.image.width!==1024)throw Error('independent disposal failed');
 const obj=g=>{const a=new T.Box3().setFromObject(g);let meshes=0,tris=0;
  g.traverse(v=>{if(v.isMesh){meshes++;tris+=v.geometry.index.count/3}});return{meshes,tris,bounds:[a.min.toArray(),a.max.toArray()]};};
 return{old:obj(old),detail:obj(root),disposals,opacity:glass.material.opacity,lensBlend:glass.material.transparent,decoderUsedByGame:false,maps:[m1.image.width,m1.image.height,dial.material.map.image.width,dial.material.map.image.height]};
};
function place(look,key){
 old.visible=key==='old';root.visible=!old.visible;bench.visible=look==='cabin';
 s.background=new T.Color(bench.visible?0x332a23:0x687a81);h.intensity=bench.visible?.73:1.31;k.intensity=bench.visible?2.1:2.4;f.intensity=bench.visible?.66:1.18;
 k.color.set(bench.visible?0xffd19b:0xffe6bd);
 if(look==='top'){
  top.position.set(.018,1.53,0);top.up.set(0,0,-1);top.lookAt(.018,-.337,0);return top;
 }
 cam.up.set(0,1,0);
 cam.position.set(...(look==='cabin'?[1.08,.68,1.50]:look==='rear'?[-1.45,.78,-1.49]:[1.59,.84,1.73]));
 cam.lookAt(.007,-.046,0);return cam;
}
window.frame=(who,look,angle)=>{
 control.setBearingDeg(angle);r.render(s,place(look,who));
 const result={png:canvas.toDataURL().split(',')[1],gl:gl.getError(),tris:r.info.render.triangles,calls:r.info.render.calls};
 if(who==='new'&&look==='top'){
  pix.drawImage(canvas,0,0);const a=pix.getImageData(0,0,W,H).data;
  let samples=0,x=0,y=0;
  for(let j=-144;j<=144;j++)for(let i=-144;i<=144;i++){
   if(Math.hypot(i,j)<29||Math.hypot(i,j)>142)continue;
   const q=4*((H/2+j)*W+W/2+i),R=a[q],G=a[q+1],B=a[q+2];
   if(R>106&&R>1.45*G&&R>1.49*B){samples++;x+=i;y+=j;}
  }
  const t=angle*Math.PI/180,length=Math.hypot(x,y);
  result.readback={samples,cosine:length>0?(Math.sin(t)*x-Math.cos(t)*y)/length:null};
 }
 return result;
};
window.mechanics=()=>{
 old.visible=false;root.visible=true;root.updateMatrixWorld(true);
 const n=control.needle,pos=n.geometry.attributes.position,o=n.position.clone(),lid=root.getObjectByName('CompassLid'),originalLid=lid.matrixWorld.clone();
 let low=Infinity,high=-Infinity,rad=0,at=0;
 for(let i=0;i<pos.count;i++){
  if(pos.getZ(i)<pos.getZ(at))at=i;
  low=Math.min(low,pos.getY(i)+o.y);high=Math.max(high,pos.getY(i)+o.y);
  rad=Math.max(rad,Math.hypot(pos.getX(i),pos.getZ(i)));
 }
 const tip=new T.Vector3().fromBufferAttribute(pos,at),ray=new T.Raycaster(),side=bowl.material.side;
 const d=new T.Vector3(),a=new T.Vector3(),dist=-tip.z;
 let minR=Infinity,err=0,drift=0;
 bowl.material.side=T.DoubleSide;
 for(let i=0;i<=720;i++){
  const angle=i*.5,v=angle*Math.PI/180;control.setBearingDeg(angle);root.updateMatrixWorld(true);
  const x=n.localToWorld(tip.clone());root.worldToLocal(x);x.sub(o);
  err=Math.max(err,Math.hypot(x.x-dist*Math.sin(v),x.z+dist*Math.cos(v)));
  drift=Math.max(drift,n.position.distanceTo(o),...lid.matrixWorld.elements.map((x,i)=>Math.abs(x-originalLid.elements[i])));
  for(const Y of [low,(low+high)*.5,high]){
   d.set(Math.sin(v),0,-Math.cos(v));a.set(o.x+.038*d.x,Y,o.z+.038*d.z);ray.set(a,d);ray.near=0;ray.far=.45;
   const hit=ray.intersectObject(bowl)[0];
   if(!hit)throw Error('radial missing at '+angle+'° / '+Y);
   minR=Math.min(minR,hit.distance+.038-rad);
  }
 }
 bowl.material.side=side;
 control.setBearingDeg(359);const w=control.easeToDeg(1,.06);control.setBearingDeg(1);const z=control.easeToDeg(359,.06);
 control.setBearingDeg(270);const normal=root.worldToLocal(n.localToWorld(tip.clone()));
 root.position.set(4,1,-8);root.rotation.set(.21,-1.33,.19);root.scale.setScalar(2.4);root.updateMatrixWorld(true);
 const rePositioned=root.worldToLocal(n.localToWorld(tip.clone()));
 return{samples:721,radialRays:2163,maxTipError:err,staticDrift:drift,mountedLocalError:rePositioned.distanceTo(normal),
 radialClearance:minR,glassClearance:glass.geometry.attributes.position.getY(0)-high,dialClearance:low-dial.geometry.attributes.position.getY(0),wrap:[w,z]};
};
window.webgl=gl instanceof WebGL2RenderingContext;

