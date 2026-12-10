// Exact v1 Meshopt decoding and high-quality atlas resize: see resize.py for repack.
import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
const [src='source.glb',out='work/source-expanded.glb']=process.argv.slice(2);
const bytes=readFileSync(src);
assert.equal(createHash('sha256').update(bytes).digest('hex'),'c0760b50e40fa4ef802c3ab3b83cd5f22c222450d68aef7230a87a5a71d8fdde');
const n=bytes.readUInt32LE(12), json=JSON.parse(bytes.subarray(20,20+n)),raw=bytes.subarray(n+28);
await MeshoptDecoder.ready;
let offset=0;
const data=[];
for(let i=0;i<json.bufferViews.length;i++){
 const v=json.bufferViews[i],q=v.extensions?.EXT_meshopt_compression;
 let blob;
 if(q){
  blob=Buffer.alloc(q.byteStride*q.count);
  const at=q.byteOffset??0;
  MeshoptDecoder.decodeGltfBuffer(blob,q.count,q.byteStride,raw.subarray(at,at+q.byteLength),q.mode,q.filter??'NONE');
  const a=json.accessors.find(a=>a.bufferView===i);
  if(a?.componentType===5120){
   assert.equal(a.type,'VEC3');assert.equal(q.byteStride,4);
   const f=Buffer.allocUnsafe(a.count*12);
   for(let j=0;j<a.count;j++)for(let k=0;k<3;k++)f.writeFloatLE(Math.max(-1,blob.readInt8(j*4+k)/127),j*12+k*4);
   blob=f;v.byteStride=12;a.componentType=5126;delete a.normalized;
  }
 }else{
  const at=v.byteOffset??0;
  blob=raw.subarray(at,at+v.byteLength);
 }
 delete v.extensions;
 Object.assign(v,{buffer:0,byteOffset:offset,byteLength:blob.length});
 offset+=blob.length;data.push(blob);
 if(offset%4){data.push(Buffer.alloc(4-offset%4));offset+=4-offset%4;}
}
delete json.extensionsUsed;delete json.extensionsRequired;
json.buffers=[{byteLength:offset}];
const c=Buffer.from(JSON.stringify(json)),pad=(4-c.length%4)%4,h=Buffer.alloc(20),bin=Buffer.alloc(8);
h.write('glTF');h.writeUInt32LE(2,4);h.writeUInt32LE(28+c.length+pad+offset,8);
h.writeUInt32LE(c.length+pad,12);h.write('JSON',16);bin.writeUInt32LE(offset);bin.write('BIN\0',4);
writeFileSync(out,Buffer.concat([h,c,Buffer.alloc(pad,32),bin,...data]));
console.log('Decoded '+json.accessors[0].count+' vertices, '+json.accessors[3].count/3+' triangles');
