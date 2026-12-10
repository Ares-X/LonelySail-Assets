import F from 'node:fs';import p from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';import {spawnSync} from 'node:child_process';import A from 'node:assert/strict';
import cfg from './runtime-config.cjs';
const runtime=cfg.locateRuntime(p.dirname(fileURLToPath(import.meta.url)));
const simplifyPath=runtime.require.resolve('three/addons/libs/meshopt_simplifier.module.js');
const {MeshoptSimplifier:M}=await import(pathToFileURL(simplifyPath));
await M.ready;
const [fullGLB,lodGLB]=process.argv.slice(2);
if (!fullGLB||!lodGLB) throw Error('Usage: node build-lod-cage.mjs <exact-full.glb> <output-lod.glb>');
const source=p.resolve(fullGLB),out=p.resolve(lodGLB);
if (source===out) throw Error('Refusing to overwrite the full asset');
const tex=+(process.env.TEX_SCALE??.5),target=+(process.env.HOUSING??1330);
const input=F.readFileSync(source),sha=b=>createHash('sha256').update(b).digest('hex'),expected='828eae517336a201a79fd06bc52ef4354c6b921ad6da7c95803bc02e21919d08';
A.equal(sha(input),expected);
const J=input.readUInt32LE(12),j=JSON.parse(input.subarray(20,20+J)),raw=input.subarray(J+28),k=structuredClone(j);
k.asset.generator+=' | subordinate LOD';k.accessors=[];k.bufferViews=[];
const dims={SCALAR:1,VEC2:2,VEC3:3,VEC4:4},chunks=[];let size=0;
function oldV(i){const v=j.bufferViews[i],x=v.byteOffset??0;return raw.subarray(x,x+v.byteLength)}
function a(i){const d=j.accessors[i],b=oldV(d.bufferView).subarray(d.byteOffset??0),ab=b.buffer.slice(b.byteOffset,b.byteOffset+b.length);return d.componentType===5123?new Uint16Array(ab):new Float32Array(ab);}
function align(){const n=(4-size%4)%4;if(n){chunks.push(Buffer.alloc(n));size+=n}}
function bytes(b,target){align();const id=k.bufferViews.length;k.bufferViews.push({buffer:0,byteOffset:size,byteLength:b.length,...(target?{target}:{})});chunks.push(b);size+=b.length;return id;}
function write(i,d,lims){
 const old=j.accessors[i],n=structuredClone(old),s=dims[n.type];delete n.byteOffset;delete n.min;delete n.max;
 n.bufferView=bytes(Buffer.from(d.buffer,d.byteOffset,d.byteLength),j.bufferViews[old.bufferView].target);n.count=d.length/s;
 if(lims){n.min=[...lims[0]];n.max=[...lims[1]];}
 return k.accessors.push(n)-1;
}
const describe=[],targets=[target,154,230,88],eps=[.018,.010,.0035,.0045];
const ky=(a,b,c)=>[a,b,c].sort((x,y)=>x-y).join('/');
for(let m=0;m<4;m++){
 const s=j.meshes[m].primitives[0],n=k.meshes[m].primitives[0],f=a(s.indices),P=a(s.attributes.POSITION),N=a(s.attributes.NORMAL);
 const id=s.attributes.TEXCOORD_0??s.attributes.COLOR_0,E=id===undefined?null:a(id),str=E?3+E.length/(P.length/3):3;
 const W=new Float32Array(P.length/3*str),lock=new Uint8Array(P.length/3),fixed=[],meta=j.accessors[s.attributes.POSITION];
 for(let v=0;v<P.length/3;v++){
  W.set(N.subarray(3*v,3*v+3),str*v);if(E)W.set(E.subarray((str-3)*v,(str-3)*(v+1)),str*v+3);
  if([0,1,2].some(c=>P[3*v+c]===meta.min[c]||P[3*v+c]===meta.max[c]))lock[v]=1;
 }
 for(let i=0;i<f.length;i+=3){
  const h=[f[i],f[i+1],f[i+2]], y=h.map(q=>P[3*q+1]),r=h.map(q=>Math.hypot(P[3*q],P[3*q+2]));
  if(m===0&&(Math.min(...y)<=meta.min[1]+.0015||Math.max(...y)>=meta.max[1]-.004||
      (Math.max(...y)>=-.1633&&Math.min(...y)<=-.1486&&Math.min(...r)<.166&&Math.max(...r)>.144))||
      m===2&&h.every(v=>v<72)){h.forEach(v=>lock[v]=1);fixed.push(ky(...h));}
 }
 const weights=m===0?[.08,.08,.08,.72,.72]:m===1?[.11,.11,.11,.09,.09,.09,.12]:[.10,.10,.10];
 let res,err,cageReadout;
 if(m===0){
   const island=[[],[]], world=new Map();
   for(let i=0;i<f.length;i+=3){
     const Q=[f[i],f[i+1],f[i+2]],Z=[0,1,2].map(c=>(P[3*Q[0]+c]+P[3*Q[1]+c]+P[3*Q[2]+c])/3);
     const cage=Z[1]>=-.143&&Z[1]<=.123&&Math.hypot(Z[0],Z[2])>.164?1:0;
     island[cage].push(...Q);
     for(const v of Q){const q=[...P.subarray(3*v,3*v+3)].join(',');if(!world.has(q))world.set(q,[new Set(),0]);const r=world.get(q);r[0].add(v);r[1]|=(1<<cage);}
   }
   for(const [ids,w] of world.values())if(w===3)for(const n of ids)lock[n]=1;
   const ars=island.map((u,i)=>M.simplifyWithAttributes(Uint16Array.from(u),P,3,W,str,weights,lock,
       Math.min(u.length,(i?450:Math.max(800,target-330))*3),i?.0022:eps[m],['Permissive','ErrorAbsolute']));
   res=Uint16Array.from([...ars[0][0],...ars[1][0]]);
   err=Math.max(ars[0][1],ars[1][1]);
   cageReadout={input:island.map(x=>x.length/3),output:ars.map(x=>x[0].length/3),errors:ars.map(x=>x[1]),boundaryPositions:[...world.values()].filter(x=>x[1]===3).length};
 }else [res,err]=M.simplifyWithAttributes(f,P,3,W,str,weights,lock,targets[m]*3,eps[m],['Permissive','ErrorAbsolute']);
 const elected=new Set(),lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 for(let i=0;i<res.length;i+=3){elected.add(ky(res[i],res[i+1],res[i+2]));for(let d=0;d<3;d++)for(let c=0;c<3;c++){const x=P[3*res[i+d]+c];lo[c]=Math.min(lo[c],x);hi[c]=Math.max(hi[c],x);}}
 let same=fixed.filter(t=>elected.has(t)).length;A.equal(same,fixed.length,'lost exact face in '+m);
 if(m===0){A.deepEqual(lo,meta.min);A.deepEqual(hi,meta.max);}
 const used=[...new Set(res)].sort((a,b)=>a-b),map=new Map(used.map((o,i)=>[o,i]));
 n.indices=write(s.indices,Uint16Array.from(res,o=>map.get(o)));
 for(const [nm,id] of Object.entries(s.attributes)){
  const c=dims[j.accessors[id].type],src=a(id),dst=new Float32Array(used.length*c);
  used.forEach((v,i)=>dst.set(src.subarray(c*v,c*(v+1)),i*c));
  n.attributes[nm]=write(id,dst,nm==='POSITION'?[lo,hi]:null);
 }
 describe.push({name:j.meshes[m].name,from:f.length/3,to:res.length/3,requested:targets[m],meshoptAttributeError:err,lockedVertices:lock.reduce((x,y)=>x+(y>0),0),exactProtectedTriangles:same,cageReadout,bounds:[lo,hi]});
}
for(const i of k.images){
 const original=oldV(i.bufferView);let b=original;
 if(tex!==1){const z=spawnSync('python3',['-c',[
 'import io,sys; import numpy as np','from PIL import Image','s=Image.open(io.BytesIO(sys.stdin.buffer.read())).convert("RGB"); x=float(sys.argv[1]); out=io.BytesIO()',
 'im=s.resize(tuple(round(v*x) for v in s.size),Image.Resampling.LANCZOS)',
 'if sys.argv[2].endswith("png"):',
 ' q=np.asarray(im,dtype=float)/127.5-1.;q/=np.maximum(1.e-8,np.linalg.norm(q,axis=-1,keepdims=True));q=np.rint(np.clip(.5+.5*q,0,1)*255).astype("uint8")',
 ' Image.fromarray(q).save(out,format="PNG",optimize=True)',
 'else: im.save(out,format="JPEG",quality=88,subsampling=0,optimize=True)',
 'sys.stdout.buffer.write(out.getbuffer())'].join('\n'),String(tex),i.mimeType],{input:original,maxBuffer:4<<20});
 A(!z.error&&z.status===0,z.stderr?.toString());b=z.stdout;}
 i.bufferView=bytes(b);
}
align();k.buffers=[{byteLength:size}];
const text=Buffer.from(JSON.stringify(k)),meta=Buffer.concat([text,Buffer.alloc((4-text.length%4)%4,32)]);
const hh=Buffer.alloc(20),bh=Buffer.alloc(8);hh.write('glTF');hh.writeUInt32LE(2,4);hh.writeUInt32LE(28+meta.length+size,8);hh.writeUInt32LE(meta.length,12);hh.write('JSON',16);bh.writeUInt32LE(size);bh.write('BIN',4);
const bin=Buffer.concat([hh,meta,bh,...chunks]);F.writeFileSync(out,bin);
const proof={shaSource:expected,shaLOD:sha(bin),bytes:[input.length,bin.length],textureScale:tex,perMesh:describe,nodesUnchanged:JSON.stringify(j.nodes)===JSON.stringify(k.nodes),materialSchemaUnchanged:JSON.stringify(j.materials)===JSON.stringify(k.materials)};
F.writeFileSync(out+'.build.json',JSON.stringify(proof,null,2)+'\n');console.log(JSON.stringify(proof,null,2));
