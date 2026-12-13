import {readFileSync} from 'node:fs';
// Run from a LonelySail checkout: GAME=<checkout> node game-readback.mjs model.glb [g3.glb]
const {parseGLTF}=await import((process.env.GAME||process.cwd())+'/src/render/scene/gltf-resource.js');
const file=process.argv[2], g3=process.argv[3];
const toAB=b=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
const {scene}=await parseGLTF(toAB(readFileSync(file)));
scene.updateMatrixWorld(true);
const parts={}, anchors={}; let tris=0; const byMat={};
scene.traverse(n=>{
  if(n.isMesh){const t=(n.geometry.index?n.geometry.index.count:n.geometry.attributes.position.count)/3; tris+=t;
    const id=+(n.material.name.match(/^lsm(\d+)/)||[])[1]; byMat[id]=(byMat[id]||0)+t;
    const top=n.name.split('_')[0]; parts[top]=(parts[top]||0)+t;
    if(!n.geometry.attributes.color||!n.geometry.attributes.uv) console.log('MISSING attr',n.name);}
  else if(/^(anchor_|lamp_.*light)/.test(n.name)){const p=n.getWorldPosition(n.position.clone()); anchors[n.name]=p.toArray().map(v=>+v.toFixed(4));}
});
console.log('tris',tris,'byEngineMaterial',byMat); console.log('partsByPrefix',parts);
if(g3){const raw=readFileSync(g3); const jl=raw.readUInt32LE(12); const j=JSON.parse(raw.subarray(20,20+jl).toString()); let worst=0;
  for(const n of j.nodes) if(n.name.startsWith('anchor.')){const q=anchors[n.name.replaceAll('.','_')]; if(!q){console.log('LOST',n.name);continue;}
    worst=Math.max(worst,...n.translation.map((v,i)=>Math.abs(v-q[i])));}
  console.log('G3 anchors kept, max diff m', worst);}
console.log(JSON.stringify(anchors));
