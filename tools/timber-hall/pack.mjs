// From the asset repository root, after npm ci --prefix tools/timber-hall:
// node tools/timber-hall/pack.mjs path/to/lod0.glb
// Source https://tevy.dev/models/medieval-tavern/v1/lod0.glb (CC0 1.0).
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {MeshoptDecoder} from 'meshoptimizer';
import sharp from 'sharp';

const source=await readFile(process.argv[2]);
if(createHash('sha256').update(source).digest('hex')!=='eacbbf1f97fcd8111c21b5fca435f688729f4ae4ecedb7d625a4d8c7d3e01b67')
  throw Error('Expected Tevy Medieval Tavern v1 LOD0');
const require=createRequire(import.meta.url);
const basis=require.resolve('three/examples/jsm/libs/basis/basis_transcoder.js');
const script=await readFile(basis,'utf8');
const module={exports:{}};
Function('exports','module','require','__filename','__dirname',script)(module.exports,module,require,basis,basis.slice(0,basis.lastIndexOf('/')));
const lib=await module.exports({wasmBinary:await readFile(basis.replace('.js','.wasm'))});
lib.initializeBasis();
await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const doc=await io.readBinary(source), root=doc.getRoot();

// Store the complete LOD0. Make the two ends and projecting porch removable
// independently of the trusses and dormer without duplicating vertex buffers.
for(const node of root.listNodes()) {
  if(!node.getMesh())continue;
  const primitive=node.getMesh().listPrimitives()[0], pos=primitive.getAttribute('POSITION');
  const mat=primitive.getMaterial().getName(), matrix=node.getWorldMatrix();
  const indices=primitive.getIndices().getArray(), groups={core:[],west:[],east:[],porch:[]};
  const points=Array.from({length:pos.getCount()},(_,i)=>{
    const [x,y,z]=pos.getElement(i,[]);
    return [0,1,2].map(k=>x*matrix[k]+y*matrix[k+4]+z*matrix[k+8]+matrix[k+12]);
  });
  for(let i=0;i<indices.length;i+=3){
    const tri=indices.subarray(i,i+3);
    const all=predicate=>tri.every(k=>predicate(...points[k]));
    const side=all(x=>x< -6.61)?'west':all(x=>x>6.61)?'east':null;
    const porch=node.getName().startsWith('sign_') ||
      (all((x,y,z)=>z>4.31 && y<5.26) && tri.some(k=>points[k][2]>4.96));
    const insert=side && (mat==='daub' || all((x,y)=>y<6.03));
    groups[porch?'porch':insert?side:'core'].push(...tri);
  }
  let offset=0;
  const spans={};
  for(const [key,group] of Object.entries(groups)){
    if(!group.length)continue;
    indices.set(group,offset);
    spans[key]=[offset,group.length];
    offset+=group.length;
  }
  node.setExtras({spans});
}
// Decode once for the tide renderer. Each PBR material occupies three
// adjacent 256px array layers, with the original wrap and UV coordinates.
for(const texture of root.listTextures()) {
  const file=new lib.KTX2File(texture.getImage());
  try {
    const width=file.getWidth(),height=file.getHeight();
    const pixels=Buffer.alloc(width*height*4);
    if(!file.startTranscoding() || !file.transcodeImage(pixels,0,0,0,13,0,-1,-1))
      throw Error('Basis decode failed for '+texture.getName());
    const jpg=await sharp(pixels,{raw:{width,height,channels:4}}).removeAlpha()
      .resize(256,256).jpeg({quality:88,chromaSubsampling:'4:4:4'}).toBuffer();
    texture.setImage(jpg).setMimeType('image/jpeg');
  } finally {file.close();file.delete();}
}
for(const ext of root.listExtensionsUsed())
  if(['EXT_meshopt_compression','KHR_texture_basisu'].includes(ext.extensionName))ext.dispose();
await io.write('assets/harbour/timber-hall.glb',doc);
