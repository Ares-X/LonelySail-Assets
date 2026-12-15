'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const {createHash}=require('node:crypto');
const {registerBatch,registerReview}=require('./register.cjs');
function fixture(t){
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'studio-register-'));
  t.after(()=>fs.rmSync(root,{recursive:true,force:true}));
  const repo=path.join(root,'repo'),input=path.join(root,'in');
  fs.mkdirSync(path.join(repo,'art/studio'),{recursive:true});fs.mkdirSync(path.join(repo,'assets'));
  fs.writeFileSync(path.join(repo,'art/studio/catalog.json'),'[]');
  fs.writeFileSync(path.join(repo,'art/studio/records.json'),'[]');
  fs.writeFileSync(path.join(repo,'assets/catalog.json'),'[]');
  const dir=path.join(input,'test-ship','v1');fs.mkdirSync(dir,{recursive:true});
  const real=path.resolve(__dirname,'../../assets/harbour/coiled-rope.glb');
  fs.copyFileSync(real,path.join(dir,'model.glb'));fs.copyFileSync(real,path.join(dir,'lod-1.glb'));
  fs.copyFileSync(path.resolve(__dirname,'../../assets/discover/pearl-dusk.webp'),path.join(dir,'game-dusk.webp'));
  const stored={};
  for(const [name,mime] of [['model.glb','model/gltf-binary'],['game-dusk.webp','image/webp']]){
    const bytes=fs.readFileSync(path.join(dir,name));
    const sha256=createHash('sha256').update(bytes).digest('hex');
    stored['art/studio/already-uploaded/v1/'+name]={sha256,bytes:bytes.length,mime,key:'sha256/'+sha256+path.extname(name)};
  }
  fs.writeFileSync(path.join(repo,'objects.json'),JSON.stringify(stored));
  return {repo,input};
}
test('batch import reuses indexed objects and lists GLB, explicit LOD and screenshot as private by default',async t=>{
  const {repo,input}=fixture(t);
  const plan=await registerBatch(repo,input,{category:'vessels',dryRun:true});
  assert.equal(plan[0].publish,false);
  assert.equal(plan[0].images[0].kind,'game');
  assert.equal(plan[0].lods[0].level,'lod-1');
  assert.ok(!fs.existsSync(path.join(repo,plan[0].model)));
  const [entry]=await registerBatch(repo,input,{category:'vessels'});
  assert.ok(fs.existsSync(path.join(repo,entry.model)));
  const objects=JSON.parse(fs.readFileSync(path.join(repo,'objects.json')));
  assert.equal(objects[entry.model].sha256,objects[entry.lods[0].file].sha256);
  await assert.rejects(registerBatch(repo,input,{category:'vessels'}),/existing asset version/);
});
test('review import targets an actual version; notes are not published unless opted in',async t=>{
  const {repo,input}=fixture(t);
  await registerBatch(repo,input,{category:'vessels'});
  const review={assetId:'test-ship',version:'v1',reviewer:'Reviewer',date:'2026-12-09T00:00:00.000Z',verdict:'需修改',notes:'修正帆索'};
  assert.throws(()=>registerReview(repo,{...review,version:'missing'}),/existing asset version/);
  const record=registerReview(repo,review);
  assert.equal(record.reviews[0].publish,false);
  assert.throws(()=>registerReview(repo,review),/already recorded/);
  assert.equal(registerReview(repo,{...review,date:'2026-12-10T00:00:00.000Z'},{publish:true}).reviews[1].publish,true);
});

function activeModelInput(t) {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'studio-active-model-'));
  t.after(()=>fs.rmSync(root,{recursive:true,force:true}));
  const repo=path.join(root,'repo'),input=path.join(root,'input');
  const dir=path.join(input,'test-asset','v1');
  fs.mkdirSync(path.join(repo,'art/studio'),{recursive:true});
  fs.mkdirSync(dir,{recursive:true});
  fs.writeFileSync(path.join(repo,'art/studio/catalog.json'),'[]');
  return {repo,input,dir};
}

