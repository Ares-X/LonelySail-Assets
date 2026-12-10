import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {bindForeEnsign,FORE_ENSIGN_LIMITS} from './fore-ensign.mjs';
const W=1000,H=760;
const renderer=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true,preserveDrawingBuffer:true});
renderer.setSize(W,H,false);renderer.toneMapping=T.ACESFilmicToneMapping;
const gl=renderer.getContext(),s=new T.Scene(),cam=new T.PerspectiveCamera(33,W/H,.01,24);
const hemi=new T.HemisphereLight(0xd5e1e6,0x594f4b,1.68),key=new T.DirectionalLight(0xffead1,2.12),fill=new T.DirectionalLight(0xa8c5dc,1.1);
key.position.set(-2.8,4.1,3.1);fill.position.set(1.8,3,-3.6);s.add(hemi,key,fill);
const sea=new T.Mesh(new T.PlaneGeometry(48,48).rotateX(-Math.PI/2),new T.ShaderMaterial({
 fog:true,uniforms:{...T.UniformsLib.fog},vertexShader:`
 #include <common>
 #include <fog_pars_vertex>
 varying vec2 pos;void main(){pos=position.xz;vec4 mvPosition=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mvPosition;
 #include <fog_vertex>
 }`,fragmentShader:`
 #include <common>
 #include <fog_pars_fragment>
 varying vec2 pos;void main(){
 float u=.4*sin(8.5*pos.x+21.*pos.y)+.24*sin(30.*pos.x-34.*pos.y)+.17*sin(77.*pos.y+3.*sin(5.*pos.x));
 float h=.5+.5*u;
 vec3 c=mix(vec3(.016,.033,.041),vec3(.055,.083,.091),h);
 gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 #include <fog_fragment>
 }`}));
