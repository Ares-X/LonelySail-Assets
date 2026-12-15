'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {buildSync} = require('esbuild');
const {readObjectIndex,restoreObjects,restoreBlobs} = require('./asset-objects.cjs');
const {assetPath,mediaURL,readReleases,hash,jsonBytes} = require('./asset-studio/release.cjs');
const {glbJSON,assertDefaultSceneDrawable,publishedDrafts,applyRecords} = require('./asset-studio/asset-data.cjs');
const {ostCoverManifest,ostCoverPrefix,ostCoverFiles,checkOstWebP} = require('./asset-studio/ost-covers.cjs');

const {ostTrackManifest,ostAudioPrefix,ostAudioFiles,checkOstMP3} = require('./asset-studio/ost-audio.cjs');

const root = path.resolve(__dirname,'..');
const out = path.join(root,'dist-assets');
const maxPagesSize = 25 * 1024 * 1024;
const modelPath = /^assets\/[\w./-]+\.glb$/i;
const readJSON = file => JSON.parse(fs.readFileSync(path.join(root,file),'utf8'));

function publicationInputs() {
  const index = readObjectIndex(root);
  const paths = new Set(), media = new Map(), archived = new Map();
  function addMedia(file, data, textFile) {
    const {url,bytes,sha256} = data;
    if (bytes > maxPagesSize) throw Error('Pages file size limit: '+file);
    const earlier=media.get(url);
    if (earlier && earlier.sha256!==sha256) throw Error('Asset URL collision: '+url);
    media.set(url,{sha256,bytes,textFile});
  }
  function publish(file, allowed) {
    if (!allowed.test(assetPath(file))) throw Error('Invalid Studio publication path: '+file);
    const record=index[file];
    if (!record) throw Error('Missing object index entry: '+file);
    const data={url:mediaURL(file,record.sha256),bytes:record.bytes,sha256:record.sha256};
    paths.add(file);
    addMedia(file,data);
    return data;
  }
  const officialCatalog = readJSON('assets/catalog.json');
  const official = officialCatalog.map(({id,file,usage,triangles,vertices,materialPrimitives,dimensionsMetersXYZ,license,author,source,licenseURL,changes,attributionRequired,lod,animation,sha256,bytes})=>{
    if (![usage,source,author,license,licenseURL,changes].every(Boolean) || /NC|ND/.test(license) ||
        attributionRequired!==/^CC-BY/.test(license)) throw Error('Invalid or missing formal attribution: '+id);
    const model=publish('assets/'+file,modelPath);
    if (model.sha256!==sha256 || model.bytes!==bytes) throw Error('Catalog hash or length mismatch: '+id);
    return {id,assetId:id,version:sha256.slice(0,12),kind:'official',title:usage,category:file.split('/')[0],
      status:'已集成',description:usage,model,triangles,vertices,materialPrimitives,dimensionsMetersXYZ,license,author,source,lod,animation,
      catalogPath:'assets/catalog.json',images:[],lods:[],reviews:[]};
  });
  const drafts = publishedDrafts(readJSON('art/studio/catalog.json'),publish);
  const assets = [...drafts,...official];
  applyRecords(assets,readJSON('art/studio/records.json'),publish,new Set(officialCatalog.map(a=>'assets/'+a.file)));
  const ids = new Set();
  for (const asset of assets) {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(asset.id) || ids.has(asset.id) || !asset.title || !asset.category)
      throw Error('Invalid or duplicate Studio asset: '+asset.id);
    ids.add(asset.id);
  }
  const releases=readReleases(root);
  for (const {files} of releases) for (const file of files) {
    if (file.path==='assets/catalog.json') {
      const relative='releases/metadata/'+file.sha256+'.json';
      addMedia(file.path,file,relative);
    } else {
      if (index[file.path]?.sha256===file.sha256) paths.add(file.path);
      else archived.set(file.sha256,{...file,key:'sha256/'+file.sha256+path.extname(file.url)});
      addMedia(file.path,file);
    }
  }
  // Wiki-only media: immutable paths, no Studio catalog entry or game release.
  for (const cover of ostCoverFiles(readJSON(ostCoverManifest),index)) {
    archived.set(cover.sha256,cover);
    addMedia(cover.path,cover);
  }
  for (const track of ostAudioFiles(readJSON(ostTrackManifest),index)) {
    archived.set(track.sha256,track);
    addMedia(track.path,track);
  }
  return {assets,releases,paths,archived,media};
}

async function prepareAssets(inputs = publicationInputs()) {
  const current=await restoreObjects(root,inputs.paths);
  const history=await restoreBlobs(root,inputs.archived.values());
  const stats={get:current.get+history.get,downloadedBytes:current.downloadedBytes+history.downloadedBytes,
    cacheHits:current.cacheHits+history.cacheHits};
  console.log('Studio media ready: '+JSON.stringify(stats));
}

