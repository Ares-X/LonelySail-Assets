'use strict';
const fs=require('fs'),path=require('path'),{createRequire}=require('module'),assert=require('assert/strict'),crypto=require('crypto');
const req=createRequire(path.resolve(process.env.LS_RUNTIME_ROOT||'.','package.json'));
(async()=>{
const b=fs.readFileSync('original.glb'),l=b.readUInt32LE(12),j=JSON.parse(b.subarray(20,20+l)),src=b.subarray(28+l);
assert.equal(crypto.createHash('sha256').update(b).digest('hex'),'c8e8602933a90d50252ed13c3d6f0b9d063cea9c41eca7996adc72193c78ee69');
assert.deepEqual(j.extensionsRequired,['KHR_mesh_quantization','EXT_meshopt_compression']);
const {MeshoptDecoder:d}=await import(req.resolve('three/addons/libs/meshopt_decoder.module.js'));await d.ready;
const get=i=>{const a=j.bufferViews[i],c=a.extensions?.EXT_meshopt_compression;
if(!c)return src.subarray(a.byteOffset||0,(a.byteOffset||0)+a.byteLength);
const out=Buffer.alloc(c.count*c.byteStride),s=c.byteOffset||0;d.decodeGltfBuffer(out,c.count,c.byteStride,src.subarray(s,s+c.byteLength),c.mode,c.filter);return out;};
const views=[],parts=[];let offset=0;
for(const [i,a] of j.accessors.entries()){
 const v=j.bufferViews[a.bufferView];let raw=get(a.bufferView);
 if(i===1){
  const f=Buffer.alloc(a.count*12),s=v.byteStride??3;
  for(let k=0;k<a.count;k++)for(let x=0;x<3;x++)f.writeFloatLE(Math.max(-1,raw.readInt8(k*s+x)/127),12*k+4*x);
  raw=f;a.componentType=5126;delete a.normalized;
 }
 a.bufferView=i;views.push({buffer:0,byteOffset:offset,byteLength:raw.length,target:i===3?34963:34962});offset+=raw.length;parts.push(raw);
}
for(const [i,im] of j.images.entries())fs.writeFileSync(['source-base.jpg','source-orm.jpg','source-normal.jpg'][i],get(im.bufferView));
delete j.meshes[0].primitives[0].material;
const obj={asset:{version:'2.0'},scene:j.scene,scenes:j.scenes,nodes:j.nodes,meshes:j.meshes,accessors:j.accessors,bufferViews:views,buffers:[{byteLength:offset}]};
const json=Buffer.from(JSON.stringify(obj)),jp=(4-json.length%4)%4,bp=(4-offset%4)%4,out=Buffer.alloc(28+json.length+jp+offset+bp);
const off=20+json.length+jp;
out.write('glTF');out.writeUInt32LE(2,4);out.writeUInt32LE(out.length,8);out.writeUInt32LE(json.length+jp,12);out.write('JSON',16);json.copy(out,20);out.fill(32,20+json.length,off);
out.writeUInt32LE(offset+bp,off);out.writeUInt32LE(0x004e4942,off+4);
let pos=off+8;for(const p of parts){p.copy(out,pos);pos+=p.length;}
fs.writeFileSync('source-geometry.glb',out);
})().catch(e=>{console.error(e);process.exitCode=1;});

