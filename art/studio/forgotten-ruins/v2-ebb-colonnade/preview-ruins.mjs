import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
const W=920,H=780;
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true,preserveDrawingBuffer:true});r.setSize(W,H,false);r.toneMapping=T.ACESFilmicToneMapping;
const s=new T.Scene(),cam=new T.PerspectiveCamera(34,W/H,.01,34);
const hemi=new T.HemisphereLight(0xcadce1,0x554f4c,1.39),key=new T.DirectionalLight(0xffead0,2.21),fill=new T.DirectionalLight(0x8cabd0,1.20);
key.position.set(2,4,2);fill.position.set(-3,2,-2);
const bounce=new T.DirectionalLight(0xb7c2c8,.73);bounce.position.set(2,.55,3);s.add(hemi,key,fill,bounce);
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
  float d=length(vec2(w.x*1.0,w.y*1.18))-.66+.035*ripple;
  c+=vec3(.059,.078,.089)*exp(-144.*abs(d))*smoothstep(-.12,.63,ripple);
  gl_FragColor=vec4(c,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
 }
 `}));
water.position.y=-.239;stage.add(water);
const grainCanvas=document.createElement('canvas');grainCanvas.width=256;grainCanvas.height=256;
const grainCtx=grainCanvas.getContext('2d'),grainImage=grainCtx.createImageData(256,256);
for(let i=0;i<256*256;i++){
 const x=i%256,y=Math.floor(i/256);
 const g=120+33*Math.sin(.20*x+.43*y+Math.sin(.057*x-.029*y)*1.66)+25*Math.sin(.49*x-.79*y)+16*Math.sin(.91*x+.58*y+1.2*Math.sin(.32*y+.11*x));
 grainImage.data.set([g,g,g,255],4*i);
}
grainCtx.putImageData(grainImage,0,0);
const grain=new T.CanvasTexture(grainCanvas);grain.wrapS=grain.wrapT=T.RepeatWrapping;
const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.92,bumpMap:grain,bumpScale:.028});
function rock(cx,cz,rx,rz,yup,ylo,phase){
 const P=[],C=[],uv=[],q=[],N=47;
 for(let v=0;v<5;v++)for(let j=0;j<N;j++){
  const a=j*2*Math.PI/N+phase,b=.83+.074*Math.sin(3*a+phase*5.22)+.055*Math.sin(5*a-phase)+.046*Math.sin(8*a+phase)+.025*Math.sin(17*a+.7*phase);
  const h=b*[1.10,1.14,1.034,.93,.67][v];
  const y=[ylo,yup-.126,yup-.075,yup-.018,yup+.005][v]+.012*Math.sin(7*a+phase)+.007*Math.cos(17*a+phase*.7)+.003*Math.cos(28*a+v*1.21);
  q.push([cx+Math.cos(a)*rx*h,y,cz+Math.sin(a)*rz*h]);
 }
 const center=q.length;q.push([cx,yup+.012,cz]);
 const f=(u,v,w)=>{
  const k=.61+.035*Math.sin(u*5+v*2+.8*phase);
  for(const n of [u,v,w]){P.push(...q[n]);const B=.84+.09*Math.sin(q[n][0]*19+q[n][2]*28+phase)+.12*Math.sin(q[n][1]*348+2.6*Math.sin(q[n][0]*12+q[n][2]*15));
   C.push(.095*k*B,.112*k*B,.115*k*B);uv.push(q[n][0]*6+.8*q[n][1],q[n][2]*5.1+4*q[n][1]);}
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
// Scene-only terrain under the native crop, not embedded in either GLB.
for(const v of [
 [-.135,-.081,.48,.34,-.200,-.351,.62],
 [-.32,-.21,.39,.34,-.174,-.303,1.02],
 [.09,-.08,.27,.24,-.213,-.329,2.30],
 [.09,.303,.36,.17,-.231,-.343,1.72],
 [-.39,.31,.20,.14,-.222,-.356,2.246],
 [.51,-.15,.15,.31,-.232,-.350,2.77],
 [.34,.43,.17,.071,-.248,-.359,2.94],
 [-.50,-.25,.28,.23,-.232,-.344,1.0],
 [-.78,-.62,.27,.33,-.215,-.460,2.42],
 [.94,-.73,.38,.40,-.232,-.440,.89],
 [-1.28,-1.50,.70,.41,-.228,-.521,.45],
 [.81,-1.69,.85,.54,-.190,-.460,2.49]
])rock(...v);
const blend=(lo,hi,x)=>{const a=Math.min(1,Math.max(0,(x-lo)/(hi-lo)));return a*a*(3-2*a);};
const height=(x,z)=>{
 const broad=-.188-.068*blend(.55,1.0,Math.hypot((x+.060)/1.0,z/.67))-.029*blend(.11,.30,x)+.0046*Math.exp(-((x-.199)*(x-.199)+(z-.10)*(z-.10))/.0012);
 const hill=(cx,cz,a,b,p,w,phase)=>{
  const r=Math.hypot((x-cx)/a,(z-cz)/b);
  const theta=Math.atan2(z-cz,x-cx);
  const wavy=r+.053*Math.sin(3*theta+phase)+.037*Math.sin(5*theta+.77*phase)+.011*Math.sin(11*theta+phase);
  return -.285+(p+.285)*(1-blend(w,1.14,wavy));
 };
 const raw=Math.max(broad,
  hill(-.81,-.045,.38,.59,.227,.72,.59),
  hill(-1.08,-.208,.56,.61,.251,.38,1.16),
  hill(-.70,-.35,.28,.26,.203,.67,3.48),
  hill(-.69,.225,.25,.25,.211,.65,.67),
  hill(-.53,.395,.29,.21,.037,.43,4.62),
  hill(-.25,.514,.32,.175,.078,.50,3.14),
  hill(.034,.592,.173,.222,.262,.56,4.28),
  hill(-.066,-.59,.258,.218,.252,.60,3.12),
  hill(-.25,-.52,.317,.25,.120,.48,.91));
 const scale=.006+.012*blend(-.205,-.02,raw);
 return raw+scale*(.63*Math.sin(x*42+z*22+.5*Math.cos(79*x-43*z))+.31*Math.cos(x*76-z*51)+.22*Math.sin(149*z+99*x));
};
function shelf(){
 const P=[], C=[], U=[], I=[], NX=111,NZ=83;
 for(let j=0;j<NZ;j++)for(let i=0;i<NX;i++){
  const xi=-1.83+i*.025+ .004*Math.sin(7*i+j*3),zi=-1.06+j*.025+.004*Math.cos(5*j+i*2.1);
  const h=height(xi,zi);
  const salt=blend(-.05,.16,h),band=Math.sin(h*160+5.4*Math.sin(xi*7+zi*11));
  const depth=Math.hypot((xi+.42)*4.01,zi*1.11);
  const v=.50+.10*Math.sin(xi*44-zi*38)+.06*Math.sin(156*xi+191*zi)+.17*band+.19*salt;
  P.push(xi,h,zi);
  C.push(.132*v,.141*v,.147*v);U.push(xi*4.2+.95*h,zi*4.4+3.5*h);
 }
 for(let j=0;j<NZ-1;j++)for(let i=0;i<NX-1;i++){
  const a=j*NX+i,b=a+1,c=a+NX,d=c+1;
  if((i+j)&1)I.push(a,c,b,b,c,d);else I.push(a,c,d,a,d,b);
 }
 const g=new T.BufferGeometry();g.setIndex(I);g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));g.setAttribute('uv',new T.Float32BufferAttribute(U,2));g.computeVertexNormals();
 const m=mat.clone();m.side=T.DoubleSide;
 const o=new T.Mesh(g,m);o.name='Temporary connected headland only';stage.add(o);return o;
}
const mountMarkers=[shelf()];
const views={
 neutral:[[1.29,.83,1.69],[.00,-.01,0]],
 close:[[.32,.68,1.54],[.02,.043,.04]],
 back:[[-1.29,.64,-1.74],[0,-.018,0]],
 fog:[[2.31,.74,1.12],[-.026,-.017,0]],
 grain:[[.88,.58,.99],[.07,-.018,.016]],
 mount:[[1.60,1.22,1.08],[-.067,-.029,0]],
 vista:[[3.67,.89,4.93],[-.058,-.075,0]]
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
  info[q]={tris:tri,bounds:[b.min.toArray(),b.max.toArray()],seat:o.getObjectByName('ForgottenRuinsSeat')?.position.toArray()??null,
    textures:[mesh.material.map.image.width,mesh.material.normalMap?.image.width??0,mesh.material.roughnessMap?.image.width??0]};
  s.add(o);
 }
 const a=detail.scene.getObjectByName('ForgottenRuinsVisual').material.map,b=independent.scene.getObjectByName('ForgottenRuinsVisual').material.map;
 if(a===b)throw Error('texture scope shared');
 let va=0,vb=0;a.addEventListener('dispose',()=>++va);b.addEventListener('dispose',()=>++vb);
 disposeVoyageObject(independent.scene);
 if(va!==0||vb!==1||a.image.width!==1536)throw Error('dispose invalidated independent texture');
 let min=1,max=0;for(const x of solid.colors){min=Math.min(min,x);max=Math.max(max,x);}
 if(max-min<.10||solid.indices.length!==info.detail.tris*3)throw Error('color fallback');
 return{model:info,independentDisposal:[va,vb],packedColor:[min,max],decoderUsedForCandidate:false};
};
function setup(id,look){
 for(const [k,obj]of Object.entries(model))obj.visible=k===id;
 stage.visible=look==='fog'||look==='vista'||look==='mount';s.background=new T.Color(stage.visible?0x526369:0x747e7f);
 s.fog=stage.visible?new T.Fog(0x526369,1.69,8.9):null;
 hemi.intensity=stage.visible?1.16:1.39;key.intensity=stage.visible?1.67:2.21;fill.intensity=stage.visible?1.47:1.20;
 key.position.set(...(look==='back'?[-2,5,-2]:[2.4,4.6,2.75]));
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
 const n=model.detail.getObjectByName('ForgottenRuinsSeat').position,slab=model.detail.getObjectByName('ForgottenRuinsVisual');
 const old=slab.material.side;slab.material.side=T.DoubleSide;
 const results=[];
 for(const x of [-.20,-.10,0,.10,.20])for(const z of [-.20,-.10,0,.10,.20]){
  const up=new T.Raycaster(new T.Vector3(x,n.y-.061,z),new T.Vector3(0,1,0),0,.13).intersectObject(slab)[0];
  const down=new T.Raycaster(new T.Vector3(x,n.y+.138,z),new T.Vector3(0,-1,0),0,.27).intersectObjects(stage.children.filter(x=>x.material===mat||mountMarkers.includes(x)))[0];
  results.push({x,z,embedding:up&&down?down.point.y-up.point.y:null});
 }
 slab.material.side=old;return results;
};
window.embedding=()=>{
 s.updateMatrixWorld(true);
 const mesh=model.detail.getObjectByName('ForgottenRuinsVisual'),old=mesh.material.side;
 mesh.material.side=T.DoubleSide;
 const v=new T.Vector3(),P=mesh.geometry.attributes.position,t=mesh.geometry.index;
 const specs=[[0,-.4899292,-1],[2,-.39489746,-1],[2,.39477539,1]];
 const counts=specs.map(([ax,pl,sign])=>{
  let n=0,cover=0,totalArea=0,coveredArea=0;
  for(let k=0;k<t.count;k+=3){
   const A=v.fromBufferAttribute(P,t.getX(k)).clone(),B=v.fromBufferAttribute(P,t.getX(k+1)).clone(),C=v.fromBufferAttribute(P,t.getX(k+2)).clone();
   if([A,B,C].some(x=>Math.abs(x.getComponent(ax)-pl)>.021||x.y<-.18))continue;
   const normal=B.clone().sub(A).cross(C.clone().sub(A));const area=normal.length()/2;
   if(area<1e-8||normal.getComponent(ax)*sign/(2*area)<.65)continue;
   const q=A.clone().add(B).add(C).multiplyScalar(1/3);
   const origin=q.clone().setComponent(ax,q.getComponent(ax)+sign*2.6);
   const dir=new T.Vector3().setComponent(ax,-sign);
   const r=new T.Raycaster(origin,dir,0,2.592).intersectObjects(mountMarkers)[0];
   ++n;totalArea+=area;if(r){++cover;coveredArea+=area;}
  }
  return {axis:ax,plane:pl,faceSamples:n,axisOrthogonalOnly:true,covered:cover,physicalProjectedCutCoverage:coveredArea/totalArea};
 });
 const clearance=[];
 for(const x of [.14,.17,.20,.23])for(const z of [-.19,-.10,0,.10]){
  const ray=new T.Raycaster(new T.Vector3(x,.3,z),new T.Vector3(0,-1,0),0,.57);
  const primary=ray.intersectObject(mesh)[0];
  const bed=ray.intersectObjects(stage.children.filter(k=>k.isMesh&&k!==water))[0];
  clearance.push({x,z,primaryY:primary?.point.y??null,shoreY:bed?.point.y??null,
   clear:(!bed||primary?.point.y>bed.point.y+.004)});
 }
 mesh.material.side=old;
 return {counts,clearance};
};
window.isWebGL2=gl instanceof WebGL2RenderingContext;
