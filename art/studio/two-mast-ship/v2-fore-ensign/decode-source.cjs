'use strict';
const fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module'),A=require('node:assert/strict'),H=require('node:crypto');
const req=createRequire(path.resolve(process.env.LS_RUNTIME_ROOT||'.','package.json'));
(async()=>{
 const b=fs.readFileSync('original.glb');
 A.equal(H.createHash('sha256').update(b).digest('hex'),'d16ce8b5f0eaea606bb09c30a70ba5fc57c2e97cdba577dc678893ed4254f588');
 const l=b.readUInt32LE(12),j=JSON.parse(b.subarray(20,20+l)),bin=b.subarray(28+l);
 const {MeshoptDecoder:d}=await import(req.resolve('three/addons/libs/meshopt_decoder.module.js'));await d.ready;
 function from(i){
  const q=j.bufferViews[i],c=q.extensions?.EXT_meshopt_compression;
  if(!c)return bin.subarray(q.byteOffset||0,(q.byteOffset||0)+q.byteLength);
  const v=Buffer.alloc(c.count*c.byteStride),p=c.byteOffset||0;
  d.decodeGltfBuffer(v,c.count,c.byteStride,bin.subarray(p,p+c.byteLength),c.mode,c.filter);return v;
 }
 fs.writeFileSync('source-base.jpg',from(j.images[0].bufferView));
 fs.writeFileSync('source-orm.jpg',from(j.images[1].bufferView));
 fs.writeFileSync('source-normal.jpg',from(j.images[2].bufferView));
 let off=0,views=[],blocks=[];
 for(const [i,a]of j.accessors.entries()){
  const v=j.bufferViews[a.bufferView];let x=from(a.bufferView);
  if(i===1){
   const s=v.byteStride||3,y=Buffer.alloc(a.count*12);
   for(let k=0;k<a.count;k++)for(let e=0;e<3;e++)y.writeFloatLE(Math.max(-1,x.readInt8(s*k+e)/127),12*k+4*e);
   x=y;a.componentType=5126;delete a.normalized;
  }
  a.bufferView=i;views.push({buffer:0,byteOffset:off,byteLength:x.length,target:i===3?34963:34962});blocks.push(x);off+=x.length;
 }
 delete j.meshes[0].primitives[0].material;
 const m={asset:{version:'2.0'},scene:j.scene,scenes:j.scenes,nodes:j.nodes,meshes:j.meshes,accessors:j.accessors,bufferViews:views,buffers:[{byteLength:off}]};
 const s=Buffer.from(JSON.stringify(m)),pad=(4-s.length%4)%4,total=28+s.length+pad+off;
 const out=Buffer.alloc(total);out.write('glTF');out.writeUInt32LE(2,4);out.writeUInt32LE(total,8);out.writeUInt32LE(s.length+pad,12);out.write('JSON',16);s.copy(out,20);out.fill(32,20+s.length,20+s.length+pad);
 const h=20+s.length+pad;out.writeUInt32LE(off,h);out.writeUInt32LE(0x004e4942,h+4);Buffer.concat(blocks).copy(out,h+8);
 fs.writeFileSync('source-geometry.glb',out);
})().catch(e=>{console.error(e);process.exitCode=1;});
