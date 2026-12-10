'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {readObjectIndex} = require('../asset-objects.cjs');

const digestPattern = /^[0-9a-f]{64}$/;
const logicalPathPattern = /^(?:art\/studio|assets)\/[a-zA-Z0-9_/-]+(?:[a-zA-Z0-9_.-])+\.[a-z0-9]+$/i;
const jsonBytes = value => Buffer.from(JSON.stringify(value, null, 2) + '\n');
const hash = bytes => createHash('sha256').update(bytes).digest('hex');

function assetPath(file) {
  if (typeof file !== 'string' || !logicalPathPattern.test(file) ||
      file.split('/').some(part => !part || part === '.' || part === '..')) {
    throw Error('Invalid asset path: ' + file);
  }
  return file;
}

function mediaURL(file, sha256) {
  if (!digestPattern.test(sha256)) throw Error('Invalid SHA-256: ' + file);
  return 'media/' + sha256.slice(0, 20) + path.extname(assetPath(file)).toLowerCase();
}

function releaseFile(file, {sha256,bytes,mime}) {
  if (!Number.isSafeInteger(bytes) || bytes < 1 || typeof mime !== 'string' || !mime.includes('/'))
    throw Error('Invalid release file metadata: ' + file);
  return {path:file,sha256,bytes,mime,url:mediaURL(file,sha256)};
}

function readReleases(root) {
  const directory = path.join(root,'releases');
  if (!fs.existsSync(directory)) return [];
  return fs.readdirSync(directory,{withFileTypes:true}).filter(entry=>entry.isFile()).sort((a,b)=>a.name.localeCompare(b.name))
    .map(({name})=>{
      const bytes=fs.readFileSync(path.join(directory,name));
      if (name !== hash(bytes)+'.json') throw Error('Release name does not match its SHA-256: '+name);
      const value=JSON.parse(bytes);
      if(value.schemaVersion!==1||!Array.isArray(value.files))throw Error('Invalid release: '+name);
      const paths=new Set();
      for(const file of value.files){
        const expected=releaseFile(file.path,file);
        if (!expected.path.startsWith('assets/') || file.url!==expected.url || paths.has(file.path))
          throw Error('Invalid or duplicate logical path in release '+name+': '+file.path);
        paths.add(file.path);
      }
      if(!paths.has('assets/catalog.json'))throw Error('Release is missing the formal catalog: '+name);
      return {name,bytes,files:value.files};
    });
}

function createRelease(root) {
  const index = readObjectIndex(root);
  const files = Object.keys(index).filter(file=>file.startsWith('assets/'))
    .sort().map(file=>releaseFile(file,index[file]));
  const catalogPath = 'assets/catalog.json';
  const catalogBytes = fs.readFileSync(path.join(root,catalogPath));
  const catalog=JSON.parse(catalogBytes);
  for (const asset of catalog) {
    const record=index['assets/'+asset.file];
    if (!record || record.sha256!==asset.sha256 || record.bytes!==asset.bytes)
      throw Error('Formal catalog entry is missing its indexed GLB: '+asset.id);
  }
  const archive = releaseFile(catalogPath,{sha256:hash(catalogBytes),bytes:catalogBytes.length,mime:'application/json'});
  files.push(archive);
  files.sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
  const bytes = jsonBytes({schemaVersion:1,files});
  const sha256=hash(bytes);
  const directory=path.join(root,'releases');
  fs.mkdirSync(path.join(directory,'metadata'),{recursive:true});
  const manifest='releases/'+sha256+'.json';
  fs.writeFileSync(path.join(directory,'metadata',archive.sha256+'.json'),catalogBytes);
  fs.writeFileSync(path.join(root,manifest),bytes);
  return {manifestUrl:'https://assets.lonelysail.app/'+manifest,sha256,files:files.length};
}

module.exports={assetPath,mediaURL,readReleases,createRelease,hash,jsonBytes};
if(require.main===module)console.log(JSON.stringify(createRelease(path.resolve(__dirname,'../..')),null,2));
