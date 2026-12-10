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
