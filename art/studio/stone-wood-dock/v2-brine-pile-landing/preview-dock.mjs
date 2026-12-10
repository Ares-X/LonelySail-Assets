import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
const W=920,H=780;
const r=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true,preserveDrawingBuffer:true});r.setSize(W,H,false);r.toneMapping=T.ACESFilmicToneMapping;
const s=new T.Scene(),cam=new T.PerspectiveCamera(34,W/H,.01,34);
const hemi=new T.HemisphereLight(0xcadce1,0x554f4c,1.39),key=new T.DirectionalLight(0xffead0,2.21),fill=new T.DirectionalLight(0x8cabd0,1.20);
key.position.set(2,4,2);fill.position.set(-3,2,-2);
s.add(hemi,key,fill);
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
water.position.y=-.085;stage.add(water);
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
// Test only: low tide at the L landing plus an irregular rock-backed shore at +X.
function shelf(){
 const table=Array.from({length:92},(_,i)=>-1.22+i*.031).filter(x=>x<.413||x>.516).concat([.414,.430,.442,.449,.452,.455,.457,.460,.462,.465,.472,.482,.497,.514]).sort((a,b)=>a-b);
 const X=table.length,Z=68,P=[],C=[],U=[],I=[];
 for(let j=0;j<Z;j++)for(let i=0;i<X;i++){
  const x=table[i],z=-.97+j*.031;
  const shelfEdge=.4542+.00135*Math.sin(37*z)+.00095*Math.cos(29*z+1.15);
  const r=Math.max(0,Math.min(1,(x-shelfEdge)/.0061));
  const land=r*r*(3-2*r);
  const low=-.1281+.0017*Math.sin(24*x+18*z)+.0013*Math.cos(43*x-28*z);
  const h=low+land*(.1706+.0035*Math.sin(24*x-7*z)+.012*Math.max(0,Math.min(1,(x-.68)/.45)));
  const v=.48+.071*Math.sin(x*51+z*79)+.08*Math.cos(153*x-94*z)+.073*Math.sin(h*312+x*9.2+z*10.3);
  P.push(x,h,z);C.push(.139*v,.153*v,.156*v);U.push(x*4.4+2.25*h,z*4.7+3.81*h);
 }
 for(let j=0;j<Z-1;j++)for(let i=0;i<X-1;i++){const a=j*X+i,b=a+1,c=a+X,d=c+1;I.push(a,c,b,b,c,d)}
 const g=new T.BufferGeometry();g.setIndex(I);g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));g.setAttribute('uv',new T.Float32BufferAttribute(U,2));g.computeVertexNormals();
 const o=new T.Mesh(g,mat);o.name='Temporary test shore and seabed';stage.add(o);return o;
}
const ground=shelf();
const footGroups=[[-.443,-.275],[-.046,-.273],[-.042,.009],[-.439,.011],[.420,.014],[.421,.258],[-.040,.260],[-.446,.266]];
const views={
 neutral:[[1.10,.83,1.16],[-.005,-.035,0]],
 close:[[.61,.58,.85],[-.025,-.008,0]],
 reverse:[[-1.02,.78,-1.19],[-.028,-.022,0]],
 top:[[.010,1.88,.001],[-.008,0,.005]],
 fog:[[.96,.41,1.43],[.027,-.036,.013]],
 entry:[[.82,.19,.54],[.29,.033,.123]],
 detail:[[.55,.32,.62],[.12,-.042,.099]],
 seam:[[.298,.376,.174],[.102,.037,.174]]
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
 const [detail,independent,solid]=await Promise.all([loadVoyageGLTF('/prepared.glb'),loadVoyageGLTF('/model.glb'),loadVoyageSolid('/prepared.glb',()=>3)]);
 model.original=g.scene;model.detail=detail.scene;
 for(const [q,o]of Object.entries(model)){
  let n=0,tri=0,mesh;const b=new T.Box3().setFromObject(o);
  o.traverse(x=>{if(x.isLight)throw Error('functional light is not permitted');if(!x.isMesh)return;n++;tri+=x.geometry.index.count/3;mesh=x;});
  if(n!==1||mesh.material.transparent||mesh.material.emissive.getHex()!==0)throw Error('expected one opaque and unlit part');
  info[q]={tris:tri,bounds:[b.min.toArray(),b.max.toArray()],seat:o.getObjectByName('StoneWoodDockShoreEntry')?.position.toArray()??null,
    textures:[mesh.material.map.image.width,mesh.material.normalMap?.image.width??0,mesh.material.roughnessMap?.image.width??0]};
  s.add(o);
 }
 const a=detail.scene.getObjectByName('StoneWoodDockVisual').material.map,b=independent.scene.getObjectByName('StoneWoodDockVisual').material.map;
 if(a===b)throw Error('texture scope shared');
 let va=0,vb=0;a.addEventListener('dispose',()=>++va);b.addEventListener('dispose',()=>++vb);
 disposeVoyageObject(independent.scene);
 if(va!==0||vb!==1||a.image.width!==2048)throw Error('dispose invalidated independent texture');
 let min=1,max=0;for(const x of solid.colors){min=Math.min(min,x);max=Math.max(max,x);}
 if(max-min<.10||solid.indices.length!==info.detail.tris*3)throw Error('color fallback');
 return{model:info,independentDisposal:[va,vb],packedColor:[min,max],decoderUsedForCandidate:false};
};
function setup(id,look){
 for(const [k,obj]of Object.entries(model))obj.visible=k===id;
 stage.visible=look==='fog'||look==='entry';s.background=new T.Color(stage.visible?0x526870:0x7c8284);
 s.fog=stage.visible?new T.Fog(0x526870,.89,6.0):null;
 hemi.intensity=stage.visible?.98:1.39;key.intensity=stage.visible?1.48:2.21;fill.intensity=stage.visible?1.5:1.20;
 key.position.set(...(look==='reverse'?[-2,5,-2]:[2,4,2]));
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
 const slab=model.detail.getObjectByName('StoneWoodDockVisual');
 const old=slab.material.side;slab.material.side=T.DoubleSide;
 const results=[];
 for(const [i,p]of footGroups.entries()){
  for(const [dx,dz]of [[0,0],[-.011,-.009],[-.009,.010],[.011,-.010],[.010,.011]]){
   const [x,z]=[p[0]+dx,p[1]+dz];
   const up=new T.Raycaster(new T.Vector3(x,-.193,z),new T.Vector3(0,1,0),0,.098).intersectObject(slab)[0];
   const down=new T.Raycaster(new T.Vector3(x,.21,z),new T.Vector3(0,-1,0),0,.40).intersectObject(ground)[0];
   results.push({post:i+1,x,z,footY:up?.point.y??null,shoreY:down?.point.y??null,embeddedBy:up&&down?down.point.y-up.point.y:null});
  }
 }
 const join=[];
 for(const z of [.063,.090,.113,.135,.16,.18,.21]){
  const q=[];
  for(const x of [.449,.453,.457,.461,.465,.469,.472,.477,.481,.489,.497,.512]){
   const ray=new T.Raycaster(new T.Vector3(x,.21,z),new T.Vector3(0,-1,0),0,.4);
   const timber=ray.intersectObject(slab)[0],shore=ray.intersectObject(ground)[0];
   const y=[timber?.point.y??-1,shore?.point.y??-1];
   q.push({x,deck:timber?.point.y??null,shore:shore?.point.y??null,upper:Math.max(...y)});
  }
  join.push({z,samples:q});
 }
 slab.material.side=old;return{underfoot:results,join};
};
window.isWebGL2=gl instanceof WebGL2RenderingContext;
