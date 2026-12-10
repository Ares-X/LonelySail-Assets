import * as T from 'three';
import {loadVoyageGLTF,disposeVoyageObject} from './game/src/render/scene/asset-gltf.js';
import {createStarterSloopLook} from './baseline-look.mjs';
const [oa,na,n2]=await Promise.all(['/baseline.glb','/version.glb','/version.glb'].map(u=>loadVoyageGLTF(u)));
const old=createStarterSloopLook(oa),fresh=createStarterSloopLook(na),other=createStarterSloopLook(n2);
function must(q,k){if(!q)throw Error(k);}
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true,preserveDrawingBuffer:true});
r.setSize(900,660);r.setClearColor('#182630',1);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.15;
const sc=new T.Scene(), light=new T.DirectionalLight('#fff2db',2.8), fill=new T.DirectionalLight('#c7e8fa',1.78), amb=new T.HemisphereLight('#f4faff','#614a34',2.10);
light.position.set(-.4,.6,-.15);fill.position.set(.58,.24,-.35);sc.add(light,fill,amb);
const camera=new T.OrthographicCamera(-.1,.1,.07,-.07,.009,4);
const cams={
  face:{cam:[-.6,.061,-.239],look:[0,.061,-.239],h:.42},
  star:{cam:[.61,.064,-.247],look:[0,.064,-.247],h:.42},
  p0:{cam:[-.17,.154,.165],look:[-.024,.042,-.204],h:.232},
  p1:{cam:[-.15,-.004,.13],look:[-.038,-.022,-.22],h:.156},
  p2:{cam:[.14,.198,.18],look:[-.017,.138,-.207],h:.134},
  p3:{cam:[-.169,.088,-.51],look:[-.029,.145,-.192],h:.130},
};
function weights(o,k){
 for(const m of o.cloth){
  m.morphTargetInfluences[m.morphTargetDictionary.WindPort]=Math.max(0,k);
  m.morphTargetInfluences[m.morphTargetDictionary.WindStarboard]=Math.max(0,-k);
 }
 o.root.updateMatrixWorld(true);
}
const gl=r.getContext();must(gl.getParameter(gl.VERSION).includes('WebGL 2'),'WebGL2');
const ray=new T.Raycaster(),spots=[[-.358,.047],[-.286,.194],[-.089,-.105]];
const mRay=new T.MeshBasicMaterial({side:T.DoubleSide});
function holes(o,k){
 weights(o,k);
 const set=[];
 for(const [z,y]of spots)for(const side of [-1,1]){
  ray.set(new T.Vector3(.28*side,y,z),new T.Vector3(-side,0,0));ray.far=.56;
  let n=0;
  for(const m of o.cloth){let old=m.material;m.material=mRay;n+=ray.intersectObject(m,false).length;m.material=old;}
  set.push(n);
 }
 return set;
}
const holeCases=[];
for(let i=-20;i<=20;i++)for(const [n,o]of [['old',old],['bound',fresh]]){
 const actual=holes(o,i/20);
 must(actual.every(x=>x===0),'tear blocked '+n+' '+i+' '+actual.join(','));
 holeCases.push({variant:n,weight:i/20,totalHits:actual.reduce((a,b)=>a+b,0)});
}
function img(o,k,cam){
 const a=cams[cam],h=a.h*.5;
 camera.left=-h*900/660;camera.right=h*900/660;camera.top=h;camera.bottom=-h;camera.position.fromArray(a.cam);camera.lookAt(...a.look);camera.updateProjectionMatrix();
 weights(o,k);sc.add(o.root);r.render(sc,camera);sc.remove(o.root);
 const info={...r.info.render},err=gl.getError();must(err===0,'render GL='+err);
 return {url:r.domElement.toDataURL('image/png'),info,err};
}
const inventory=[];
for(const o of [old,fresh,other])inventory.push(o.cloth.map(m=>({supported:Array.from(m.morphTargetInfluences),roles:Object.keys(m.morphTargetDictionary),triangles:m.geometry.index.count/3})));
weights(other,0);weights(fresh,.3);must(other.cloth.every(m=>m.morphTargetInfluences.every(w=>w===0)),'independent model influences');
const c=new AbortController();c.abort();let abort=false;try{await loadVoyageGLTF('/version.glb',c.signal);}catch(e){abort=e.name==='AbortError';}
must(abort,'early abort');
disposeVoyageObject(n2.scene);other.dispose();
must(Math.abs(fresh.setAcrossWind(9,.1))>0,'bound model runtime');
fresh.setPaint({sail:'#a89179'});fresh.setPaint();
window.vTest={completed:false,releasedIndependent:true,aborted:abort,renderer:gl.getParameter(gl.VERSION),holeCases,inventory,images:{}};
for(const cam of Object.keys(cams))for(const wt of [-1,0,1])for(const [k,o]of [['before',old],['after',fresh]]){
 const label=k+'-'+cam+'-'+(wt===0?'rest':wt>0?'port':'star');
 window.vTest.images[label]=img(o,wt,cam);
}
old.dispose();fresh.dispose();disposeVoyageObject(oa.scene);disposeVoyageObject(na.scene);gl.getExtension('WEBGL_lose_context');r.dispose();
window.vTest.completed=true;
