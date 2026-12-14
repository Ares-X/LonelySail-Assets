'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const crypto=require('node:crypto');
const {buildStudio,publishedDrafts}=require('../build-assets.cjs');
const {glbJSON}=require('./asset-data.cjs');
const {ostCoverManifest,ostCoverPrefix,ostCoverFiles,checkOstWebP}=require('./ost-covers.cjs');
const coverManifest=require('../../'+ostCoverManifest);
const {ostTrackManifest,ostAudioPrefix,ostAudioFiles,checkOstMP3}=require('./ost-audio.cjs');
const tracks=require('../../'+ostTrackManifest);
test('Studio builds real catalog assets into an independent fingerprinted static site',async t=>{
  const directory=fs.mkdtempSync(path.join(os.tmpdir(),'lonelysail-studio-'));
  t.after(()=>fs.rmSync(directory,{recursive:true,force:true}));
  const manifest=await buildStudio({directory});
  const official=require('../../assets/catalog.json');
  assert.equal(manifest.assets.filter(a=>a.kind==='official').length,official.length);
  assert.ok(manifest.assets.filter(a=>a.kind==='official').every(a=>a.assetId===a.id&&a.version===a.model.sha256.slice(0,12)));
  const pearl=manifest.assets.find(a=>a.assetId==='black-pearl'&&a.kind==='draft');
  assert.ok(pearl.id.startsWith('black-pearl--'));
  assert.ok(pearl.images.length || pearl.model);
  for(const asset of manifest.assets)for(const file of [asset.model,asset.thumbnail,...asset.images,...asset.lods].filter(Boolean)){
    const bytes=fs.readFileSync(path.join(directory,file.url));
    assert.equal(bytes.length,file.bytes);
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),file.sha256);
  }
  for(const asset of manifest.assets.filter(a=>a.kind==='official')){
    const data=glbJSON(fs.readFileSync(path.join(directory,asset.model.url)));
    const primitives=data.meshes.flatMap(mesh=>mesh.primitives);
    const triangles=primitives.reduce((sum,primitive)=>{
      assert.equal(primitive.mode??4,4,asset.id);
      return sum+data.accessors[primitive.indices??primitive.attributes.POSITION].count/3;
    },0);
    assert.equal(triangles,asset.triangles,asset.id);
    assert.equal(primitives.length,asset.materialPrimitives,asset.id);
  }
  const releases=fs.readdirSync(path.join(directory,'releases'));
  assert.ok(releases.length);
  for(const name of releases){
    const bytes=fs.readFileSync(path.join(directory,'releases',name));
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex')+'.json',name);
    for(const file of JSON.parse(bytes).files){
      const media=fs.readFileSync(path.join(directory,file.url));
      assert.equal(media.length,file.bytes);
      assert.equal(crypto.createHash('sha256').update(media).digest('hex'),file.sha256);
    }
  }
  const publication=JSON.parse(fs.readFileSync(path.join(directory,'publication.json'),'utf8'));
  const covers=ostCoverFiles(coverManifest,require('../../objects.json'));
  assert.deepEqual(Object.keys(publication.files).filter(url=>url.startsWith(ostCoverPrefix)),
    covers.map(cover=>cover.url).sort());
  const headers=fs.readFileSync(path.join(directory,'_headers'),'utf8');
  for (const cover of covers) {
    const bytes=fs.readFileSync(path.join(directory,cover.url));
    assert.equal(bytes.length,cover.bytes);
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),cover.sha256);
    assert.equal(publication.files[cover.url],cover.sha256);
    assert.ok(headers.includes('/'+cover.url+'\n  Cache-Control: public, max-age=31536000, immutable\n'));
    assert.ok(!JSON.stringify(manifest).includes(cover.url));
  }
  const audio=ostAudioFiles(tracks,require('../../objects.json'));
  assert.equal(audio.length,14);
  assert.deepEqual(Object.keys(publication.files).filter(url=>url.startsWith(ostAudioPrefix)),
    audio.map(track=>track.url).sort());
  for (const track of audio) {
    const content=fs.readFileSync(path.join(directory,track.url));
    assert.equal(content.length,track.bytes);
    assert.equal(crypto.createHash('sha256').update(content).digest('hex'),track.sha256);
    assert.ok(headers.includes('/'+track.url+'\n  Cache-Control: public, max-age=31536000, immutable\n'));
    assert.ok(!JSON.stringify(manifest).includes(track.url));
  }
  const routes=JSON.parse(fs.readFileSync(path.join(directory,'_routes.json'),'utf8'));
  assert.deepEqual(routes,{version:1,include:['/'+ostAudioPrefix+'*'],exclude:[]});
  const workerBody=fs.readFileSync(path.join(directory,'_worker.js'),'utf8');
  const workerTemplate=fs.readFileSync(path.join(__dirname,'ost-ranges.mjs'),'utf8');
  const expectedAudioLengths=Object.fromEntries(audio.map(x=>['/'+x.url,x.bytes]));
  assert.equal(workerBody,workerTemplate.replace('/* @OST_LENGTHS@ */ {}',JSON.stringify(expectedAudioLengths)));
  assert.ok(fs.existsSync(path.join(directory,'404.html')));
  const html=fs.readFileSync(path.join(directory,'index.html'),'utf8');
  const entry=html.match(/src="(static\/studio-[\w-]+\.js)"/);
  assert.ok(entry);assert.ok(fs.existsSync(path.join(directory,entry[1])));
  assert.ok(!html.includes('STUDIO_ENTRY'));
  assert.ok(!fs.existsSync(path.join(directory,'download')));
  assert.ok(!fs.existsSync(path.join(directory,'sw.js')));
  assert.ok(!fs.readdirSync(directory).some(name=>name.startsWith('game.')));
});