function modelGLB(data, bin, minimumJSON=0) {
  const text=JSON.stringify(data);
  const json=Buffer.from(text.padEnd(Math.max(minimumJSON,Math.ceil(text.length/4)*4),' '));
  const result=Buffer.alloc(20+json.length+(bin ? 8+bin.length : 0));
  result.write('glTF');
  result.writeUInt32LE(2,4);result.writeUInt32LE(result.length,8);
  result.writeUInt32LE(json.length,12);result.write('JSON',16);json.copy(result,20);
  if(bin){
    result.writeUInt32LE(bin.length,20+json.length);
    result.writeUInt32LE(0x004e4942,24+json.length);bin.copy(result,28+json.length);
  }
  return result;
}

function wrappedTriangle(scenes, mode=4) {
  const bin=Buffer.alloc(44);
  [0,0,0,.125,0,0,0,.125,0].forEach((value,i)=>bin.writeFloatLE(value,i*4));
  [0,1,2].forEach((value,i)=>bin.writeUInt16LE(value,36+i*2));
  return modelGLB({asset:{version:'2.0'},scenes,nodes:[{children:[1]},{mesh:0}],
    meshes:[{primitives:[{mode,attributes:{POSITION:0},indices:1}]}],
    buffers:[{byteLength:bin.length}],
    bufferViews:[{buffer:0,byteOffset:0,byteLength:36,target:34962},{buffer:0,byteOffset:36,byteLength:6,target:34963}],
    accessors:[{bufferView:0,componentType:5126,count:3,type:'VEC3',min:[0,0,0],max:[.125,.125,0]},
      {bufferView:1,componentType:5123,count:mode===0?1:mode===1?2:3,type:'SCALAR'}]},bin);
}

test('active Studio model rejects an empty default scene before importing',async t=>{
  const {repo,input,dir}=activeModelInput(t);
  const model=path.join(dir,'model.glb'), lod=path.join(dir,'lod-low.glb');
  const empty=modelGLB({asset:{version:'2.0'},scene:0,scenes:[{}]},null,72);
  assert.equal(empty.length,92);
  for(const bad of [empty,wrappedTriangle([{}, {nodes:[0]}])]){
    fs.writeFileSync(model,bad);
    await assert.rejects(registerBatch(repo,input,{category:'vessels',dryRun:true}),
      /default scene has no drawable primitive: .*model\.glb/);
  }
  fs.writeFileSync(model,wrappedTriangle([{nodes:[0]}]));
  fs.writeFileSync(lod,empty);
  await assert.rejects(registerBatch(repo,input,{category:'vessels',dryRun:true}),
    /default scene has no drawable primitive: .*lod-low\.glb/);
  assert.equal(fs.existsSync(path.join(repo,'objects.json')),false);
});

test('active Studio model accepts indexed children, points, lines and image-only records',async t=>{
  const {repo,input,dir}=activeModelInput(t);
  const model=path.join(dir,'model.glb');
  for(const mode of [4,0,1]){
    // No explicit default scene: Three selects the first scene. Its root is a group, not a mesh.
    fs.writeFileSync(model,wrappedTriangle([{nodes:[0]},{}],mode));
    const [entry]=await registerBatch(repo,input,{category:'vessels',dryRun:true});
    assert.equal(entry.model,'art/studio/test-asset/v1/model.glb');
  }
  fs.rmSync(model);
  fs.writeFileSync(path.join(dir,'preview-art.png'),
    Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAACklEQVR4nGMAAQAABQABDQottAAAAABJRU5ErkJggg==','base64'));
  const [entry]=await registerBatch(repo,input,{category:'art',dryRun:true});
  assert.equal(entry.model,undefined);
  assert.equal(entry.images[0].kind,'preview');
});