async function buildStudio({directory = out} = {}) {
  const inputs=publicationInputs();
  await prepareAssets(inputs);
  const currentModels=new Set(inputs.assets.flatMap(asset=>[asset.model,...asset.lods].filter(Boolean).map(model=>model.url)));
  fs.rmSync(directory,{recursive:true,force:true});
  fs.mkdirSync(directory,{recursive:true});
  const files=new Map();
  function write(url, bytes, digest=hash(bytes)) {
    const destination=path.join(directory,url);
    fs.mkdirSync(path.dirname(destination),{recursive:true});
    fs.writeFileSync(destination,bytes);
    files.set(url,digest);
  }
  for (const [url,{bytes,sha256,textFile}] of inputs.media) {
    const source=textFile||'.cache/asset-blobs/'+sha256;
    const data=fs.readFileSync(path.join(root,source));
    if (data.length!==bytes || hash(data)!==sha256) throw Error('Publication media differs from its digest: '+url);
    if (url.endsWith('.glb')) {
      const model=glbJSON(data);
      if(currentModels.has(url))assertDefaultSceneDrawable(model,url);
    }
    if (url.startsWith(ostCoverPrefix)) checkOstWebP(data,url);
    if (url.startsWith(ostAudioPrefix)) checkOstMP3(data,url);
    write(url,data,sha256);
  }
  for (const release of inputs.releases) write('releases/'+release.name,release.bytes);
  const result=buildSync({absWorkingDir:root,entryPoints:['tools/asset-studio/studio.js'],outdir:directory,
    bundle:true,format:'esm',splitting:true,target:'es2022',minify:true,entryNames:'static/[name]-[hash]',
    chunkNames:'static/[name]-[hash]',metafile:true,legalComments:'eof',write:false});
  const entry=Object.entries(result.metafile.outputs).find(([,meta])=>meta.entryPoint==='tools/asset-studio/studio.js');
  if (!entry) throw Error('Missing Studio entry');
  const relative=file=>path.relative(directory,path.resolve(root,file)).split(path.sep).join('/');
  for (const file of result.outputFiles) write(relative(file.path),file.contents);
  const template=fs.readFileSync(path.join(__dirname,'asset-studio/index.html'),'utf8');
  write('index.html',Buffer.from(template.replace('STUDIO_ENTRY',relative(entry[0]))));
  write('404.html',Buffer.from('<!doctype html><meta charset="utf-8"><title>404</title><p>找不到这个文件。<a href="/">返回素材站</a></p>\n'));
  write('robots.txt',Buffer.from('User-agent: *\nDisallow: /\n'));
  const immutableOST = [...inputs.media.keys()].filter(url=>url.startsWith(ostCoverPrefix)||url.startsWith(ostAudioPrefix))
    .map(url=>'/' + url + '\n  Cache-Control: public, max-age=31536000, immutable\n').join('');
  write('_headers',Buffer.from('/\n  Cache-Control: no-cache\n  X-Robots-Tag: noindex, nofollow\n/manifest.json\n  Cache-Control: no-cache\n/publication.json\n  Cache-Control: no-cache\n'+immutableOST));
  if ([...inputs.media.keys()].some(url=>url.startsWith(ostAudioPrefix))) {
    const audioLengths=Object.fromEntries([...inputs.media]
      .filter(([url])=>url.startsWith(ostAudioPrefix))
      .map(([url,{bytes}])=>['/'+url,bytes]));
    const workerFile=path.join(__dirname,'asset-studio','ost-ranges.mjs');
    const workerSource=fs.readFileSync(workerFile,'utf8');
    const marker='/* @OST_LENGTHS@ */ {}';
    if(workerSource.split(marker).length!==2)throw Error('Expected a single OST Workers size marker');
    write('_worker.js',Buffer.from(workerSource.replace(marker,JSON.stringify(audioLengths))));
    write('_routes.json',jsonBytes({version:1,include:['/'+ostAudioPrefix+'*'],exclude:[]}));
  }
  const git=args=>execFileSync('git',args,{cwd:root,encoding:'utf8'}).trim();
  const commit=process.env.GITHUB_SHA||git(['rev-parse','HEAD']);
  const manifest={commit,updatedAt:git(['show','-s','--format=%cI',commit]),assets:inputs.assets};
  const publishedFiles=Object.fromEntries([...files].sort(([a],[b])=>a<b?-1:a>b?1:0));
  const publication={sha256:hash(jsonBytes({assets:inputs.assets,files:publishedFiles})),files:publishedFiles};
  write('publication.json',jsonBytes(publication));
  write('manifest.json',jsonBytes(manifest));
  if (files.size > 20_000) throw Error('Pages file-count limit: '+files.size);
  console.log('Asset Studio: '+manifest.assets.length+' assets at '+directory);
  return manifest;
}

async function main() {
  if (process.argv.includes('--cache-key')) {
    const input=publicationInputs();
    console.log(hash([...new Set([...input.media.values()].filter(file=>!file.textFile).map(file=>file.sha256))].sort().join('\n')));
    return;
  }
  if (process.argv.includes('--prepare')) return prepareAssets();
  await buildStudio();
  if (!process.argv.includes('--serve')) return;
  const http = require('node:http');
  const types = {'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.json':'application/json',
    '.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.avif':'image/avif',
    '.glb':'model/gltf-binary','.txt':'text/plain','.mp3':'audio/mpeg','.mp4':'video/mp4','.woff2':'font/woff2'};
  http.createServer((req,res)=>{
    const url=new URL(req.url,'http://localhost');
    const relative=url.pathname==='/'?'index.html':url.pathname.slice(1);
    const file=path.resolve(out,relative);
    if (!file.startsWith(out+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      res.writeHead(404).end('Not found');return;
    }
    res.setHeader('Content-Type',types[path.extname(file)]||'application/octet-stream');
    fs.createReadStream(file).pipe(res);
  }).listen(4174,'127.0.0.1',()=>console.log('http://127.0.0.1:4174/'));
}

module.exports={buildStudio,publishedDrafts};
if (require.main===module)main().catch(error=>{console.error(error);process.exitCode=1;});