test('only opted-in draft versions are published and associated with the stable asset ID',()=>{
  const base={id:'green-sea-turtle',title:'绿海龟候选',category:'wildlife',status:'建模中',images:[{file:'art/studio/green-sea-turtle/concept.webp',label:'参考'}]};
  const paths=[];
  const publish=(file,allowed)=>{assert.match(file,allowed);paths.push(file);return {url:file};};
  const rows=publishedDrafts([
    {...base,version:'v1',publish:true},
    {...base,version:'v2',publish:true},
    {...base,version:'private',publish:false,images:[{file:'art/studio/do-not-publish.webp',label:'未公开'}]},
    {...base,version:'unset',images:[{file:'art/studio/also-private.webp',label:'未公开'}]}
  ],publish);
  assert.deepEqual(rows.map(r=>[r.id,r.assetId,r.kind]),[
    ['green-sea-turtle--v1','green-sea-turtle','draft'],
    ['green-sea-turtle--v2','green-sea-turtle','draft']]);
  assert.equal(paths.length,2);
  assert.throws(()=>publishedDrafts([{...base,version:'v3',publish:true,status:'待集成'}],publish),/actual media\/model/);
  assert.throws(()=>publishedDrafts([{...base,version:'v1',publish:true},{...base,version:'v1',publish:true}],publish),/Duplicate draft version/);
});

test('published version records join evidence, explicit LOD and reviews only for that exact version',()=>{
  const {applyRecords}=require('./asset-data.cjs');
  const paths=[];
  const publish=(file,allowed)=>{assert.match(file,allowed);paths.push(file);return {url:file};};
  const asset={assetId:'ship',version:'v1',kind:'draft',images:[],reviews:[],lods:[],model:{url:'base.glb'}};
  const review={reviewer:'Tester',verdict:'需修改',notes:'检查桅杆',date:'2026-12-09T00:00:00Z'};
  applyRecords([asset],[
    {assetId:'ship',version:'v1',publish:true,
      images:[{file:'art/studio/ship/game.webp',label:'游戏截图',kind:'game'}],
      lods:[{level:'lod-1',file:'art/studio/ship/lod-1.glb'}],
      reviews:[{...review,publish:true},{...review,notes:'not public',publish:false}]},
    {assetId:'ship',version:'private',publish:true,images:[{file:'art/studio/ship/private.webp',label:'hidden'}]}
  ],publish,new Set());
  assert.equal(asset.images[0].kind,'game');
  assert.equal(asset.lods[0].level,'lod-1');
  assert.equal(asset.reviews.length,1);
  assert.equal(paths.length,2);
});

const coverEntries=()=>[coverManifest.hero,...Object.values(coverManifest.tracks)];
const indexedCovers=()=>Object.fromEntries(coverEntries().map(({path,sha256,bytes})=>
  [path,{key:'sha256/'+sha256+'.webp',sha256,bytes,mime:'image/webp'}]));

test('OST covers require the complete first edition and use full-hash public paths',()=>{
  const covers=ostCoverFiles(coverManifest,indexedCovers());
  assert.equal(covers.length,14);
  assert.equal(covers[0].path,coverManifest.hero.path);
  for (const cover of covers) {
    assert.equal(cover.url,ostCoverPrefix+cover.sha256+'.webp');
    assert.equal(cover.mime,'image/webp');
  }
  for (const invalid of [
    ({tracks})=>delete tracks['the-quiet-latitude'],
    ({tracks})=>tracks.extra=tracks['the-quiet-latitude'],
    ({tracks})=>tracks['the-quiet-latitude'].sha256=coverManifest.hero.sha256,
    ({hero})=>hero.path='assets/audio/album-hero.mp3'
  ]) {
    const bad=structuredClone(coverManifest);
    invalid(bad);
    assert.throws(()=>ostCoverFiles(bad,indexedCovers()),/OST cover/);
  }
});

