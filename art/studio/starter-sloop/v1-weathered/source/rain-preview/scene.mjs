/* Standalone starter boat illustration; no game code or third-party scenery. */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

const { Vector3, Color, Mesh, MeshStandardMaterial, ShaderMaterial } = THREE;
const W = 1536, H = 918, look = new Vector3(-.86, 2.28, -1.37);
const eye = new Vector3(9.85, 1.72, -6.35);
const camera = new THREE.PerspectiveCamera(40, W/H, .08, 980);
camera.position.copy(eye);
camera.lookAt(look);
const draw = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
draw.setSize(W,H); draw.outputColorSpace=THREE.SRGBColorSpace;
draw.toneMapping=THREE.ACESFilmicToneMapping; draw.toneMappingExposure=1.02;
document.body.append(draw.domElement);
const scene = new THREE.Scene();
const haze = new Color('#64858c');
scene.fog = new THREE.FogExp2(haze, .0096);
scene.add(new THREE.HemisphereLight('#becee3','#746450',2.6));
function sun(p, color, power) {
  const l=new THREE.DirectionalLight(color,power);l.position.set(...p);scene.add(l);
}
sun([2.5,6,4], '#f9ebd2', 2.15);
sun([-8,2,-4], '#92b3d4', .7);

const noise = `
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fBm(vec2 p){float v=0.,a=.51;mat2 g=mat2(.80,-.60,.60,.80);
for(int j=0;j<5;j++){v+=a*n(p);p=2.09*g*p+7.16;a*=.51;} return v;}
`;
const skyRGB = `
vec3 sky(vec3 d,float richness){
float dawn=exp(-2.35*pow(length((d-vec3(-.75,.055,.54))*vec3(1.15,.6,1.15)),2.));
float ground=exp(-34.*abs(d.y-.010));
vec3 rgb=mix(vec3(.116,.193,.211),vec3(.021,.049,.079),smoothstep(-.02,.52,d.y));
rgb+=vec3(.125,.118,.080)*ground*(.26+.74*dawn);
vec2 dome=d.xz/(.115+max(d.y,-.055));dome=vec2(.65*dome.x,1.15*dome.y);
float a=fBm(dome*2.8+vec2(-2.4,31.)),b=fBm(dome*6.8+vec2(1.,2.));
float deck=smoothstep(.28,.74,a*.87+b*.13);
float low=exp(-max(d.y,0.)*6.6);
rgb=mix(rgb,rgb*.52,deck*(.83-.45*low)*richness);
float rim=smoothstep(.43,.70,a)-smoothstep(.51,.74,a);
rgb+=vec3(.091,.107,.112)*rim*dawn*(.76-.38*low)*richness;
return rgb;
}`;
const skyMesh=new Mesh(new THREE.SphereGeometry(530,40,22),new ShaderMaterial({
  side:THREE.BackSide,depthWrite:false,
  vertexShader:'varying vec3 D; void main(){D=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec3 D;${noise}${skyRGB}
    void main(){vec3 d=normalize(D);gl_FragColor=vec4(sky(d,1.),1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
}));
skyMesh.position.copy(eye);skyMesh.renderOrder=-20;scene.add(skyMesh);

const waves=`
vec3 sWave(vec2 p,vec2 d,float k,float a,float phase){float t=dot(p,d)*k+phase;float x=k*a*cos(t);return vec3(a*sin(t),x*d.x,x*d.y);}
vec3 wave(vec2 p) {
return sWave(p,vec2(.894,.448),1.07,.057,1.8)+sWave(p,vec2(-.524,.851),1.65,.036,2.4)
+sWave(p,vec2(.31,-.951),2.85,.021,.7)+sWave(p,vec2(.994,-.11),4.31,.012,3.1)
+sWave(p,vec2(-.746,-.666),6.41,.006,3.9);
}
`;
const seaGeom=new THREE.PlaneGeometry(305,305,270,270);seaGeom.rotateX(-Math.PI/2);
const sea = new Mesh(seaGeom,new ShaderMaterial({
  uniforms:{haze:{value:haze},beacon:{value:new Vector3(-61,15,11)}},
  vertexShader:`varying vec3 P;${waves} void main(){
    P=(modelMatrix*vec4(position,1.)).xyz;
    P.y=wave(P.xz).x;
    gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
  }`,
  fragmentShader:`varying vec3 P;uniform vec3 haze,beacon;${noise}${skyRGB}${waves}
  void main(){
   vec2 p=P.xz;vec3 toCam=cameraPosition-P; float dist=length(toCam);
   vec3 v=toCam/dist;
   vec3 w=wave(p);
   vec2 trench=vec2(.44*p.x+1.2*p.y,.89*p.x-.6*p.y);
   float chop=1.-smoothstep(24.,70.,dist);
   vec3 waves2=sWave(p,vec2(.83,-.558),10.78,.00425,4.)+sWave(p,vec2(.47,.883),12.51,.0022,.5)+
     sWave(p,vec2(.948,.318),17.56,.00175,3.26);
   float grainA=n(trench*12.4),grainB=n(trench*12.4+vec2(.22,-.11));
   vec3 N=normalize(vec3(-w.y+(-waves2.y+(grainB-grainA)*.27)*chop,1.,-w.z-waves2.z*chop));
   vec3 bounce=reflect(-v,N);bounce.y=max(0.,bounce.y);
   float f=.042+.58*pow(1.-clamp(dot(v,N),0.,1.),4.);
   vec3 deep=vec3(.012,.049,.060)*(1.+(n(p*.83)-.5)*.95);
   vec3 rgb=mix(deep,sky(bounce,.50)*.95,f);
   float white=smoothstep(.938,1.,dot(bounce,normalize(vec3(-.63,.26,.77))));
   float caps=smoothstep(.090,.119,w.x)*smoothstep(.50,.75,fBm(p*3.2))*(1.-smoothstep(18.,44.,dist));
   rgb+=vec3(.095,.119,.117)*white*.84;
   rgb+=vec3(.24,.31,.31)*caps*.57;
   // Distorted tidal wrack around the lower hull, not an animated propulsion wake.
   float s=sqrt(pow(p.x/1.18,2.)+pow((p.y+.01)/3.33,2.))+(fBm(p*3.3)-.5)*.3;
   float foam=(1.-smoothstep(.035,.17,abs(s-1.01)))*smoothstep(.46,.79,fBm(trench*15.));
   rgb+=vec3(.40,.47,.46)*foam*.77;
   vec2 delt=beacon.xz-p;float shaft=max(0.,dot(normalize(delt),normalize(-v.xz)));
   float glint=pow(shaft,1000.)*smoothstep(.49,.83,grainA)*smoothstep(15.,25.,dist)*(1.-smoothstep(54.,70.,dist));
   rgb+=vec3(.29,.158,.039)*glint*.47;
   rgb=mix(rgb,haze*.69,1.-exp(-pow(dist*.0128,1.33)));
   gl_FragColor=vec4(rgb,1.);
   #include <tonemapping_fragment>
   #include <colorspace_fragment>
  }`
}));
scene.add(sea);

/* Headland offsets follow a shared, irregular profile; rocks are geometry, not a backdrop. */
let seed=88791;const rand=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);
function roughRock(g, stretch, offsets, low, high) {
 g.deleteAttribute('normal');g.deleteAttribute('uv');g=mergeVertices(g,1e-5);
 const p=g.getAttribute('position'),rgb=[],c=new Color();
 for(let i=0;i<p.count;i++){
  let x=p.getX(i),y=p.getY(i),z=p.getZ(i),s=1.+.12*Math.sin(16.*x+4.*y+z)+.097*Math.sin(y*17.-z*12.+x*11.);
  p.setXYZ(i,stretch[0]*s*x+offsets[0],stretch[1]*s*y+.06*Math.sin(x*23.+z*39.)+offsets[1],stretch[2]*s*z+offsets[2]);
  c.lerpColors(low,high,THREE.MathUtils.clamp(.48+y*.41+.17*Math.sin(49.*x+37.*y+18.*z),0,1));
  rgb.push(c.r,c.g,c.b);
 }
 g.setAttribute('color',new THREE.Float32BufferAttribute(rgb,3));
 g.computeVertexNormals();return g;
}
const rockMat = new MeshStandardMaterial({vertexColors:true,roughness:.94});
rockMat.onBeforeCompile=(q)=>{
 q.vertexShader='varying vec3 ShoreP;\n'+q.vertexShader.replace('#include <worldpos_vertex>',
  '#include <worldpos_vertex>\nShoreP=(modelMatrix*vec4(transformed,1.)).xyz;');
 q.fragmentShader='varying vec3 ShoreP;\n'+noise+q.fragmentShader.replace('#include <color_fragment>',`
   #include <color_fragment>
   const vec3 lDir=vec3(.37,.0,.93);
   vec2 uv=vec2(dot(ShoreP,lDir), ShoreP.y+.09*ShoreP.z);
   float layers=n(uv*vec2(.77,7.3)+fBm(uv*vec2(.77,.46))*4.5);
   float cracks=smoothstep(.67,.83,layers);
   float flecks=fBm(uv*vec2(2.4,11.5)+ShoreP.x*.71);
   float age=.76+flecks*.48-.28*cracks;
   float lowMist=1.-smoothstep(.2,9.,ShoreP.y);
   diffuseColor.rgb*=age;
   diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.07,.112,.118),.27*lowMist);
  `);
};
const dark=new Color('#17272c'), mid=new Color('#3c4e4d'), moss=new Color('#4d5345');
function rock(pos, dims, ground=false, subdiv=4) {
 const g=roughRock(new THREE.IcosahedronGeometry(1,subdiv),dims,[0,0,0],dark,ground?moss:mid);
 const m=new Mesh(g,rockMat);m.position.set(...pos);m.rotation.y=rand()*6.283;scene.add(m);
}
for(let j=0;j<17;j++){
 const k=j/16,x=-56-34*k, z= 16-67*k, mass=Math.sin(Math.PI*(.09+.86*k)),h=3.3+4.6*mass+1.2*rand();
 rock([x,h*.24-.3,z],[5+5.7*rand(),h*.86,5.+4.5*rand()],true,5);
 for(let b=0;b<3;b++)rock([x+2+8*rand(),.15+rand()*2,z-5.2+rand()*10.], [1.1+2.7*rand(),1.+1.8*rand(),1.25+3*rand()]);
}
// Multi-layer dim ridge across the far channel.
for(let j=0;j<8;j++){
 const k=j/7;rock([-191+48*k,.3,-9+227*k],[26+12*rand(),4.1+7.3*rand(),28.+11*rand()],false,4);
}
const lighthouse = new THREE.Group(); lighthouse.position.set(-61,5.05,11);
scene.add(lighthouse);
const washed = new MeshStandardMaterial({color:'#647975',roughness:.94});
const slate = new MeshStandardMaterial({color:'#253439',roughness:.88});
const lamp = new MeshStandardMaterial({color:'#bf8851',emissive:'#ff9c43',emissiveIntensity:2.8,roughness:.74});
function cylinder(radius0,radius1,height,y,mat,steps=10){
 const m=new Mesh(new THREE.CylinderGeometry(radius0,radius1,height,steps),mat);
 m.position.y=y;lighthouse.add(m);return m;
}
cylinder(1.00,1.52,9.1,4.30,washed);
cylinder(1.34,1.26,.24,8.71,slate);
cylinder(.62,.62,1.0,9.33,lamp);
for(let i=0;i<8;i++){
 const a=i*Math.PI/4;const m=new Mesh(new THREE.CylinderGeometry(.044,.044,1.13,5),slate);
 m.position.set(.7*Math.cos(a),9.32,.7*Math.sin(a));lighthouse.add(m);
}
cylinder(0,1.03,1.16,10.41,slate,12);
const glow=new THREE.CanvasTexture((()=>{
 const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d');
 const r=g.createRadialGradient(64,64,0,64,64,59);
 [[0,'rgba(255,231,165,.85)'],[.15,'rgba(255,195,105,.38)'],[.33,'rgba(255,178,82,.11)'],[.64,'rgba(255,169,83,.029)'],[1,'rgba(255,169,83,0)']].forEach(([a,b])=>r.addColorStop(a,b));
 g.fillStyle=r;g.fillRect(0,0,128,128);return c;
})());glow.colorSpace=THREE.SRGBColorSpace;
const lens=new THREE.Sprite(new THREE.SpriteMaterial({map:glow,fog:false,depthWrite:false,transparent:true,
  opacity:.8,blending:THREE.AdditiveBlending,toneMapped:false}));
lens.position.set(0,9.34,0);lens.scale.set(5.5,5.5,1);lens.material.depthTest=false;lens.renderOrder=9;lighthouse.add(lens);

const GLTF = await new GLTFLoader().loadAsync('/model.glb');
const boat = GLTF.scene;
const box = new THREE.Box3().setFromObject(boat);
const scale=7/(box.max.z-box.min.z);
const boatGroup=new THREE.Group();boatGroup.add(boat);scene.add(boatGroup);
boat.scale.setScalar(scale);
boatGroup.position.set(0,2.638,0);
boatGroup.rotation.set(.009, -.04, -.043);
boat.traverse(m=>{
 if(m.isMesh&&m.morphTargetDictionary?.WindPort!==undefined)m.morphTargetInfluences[m.morphTargetDictionary.WindPort]=.44;
});
const rain=document.createElement('canvas');rain.width=W;rain.height=H;
Object.assign(rain.style,{position:'absolute',left:0,top:0,pointerEvents:'none'});
const brush=rain.getContext('2d');
for(let j=0;j<1860;j++){
 const x=rand()*W,y=rand()*H,d=rand(),l=5.4+d*d*18.+rand()*1.65,a=(.036+.11*d*d)*(y>H*.70?.80:1.);
 if(d>.8&&rand()<.43)continue;
 const fill=brush.createLinearGradient(x,y,x-5.,y+l);
 fill.addColorStop(0,'rgba(204,222,222,0)');fill.addColorStop(.32,'rgba(187,217,224,'+a+')');
 fill.addColorStop(1,'rgba(202,224,227,0)');
 brush.beginPath();brush.strokeStyle=fill;brush.lineWidth=.43+d*d*.84;
 brush.moveTo(x,y);brush.lineTo(x-l*.30,y+l);brush.stroke();
}
const vignette = brush.createRadialGradient(W*.46,H*.45,H*.37,W*.51,H*.52,W*.61);
vignette.addColorStop(0,'rgba(6,13,19,0)');vignette.addColorStop(.72,'rgba(6,13,19,.08)');
vignette.addColorStop(1,'rgba(6,13,19,.31)');brush.fillStyle=vignette;brush.fillRect(0,0,W,H);
document.body.append(rain);
draw.render(scene,camera);
const gl=draw.getContext();
const dbg=gl.getExtension('WEBGL_debug_renderer_info');
window.proof = {
  threeRevision:THREE.REVISION,webglVersion:gl.getParameter(gl.VERSION),
  renderer:dbg?gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER),
  glError:gl.getError(),draws:draw.info.render.calls,triangles:draw.info.render.triangles,
  displayScale:scale,modelLengthM:scale*(box.max.z-box.min.z),
  approximateBeamM:scale*(box.max.x-box.min.x),
  camera:{eyeM:eye.toArray(),lookM:look.toArray(),fovVerticalDegrees:camera.fov},
  previewYOffsetM:boatGroup.position.y,previewWindMorph:.44,
  fictionalStandaloneScene:true,inGameAcceptance:false,performanceClaim:false
};
