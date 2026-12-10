import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
const W=920,H=780;
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true,preserveDrawingBuffer:true});r.setSize(W,H,false);r.toneMapping=T.ACESFilmicToneMapping;
const s=new T.Scene(),cam=new T.PerspectiveCamera(34,W/H,.01,34);
const hemi=new T.HemisphereLight(0xcadce1,0x554f4c,1.39),key=new T.DirectionalLight(0xffead0,2.21),fill=new T.DirectionalLight(0x8cabd0,1.20);
key.position.set(2,4,2);fill.position.set(-3,2,-2);
const bounce=new T.DirectionalLight(0xb5c3cb,.70);bounce.position.set(2,.11,2.4);s.add(hemi,key,fill,bounce);
const stage=new T.Group();s.add(stage);
const water=new T.Mesh(new T.PlaneGeometry(72,72).rotateX(-Math.PI*.5),new T.ShaderMaterial({
 fog:true,uniforms:{...T.UniformsLib.fog},vertexShader:`
 #include <common>
 #include <fog_pars_vertex>
 varying vec2 w;void main(){ w=position.xz;vec4 mvPosition=modelViewMatrix*vec4(position,1.);
 gl_Position=projectionMatrix*mvPosition;
 #include <fog_vertex>
 }
 `,fragmentShader:`
 #include <common>
 #include <fog_pars_fragment>
 varying vec2 w;
 void main(){
  float ripple=.41*sin(30.4*w.y+5.8*w.x+1.73*sin(w.x*6.18+w.y*3.56))+.26*sin(12.5*w.y-24.3*w.x+1.14*sin(6.3*w.x+w.y*11.5))+.19*sin(43.6*w.y+8.6*w.x+.8*cos(w.x*19.2));
  float fx=length(vec2(w.x*.24,w.y*.16));
  float crest=(.5+.5*ripple)*max(.0,1.-fx);
  vec3 c=mix(vec3(.027,.056,.064),vec3(.046,.086,.098),crest);
  float d=length(vec2(w.x*1.0,w.y*1.18))-.58+.049*ripple;
  c+=vec3(.059,.078,.089)*exp(-144.*abs(d))*smoothstep(-.12,.63,ripple);
  gl_FragColor=vec4(c,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
 }
 `}));
