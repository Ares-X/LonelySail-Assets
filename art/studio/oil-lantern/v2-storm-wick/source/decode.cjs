'use strict';
const fs=require('fs'),path=require('path'),{createRequire}=require('module'),assert=require('assert/strict');
const req=createRequire(path.resolve(process.env.LS_RUNTIME_ROOT||'.','package.json'));
(async()=>{
 const b=fs.readFileSync(process.argv[2]),l=b.readUInt32LE(12),j=JSON.parse(b.subarray(20,20+l)),bin=b.subarray(28+l);
 assert.deepEqual(j.extensionsRequired,['KHR_mesh_quantization','EXT_meshopt_compression']);
 const {MeshoptDecoder:d}=await import(req.resolve('three/addons/libs/meshopt_decoder.module.js'));
 await d.ready;
 function view(i){
  const a=j.bufferViews[i],c=a.extensions?.EXT_meshopt_compression;
  if(!c)return bin.subarray(a.byteOffset||0,(a.byteOffset||0)+a.byteLength);
  const p=Buffer.alloc(c.count*c.byteStride);
  const start=c.byteOffset||0;
  d.decodeGltfBuffer(p,c.count,c.byteStride,bin.subarray(start,start+c.byteLength),c.mode,c.filter);
  return p;
 }
 for (const [i,n] of ['pos','normal','uv','index'].entries()){
  const a=j.accessors[i],v=j.bufferViews[a.bufferView];
  fs.writeFileSync(n+'.bin',view(a.bufferView));
  console.log(n,a.count,v.byteStride||v.extensions?.EXT_meshopt_compression?.byteStride,v.byteLength);
 }
 for(const [i,a] of j.images.entries())fs.writeFileSync(['base-source.jpg','orm-source.jpg','normal-source.png'][i],view(a.bufferView));
 console.log(j.bufferViews.map(x=>x.extensions??null));
})().catch(e=>{console.error(e);process.exitCode=1})