sea.position.y=-.404;s.add(sea);
const C={
 broad:[[.24,.18,1.74],[0,-.01,0]],
 reverse:[[-.33,.25,-1.67],[0,-.005,0]],
 quarter:[[1.29,.53,1.31],[0,.0,0]],
 dusk:[[.43,.22,1.97],[0,-.034,0]],
 hoist:[[.35,.41,.54],[.169,.312,-.026]],
 hoistBack:[[.26,.316,-.44],[.171,.315,-.025]]
};
const stage={};
const cache=new Map();window.LoneSailCover={readAssetFile:f=>cache.get(f)||null};
const {loadVoyageGLTF,prepareVoyageModels,disposeVoyageObject}=await import('game:asset-gltf.js');
let ctl;
function bootInfo(o){
 let meshes=0,tris=0;const node=new T.Box3().setFromObject(o);
 o.traverse(x=>{if(!x.isMesh)return;meshes++;tris+=x.geometry.index.count/3;});
 return {meshes,triangles:tris,bounds:[node.min.toArray(),node.max.toArray()]};
}
window.boot=async()=>{
 const original=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/original.glb');
 const resp=await fetch('/model.glb');cache.set('/prepared.glb',Promise.resolve(await resp.blob()));
 await prepareVoyageModels(['/prepared.glb']);
 const d=await loadVoyageGLTF('/prepared.glb'),independent=await loadVoyageGLTF('/model.glb');
 stage.original=original.scene;stage.detail=d.scene;s.add(stage.original,stage.detail);
 ctl=bindForeEnsign(stage.detail);const solid=stage.detail.getObjectByName('TwoMastStaticBody');
 const other=independent.scene.getObjectByName('ForeEnsignCloth');const mat=ctl.mesh.material,boat=solid.material;
 if(mat===boat||mat.map===other.material.map)throw Error('lack of scoped ownership');
 let va=0,vb=0;mat.map.addEventListener('dispose',()=>++va);other.material.map.addEventListener('dispose',()=>++vb);
 disposeVoyageObject(independent.scene);if(va||vb!==1)throw Error('independent texture disposal invalid');
 const result={original:bootInfo(stage.original),detail:bootInfo(stage.detail),canEditDyeIndependently:true,
  textureOwnership:[va,vb],pivot:ctl.frame.position.toArray(),withoutCandidateDecoder:true};
 const col=boat.color.clone();ctl.setDye(.50,.78,1.0);
 if(!boat.color.equals(col)||ctl.mesh.material.color.r!==.5)throw Error('flag dye leaked to hull');
 ctl.setDye(1,1,1);
 return result;
};
function setup(which,view){
 for(const [k,ob]of Object.entries(stage))ob.visible=k===which;
 sea.visible=view==='dusk';s.background=new T.Color(sea.visible?0x53636d:0x818889);
 s.fog=sea.visible?new T.Fog(0x53636d,1.55,6.7):null;
 key.intensity=sea.visible?1.67:2.12;fill.intensity=sea.visible?1.50:1.10;
 const [p,t]=C[view];cam.position.fromArray(p);cam.lookAt(...t);
}
window.frame=(which,view,state)=>{
 setup(which,view);
 ctl.frameStep(state||{});
 renderer.render(s,cam);return{png:renderer.domElement.toDataURL('image/png').split(',')[1],gl:gl.getError(),calls:renderer.info.render.calls,triangles:renderer.info.render.triangles};
};
const pc=document.createElement('canvas');pc.width=W;pc.height=H;const cx=pc.getContext('2d',{willReadFrequently:true});
const opaque=new T.MeshBasicMaterial({color:0xffffff,toneMapped:false,side:T.FrontSide});
function mask(k,mode){
 setup(k,mode);sea.visible=false;s.fog=null;s.background=new T.Color(0);ctl.restore();
 const mats=[];stage[k].traverse(o=>{if(o.isMesh){mats.push([o,o.material]);o.material=opaque;}});
 renderer.render(s,cam);cx.drawImage(renderer.domElement,0,0);const p=cx.getImageData(0,0,W,H).data;
 for(const [o,m]of mats)o.material=m;
 return p;
}
window.silhouette=mode=>{
 const p=mask('original',mode),q=mask('detail',mode);let I=0,U=0,P=0,Q=0;
 for(let i=0;i<p.length;i+=4){const a=p[i]>128,b=q[i]>128;I+=a&&b;U+=a||b;P+=a;Q+=b;}
 return{intersection:I,union:U,originalPixels:P,candidatePixels:Q,iou:I/U};
};
let motionSampleArchive;
window.motion=()=>{
 const g=ctl.mesh.geometry,orig=g.attributes.position.array.slice(),n0=g.attributes.normal.array.slice();
 const hull=stage.detail.getObjectByName('TwoMastStaticBody'),h=hull.geometry.attributes.position.array.slice();
 const pivot=ctl.frame.position.clone();let pinned=0,moved=0,maxDisplacement=0,minNormal=1,maxNormal=1;
 let x0=-100,x1=100,z0=-100,z1=100;
 const states=[];
 for(const x of [-8,0,6])for(const z of [-22,-12,0,12,22])for(const t of [0,.23,.52,.94,1.44,1.91,3.20])states.push({x,z,t});
 const archive=new Float32Array((states.length+1)*orig.length);archive.set(orig,0);let si=1;
 for(const ww of states){
  ctl.frameStep(ww);archive.set(g.attributes.position.array,(si++)*orig.length);
  for(let i=0;i<orig.length;i+=3){
   const d=Math.hypot(g.attributes.position.array[i]-orig[i],g.attributes.position.array[i+1]-orig[i+1],g.attributes.position.array[i+2]-orig[i+2]);
   if(d>1e-8)moved++;
   if(orig[i]+pivot.x<=FORE_ENSIGN_LIMITS.lockedShipX){
    pinned++;if(d!==0)throw Error('luff moved');
    for(let j=0;j<3;j++)if(n0[i+j]!==g.attributes.normal.array[i+j])throw Error('luff normal changed');
   }
   const n=Math.hypot(...g.attributes.normal.array.slice(i,i+3));minNormal=Math.min(minNormal,n);maxNormal=Math.max(maxNormal,n);
   x0=Math.max(x0,g.attributes.position.array[i]+pivot.x);x1=Math.min(x1,g.attributes.position.array[i]+pivot.x);
   z0=Math.max(z0,g.attributes.position.array[i+2]+pivot.z);z1=Math.min(z1,g.attributes.position.array[i+2]+pivot.z);
   maxDisplacement=Math.max(maxDisplacement,d);
  }
 }
 ctl.frameStep({x:6,z:17,t:.82});const stateA=g.attributes.position.array.slice();
 ctl.frameStep({x:2,z:-11,t:1.17});ctl.frameStep({x:6,z:17,t:.82});
 if(stateA.some((x,i)=>x!==g.attributes.position.array[i]))throw Error('same time and input got different cloth');
 ctl.frameStep({x:0,z:0,t:90});
 if(orig.some((x,i)=>x!==g.attributes.position.array[i])||n0.some((x,i)=>x!==g.attributes.normal.array[i]))throw Error('zero wind differs');
 if(h.some((x,i)=>x!==hull.geometry.attributes.position.array[i])||!ctl.frame.position.equals(pivot))throw Error('ownership drift');
 motionSampleArchive=archive;return {states:states.length,pinnedChecks:pinned,movedChecks:moved,maxDisplacement,normalRange:[minNormal,maxNormal],
  fixedPivot:pivot.toArray(),calmRestoresBytes:true,sameTimeAndWindDeterministic:true,noHullMovement:true,restorableMaterial:true,rangeX:[x1,x0],rangeZ:[z1,z0]};
};
window.motionArchive=()=>{
 if(!motionSampleArchive)throw Error('Motion archive not produced');
 const v=new Uint8Array(motionSampleArchive.buffer);let b='';
 for(let i=0;i<v.length;i+=16384)b+=String.fromCharCode(...v.slice(i,i+16384));
 return btoa(b);
};
window.isWebGL2=gl instanceof WebGL2RenderingContext;
