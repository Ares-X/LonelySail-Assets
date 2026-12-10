// Node 22; npm install --no-save three@0.187.0
import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
const [src='source.glb',out='work/source-expanded.glb']=process.argv.slice(2);
const bytes=readFileSync(src);
assert.equal(createHash('sha256').update(bytes).digest('hex'),'aeb919dab6b6f11b9906e28c01911bce93200b85393c1410cd6b848ffe9ac99f');
const n=bytes.readUInt32LE(12),json=JSON.parse(bytes.subarray(20,n+20)),raw=bytes.subarray(n+28);
await MeshoptDecoder.ready;
let offset=0;
const data=[];
for(let i=0;i<json.bufferViews.length;i++){
 const v=json.bufferViews[i], q=v.extensions?.EXT_meshopt_compression;
 let blob;
 if(q){
  blob=Buffer.alloc(q.byteStride*q.count);
  const start=q.byteOffset??0;
  MeshoptDecoder.decodeGltfBuffer(blob,q.count,q.byteStride,raw.subarray(start,start+q.byteLength),q.mode,q.filter??'NONE');
  const a=json.accessors.find(a=>a.bufferView===i);
  if(a?.componentType===5120){
   assert.equal(a.type,'VEC3'); assert.equal(q.byteStride,4);
   const f=Buffer.allocUnsafe(a.count*12);
   for(let j=0;j<a.count;j++)for(let k=0;k<3;k++)f.writeFloatLE(Math.max(-1,blob.readInt8(j*4+k)/127),j*12+k*4);
   blob=f; v.byteStride=12;a.componentType=5126;delete a.normalized;
  }
 }else{
  const start=v.byteOffset??0;
  blob=raw.subarray(start,start+v.byteLength);
 }
 delete v.extensions;
 Object.assign(v,{buffer:0,byteOffset:offset,byteLength:blob.length});
 offset+=blob.length;data.push(blob);
 if(offset%4){data.push(Buffer.alloc(4-offset%4));offset+=4-offset%4;}
}
delete json.extensionsUsed;delete json.extensionsRequired;
json.buffers=[{byteLength:offset}];
const dec=Buffer.from(JSON.stringify(json)),pad=(4-dec.length%4)%4,head=Buffer.alloc(20),bin=Buffer.alloc(8);
head.write('glTF');head.writeUInt32LE(2,4);head.writeUInt32LE(28+dec.length+pad+offset,8);
head.writeUInt32LE(dec.length+pad,12);head.write('JSON',16);bin.writeUInt32LE(offset);bin.write('BIN\0',4);
writeFileSync(out,Buffer.concat([head,dec,Buffer.alloc(pad,32),bin,...data]));
console.log('Decoded '+json.accessors[0].count+' vertices and '+json.accessors[3].count/3+' triangles to '+out);