water.position.y=-.576;stage.add(water);
const grainCanvas=document.createElement('canvas');grainCanvas.width=256;grainCanvas.height=256;
const grainCtx=grainCanvas.getContext('2d'),grainImage=grainCtx.createImageData(256,256);
for(let i=0;i<256*256;i++){
 const x=i%256,y=Math.floor(i/256);
 const g=120+33*Math.sin(.20*x+.43*y+Math.sin(.057*x-.029*y)*1.66)+25*Math.sin(.49*x-.79*y)+16*Math.sin(.91*x+.58*y+1.2*Math.sin(.32*y+.11*x));
 grainImage.data.set([g,g,g,255],4*i);
}
grainCtx.putImageData(grainImage,0,0);
const grain=new T.CanvasTexture(grainCanvas);grain.wrapS=grain.wrapT=T.RepeatWrapping;
const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.92,bumpMap:grain,bumpScale:.012});
function rock(cx,cz,rx,rz,yup,ylo,phase){
 const P=[],C=[],uv=[],q=[],N=25;
 for(let v=0;v<5;v++)for(let j=0;j<N;j++){
  const a=j*2*Math.PI/N+phase,b=.83+.074*Math.sin(3*a+phase*5.22)+.055*Math.sin(5*a-phase)+.042*Math.sin(8*a+phase);
  const h=b*[1.10,1.14,1.034,.93,.67][v];
  const y=[ylo,yup-.126,yup-.075,yup-.018,yup+.005][v]+.012*Math.sin(7*a+phase)+.007*Math.cos(17*a+phase*.7);
  q.push([cx+Math.cos(a)*rx*h,y,cz+Math.sin(a)*rz*h]);
 }
 const center=q.length;q.push([cx,yup+.012,cz]);
 const f=(u,v,w)=>{
  const k=.61+.025*Math.sin(u*5+v*2+.8*phase);
  for(const n of [u,v,w]){P.push(...q[n]);const B=.84+.16*Math.sin(q[n][0]*19+q[n][2]*28+phase);
   C.push(.123*k*B,.143*k*B,.156*k*B);uv.push(q[n][0]*4+.12*q[n][1],q[n][2]*4.6+2*q[n][1]);}
 };
 for(let j=0;j<N;j++)f(center,4*N+(j+1)%N,4*N+j);
 for(let t=0;t<4;t++)for(let j=0;j<N;j++){
  const a=t*N+j,b=t*N+(j+1)%N;f(a,a+N,b);f(b,a+N,b+N);
 }
 const g=new T.BufferGeometry();
 g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));
 g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.computeVertexNormals();
 stage.add(new T.Mesh(g,mat));
}
// Continuous, low, temporary shoreline only. Never exported or mounted as
// masonry, and does not infer an interior floor in the fragmented native shell.
function coastalShelf(){
 const N=70,Pos=[],Col=[],UV=[],IND=[];
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){
  const x=-1.39+i*.036,z=-1.46+j*.041;
  const a=Math.atan2(z*1.14,x),r=Math.hypot(x/.66,z/.78)+.065*Math.sin(4*a)+.026*Math.sin(11*a);
  const smooth=(lo,hi,k)=>{const x=Math.min(1,Math.max(0,(k-lo)/(hi-lo)));return x*x*(3-2*x);};
  const valley=(.64*Math.sin(17*x-12*z)+.31*Math.cos(32*x+47*z)+.20*Math.sin(55*z+11*x));
  const y=-.462-.223*smooth(.78,1.43,r)+(.007+.012*smooth(.72,1.20,r))*valley;
  const h=.52+.13*Math.sin(31*x+46*z+Math.cos(117*x-77*z))+.052*Math.sin(128*x+177*z)+.055*valley;
  Pos.push(x,y,z);Col.push(.128*h,.144*h,.151*h);UV.push(x*6+1.6*y,z*7+4.2*y);
 }
 for(let j=0;j<N-1;j++)for(let i=0;i<N-1;i++){
  const a=j*N+i,b=a+1,c=a+N,d=c+1;IND.push(a,c,b,b,c,d);
 }
 const g=new T.BufferGeometry();g.setIndex(IND);
 g.setAttribute('position',new T.Float32BufferAttribute(Pos,3));g.setAttribute('color',new T.Float32BufferAttribute(Col,3));g.setAttribute('uv',new T.Float32BufferAttribute(UV,2));g.computeVertexNormals();
 const m=mat.clone();m.bumpScale=.023;
 const ob=new T.Mesh(g,m);ob.name='Temporary native footprint shelf';stage.add(ob);return ob;
}
const fixture=coastalShelf();
// Low parcels of scenery behind the chapel are only depth/scale context.
rock(.96,-.96,.48,.34,-.558,-.87,.74);rock(-1.13,-1.61,.81,.41,-.548,-.88,1.20);
rock(.62,-2.09,.92,.45,-.554,-.84,1.919);
const views={
 neutral:[[1.54,.59,1.63],[.00,-.023,0]],
 close:[[1.47,.10,1.08],[0,.034,.02]],
 back:[[-1.53,.68,-1.66],[0,-.037,0]],
 fog:[[1.88,.47,2.10],[-.003,-.035,0]],
 grain:[[-.30,.242,1.63],[.01,-.048,0]],
 vista:[[3.60,.54,5.11],[-.046,-.09,0]],
 transition:[[4.38,.54,5.38],[-.018,-.09,0]],
 gable:[[2.04,.21,.03],[0,.044,0]],
 long:[[.07,.33,2.13],[0,.026,0]]
};
const gl=r.getContext(),model={},info={};
const cache=new Map();window.LoneSailCover={readAssetFile:x=>cache.get(x)??null};
const {loadVoyageGLTF,prepareVoyageModels,loadVoyageSolid,disposeVoyageObject}=await import('game:asset-gltf.js');
const matte=new T.MeshBasicMaterial({color:0xffffff,toneMapped:false});
const pixels=document.createElement('canvas');pixels.width=W;pixels.height=H;const pc=pixels.getContext('2d',{willReadFrequently:true});
window.boot=async()=>{
 const g=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/original.glb');
 const resp=await fetch('/model.glb');cache.set('/prepared.glb',Promise.resolve(await resp.blob()));
 await prepareVoyageModels(['/prepared.glb']);
 const [detail,far,independent,solid]=await Promise.all([loadVoyageGLTF('/prepared.glb'),loadVoyageGLTF('/model-lod.glb'),loadVoyageGLTF('/model.glb'),loadVoyageSolid('/prepared.glb',()=>3)]);
 model.original=g.scene;model.detail=detail.scene;model.distance=far.scene;
 for(const [q,o]of Object.entries(model)){
  let n=0,tri=0,mesh;const b=new T.Box3().setFromObject(o);
  o.traverse(x=>{if(x.isLight)throw Error('functional light is not permitted');if(!x.isMesh)return;n++;tri+=x.geometry.index.count/3;mesh=x;});
  if(n!==1||mesh.material.transparent||mesh.material.emissive.getHex()!==0)throw Error('expected one opaque and unlit part');
  info[q]={tris:tri,bounds:[b.min.toArray(),b.max.toArray()],seat:o.getObjectByName('GothicChurchSeat')?.position.toArray()??null,
    textures:[mesh.material.map?.image.width??0,mesh.material.normalMap?.image.width??0,mesh.material.roughnessMap?.image.width??0]};
  s.add(o);
 }
 const a=detail.scene.getObjectByName('GothicChurchVisual').material.map,b=independent.scene.getObjectByName('GothicChurchVisual').material.map;
 if(a===b)throw Error('texture scope shared');
 let va=0,vb=0;a.addEventListener('dispose',()=>++va);b.addEventListener('dispose',()=>++vb);
 disposeVoyageObject(independent.scene);
 if(va!==0||vb!==1||a.image.width!==1280)throw Error('dispose invalidated independent texture');
 let min=1,max=0;for(const x of solid.colors){min=Math.min(min,x);max=Math.max(max,x);}
 if(max-min<.10||solid.indices.length!==info.detail.tris*3)throw Error('color fallback');
 return{model:info,independentDisposal:[va,vb],packedColor:[min,max],decoderUsedForCandidate:false};
};
function setup(id,look){
 for(const [k,obj]of Object.entries(model))obj.visible=k===id;
 stage.visible=look==='fog'||look==='vista';s.background=new T.Color(stage.visible?0x495e68:0x7e878b);
 s.fog=stage.visible?new T.Fog(0x495e68,1.55,8.2):null;
 hemi.intensity=stage.visible?.98:1.39;key.intensity=stage.visible?1.48:2.21;fill.intensity=stage.visible?1.5:1.20;
 key.position.set(...(look==='back'?[-2,5,-2]:[2,4,2]));
 const [p,t]=views[look];cam.position.fromArray(p);cam.lookAt(...t);
}
window.frame=(id,look)=>{
 setup(id,look);r.render(s,cam);
 return{png:r.domElement.toDataURL('image/png').split(',')[1],gl:gl.getError(),renderTris:r.info.render.triangles,calls:r.info.render.calls};
};
function measureMask(k,mode){
 setup(k,mode);stage.visible=false;s.background=new T.Color(0);s.fog=null;
 let m;model[k].traverse(o=>{if(o.isMesh)m=o;});
 const orig=m.material;m.material=matte;r.render(s,cam);
 pc.drawImage(r.domElement,0,0);const p=pc.getImageData(0,0,W,H).data;m.material=orig;
 return p;
}
window.silhouette=(a,b,look)=>{
 const p=measureMask(a,look),q=measureMask(b,look);let full=0,inter=0,c0=0,c1=0;
 for(let i=0;i<p.length;i+=4){const u=p[i]>128,v=q[i]>128;full+=u||v;inter+=u&&v;c0+=u;c1+=v;}
 return{both:inter,union:full,sourcePixels:c0,candidatePixels:c1,iou:inter/full};
};
window.seating=()=>{
 s.updateMatrixWorld(true);
 const loc=model.detail.getObjectByName('GothicChurchSeat').position;
 const positions=[[-.22,-.405],[-.22,-.255],[-.22,-.125],[-.22,0],[-.22,.125],[-.22,.255],[-.22,.405],[-.14,-.34],[-.14,.34],[0,-.405],[0,.405],[.14,-.405],[.14,.405],[.22,-.405],[.22,-.34],[.22,-.125],[.22,.125],[.22,.255],[.22,.405],[.265,-.405],[.265,.405]];
 const tiers={};
 for(const tier of ['detail','distance']){
  const slab=model[tier].getObjectByName('GothicChurchVisual');
  const old=slab.material.side;slab.material.side=T.DoubleSide;
  tiers[tier]=positions.map(([x,z])=>{
    const up=new T.Raycaster(new T.Vector3(x,loc.y-.055,z),new T.Vector3(0,1,0),0,.133).intersectObject(slab)[0];
    const down=new T.Raycaster(new T.Vector3(x,loc.y+.15,z),new T.Vector3(0,-1,0),0,.3).intersectObject(fixture)[0];
    return {x,z,nativeFoot:up?.point.y??null,fixture:down?.point.y??null,embedding:up&&down?down.point.y-up.point.y:null};
  });
  slab.material.side=old;
 }
 return tiers;
};
window.isWebGL2=gl instanceof WebGL2RenderingContext;