test('OST covers reject missing or mismatched WebP object metadata and invalid bytes',()=>{
  for (const invalidate of [
    (objects,path)=>delete objects[path],
    (objects,path)=>objects[path].mime='image/png',
    (objects,path)=>objects[path].sha256='0'.repeat(64),
    (objects,path)=>objects[path].bytes++,
    (objects,path)=>objects[path].key=objects[path].key.replace(/\.webp$/,'.jpg')
  ]) {
    const objects=indexedCovers();
    invalidate(objects,coverManifest.hero.path);
    assert.throws(()=>ostCoverFiles(coverManifest,objects),/mismatched OST cover object/);
  }
  const webp=Buffer.from('UklGRhwAAABXRUJQVlA4TA8AAAAvAAAAAAcQ0f/+ByKi/wEA','base64');
  assert.doesNotThrow(()=>checkOstWebP(webp,'test'));
  assert.throws(()=>checkOstWebP(webp.subarray(0,22),'test'),/Invalid WebP OST cover/);
  assert.throws(()=>checkOstWebP(Buffer.from('not a real image'),'test'),/Invalid WebP OST cover/);
});


test('the complete approved album publishes immutable audio without adding Studio or game entries',()=>{
  const i=require('../../objects.json');
  const a=ostAudioFiles(tracks,i);
  assert.deepEqual(a.slice(0,3).map(x=>x.path.split('/').at(-1)),[
    'Sail_On_Lone_Sail.mp3','Sail_On_Lone_Sail_Instrumental.mp3','The_Restless_Main.mp3']);
  assert.equal(new Set(a.map(x=>x.sha256)).size,14);
  assert.deepEqual(ostAudioFiles({...tracks,publish:false},i),[]);
  assert.throws(()=>ostAudioFiles({...tracks,tracks:tracks.tracks.slice(1)},i),/OST album/);
  for (const patch of [
    t=>t[1].motif=t[1].id, t=>t[1].cover_id=t[1].id, t=>t[1].lyrics=[['not a vocal recording']],
    t=>t[1].file='audio/unapproved.mp3',t=>t[1].sha256=t[0].sha256,
  ]) {
    const rows=structuredClone(tracks);patch(rows.tracks);
    assert.throws(()=>ostAudioFiles(rows,i),/Invalid OST track/);
  }
  const missing=structuredClone(i);delete missing[a[1].path];
  assert.throws(()=>ostAudioFiles(tracks,missing),/OST audio object/);
  assert.throws(()=>checkOstMP3(Buffer.from('<html>404</html>'),'invalid'),/Invalid OST MP3/);
});


test('OST Pages handler returns exact audio ranges and ignores unrelated paths',async()=>{
  const {createOstRangeHandler}=await import('./ost-ranges.mjs');
  const url='https://assets.example/ost/audio/v1/'+'0'.repeat(64)+'.mp3';
  const bytes=Buffer.from([73,68,51,3,4,5,6,7,8,9]);
  const worker=createOstRangeHandler({[new URL(url).pathname]:bytes.length},class extends TransformStream {constructor(){super();}});
  const fixture={
    last:undefined,
    fetch(req) {
      this.last=req;
      if (new URL(req.url).pathname.endsWith('f.mp3')) return new Response(null,{status:404});
      return new Response(req.method==='HEAD'?null:bytes,{status:200,headers:{
        'content-type':'audio/mpeg',
        'cache-control':'public, max-age=31536000, immutable','etag':'"strong-tag"',
        'access-control-allow-origin':'*'
      }});
    }
  };
  const get=(range,more={},to=url)=>worker.fetch(new Request(to,{headers:{range,...more}}),{ASSETS:fixture});
  for (const [range,expect] of [['bytes=3-5',[3,4,5]],['bytes=7-',[7,8,9]],['bytes=-2',[8,9]],['bytes=8-999',[8,9]],['bytes=0-',[...bytes]]]) {
    const result=await get(range);assert.equal(result.status,206);
    assert.equal(result.headers.get('content-range'),'bytes '+(expect[0]===73?0:expect[0])+'-'+expect.at(-1)+'/10');
    assert.equal(result.headers.get('content-length'),String(expect.length));
    assert.equal(result.headers.get('access-control-allow-origin'),'*');
    assert.deepEqual([...new Uint8Array(await result.arrayBuffer())],expect);
    assert.equal(fixture.last.headers.has('range'),false);
  }
  assert.equal((await worker.fetch(new Request(url),{ASSETS:fixture})).headers.get('x-lonelysail-ost-range'),'full');
  const out=await get('bytes=10-');assert.equal(out.status,416);assert.equal(out.headers.get('content-range'),'bytes */10');
  assert.equal(out.headers.get('cache-control'),'no-store');
  assert.equal((await get('bytes=2-3',{'if-range':'"wrong"'})).status,200);
  assert.equal((await get('bytes=2-3',{'if-range':'"strong-tag"'})).status,206);
  assert.equal((await get('bytes=1-2,6-7')).status,200);
  assert.equal((await get('bytes=1-2',{},url.replace('0.mp3','f.mp3'))).status,404);
  assert.equal((await get('bytes=1-2',{},'https://assets.example/media/unchanged.glb')).status,200);
  assert.equal(fixture.last.headers.get('range'),'bytes=1-2');
});
