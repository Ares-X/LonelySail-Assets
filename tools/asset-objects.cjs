'use strict';

const {createHash, createHmac, randomUUID} = require('node:crypto');
const {createReadStream, createWriteStream, readFileSync} = require('node:fs');
const {copyFile, mkdir, realpath, rename, rm, stat, writeFile} = require('node:fs/promises');
const {dirname, extname, isAbsolute, relative, resolve} = require('node:path');
const {pipeline} = require('node:stream/promises');

const mediaTypes = {
  '.avif':'image/avif', '.blend':'application/octet-stream', '.fbx':'application/octet-stream',
  '.flac':'audio/flac', '.gif':'image/gif', '.glb':'model/gltf-binary', '.hdr':'application/octet-stream',
  '.jpg':'image/jpeg', '.jpeg':'image/jpeg', '.ktx2':'image/ktx2', '.mp3':'audio/mpeg', '.mp4':'video/mp4',
  '.ogg':'audio/ogg', '.png':'image/png', '.wav':'audio/wav', '.webp':'image/webp',
  '.woff2':'font/woff2', '.zip':'application/zip'
};
const objectDigest = /^[a-f0-9]{64}$/;
const emptyHash = createHash('sha256').digest('hex');
const hash = value => createHash('sha256').update(value).digest('hex');
const hmac = (key, value) => createHmac('sha256', key).update(value).digest();

function repoPath(root, path) {
  if (typeof path !== 'string' || path.includes('\\') || path.includes('\0') ||
      path.split('/').some(part => !part || part === '.' || part === '..') || isAbsolute(path)) {
    throw Error('Invalid asset path: ' + path);
  }
  return resolve(root, path);
}

function contained(root, path) {
  const rel = relative(root, path);
  return rel !== '..' && !rel.startsWith('../') && !isAbsolute(rel);
}

function objectKey(sha256, extension) {
  return 'sha256/' + sha256 + extension;
}

function validateObject(entry) {
  const extension = typeof entry?.key === 'string' ? extname(entry.key) : '';
  if (!objectDigest.test(entry?.sha256 ?? '') || !Number.isSafeInteger(entry.bytes) || entry.bytes <= 0 ||
      !mediaTypes[extension] || entry.mime !== mediaTypes[extension] || entry.key !== objectKey(entry.sha256, extension)) {
    throw Error('Invalid R2 object reference: ' + entry?.key);
  }
  return entry;
}

function readObjectIndex(root) {
  let index;
  try {
    index = JSON.parse(readFileSync(resolve(root, 'objects.json'), 'utf8'));
  } catch (error) {
    if (error.code === 'ENOENT') return {};
    throw error;
  }
  if (!index || typeof index !== 'object' || Array.isArray(index)) throw Error('objects.json must be an object');
  for (const [path, entry] of Object.entries(index)) {
    repoPath(root, path);
    validateObject(entry);
    if (extname(path).toLowerCase() !== extname(entry.key)) throw Error('Asset extension mismatch: ' + path);
  }
  return index;
}

async function digestFile(path) {
  const digest = createHash('sha256');
  for await (const chunk of createReadStream(path)) digest.update(chunk);
  return digest.digest('hex');
}

async function fileMatches(root, path, entry) {
  try {
    const target = await realpath(path);
    if (!contained(root, target)) throw Error('Asset path escapes repository: ' + path);
    const info = await stat(target);
    return info.isFile() && info.size === entry.bytes && await digestFile(target) === entry.sha256;
  } catch (error) {
    if (error.code === 'ENOENT') return false;
    throw error;
  }
}

async function atomicFile(root, path, write) {
  const parent = dirname(path);
  await mkdir(parent, {recursive:true});
  if (!contained(root, await realpath(parent))) throw Error('Asset path escapes repository: ' + path);
  const temporary = path + '.' + randomUUID() + '.tmp';
  try {
    await write(temporary);
    await rename(temporary, path);
  } finally {
    await rm(temporary, {force:true});
  }
}

function requestObject(method, entry, source) {
  const {R2_ACCOUNT_ID:account, R2_BUCKET:bucket, R2_ACCESS_KEY_ID:access, R2_SECRET_ACCESS_KEY:secret} = process.env;
  if (!/^[a-f0-9]{32}$/.test(account ?? '') || !/^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$/.test(bucket ?? '') || !access || !secret) {
    throw Error('R2 requires R2_ACCOUNT_ID, R2_BUCKET, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY');
  }
  const url = new URL('https://' + account + '.r2.cloudflarestorage.com/' + bucket + '/' + entry.key);
  const now = new Date().toISOString().replace(/[-:]|\.\d{3}/g, '');
  const date = now.slice(0, 8);
  const scope = date + '/auto/s3/aws4_request';
  const payload = source ? entry.sha256 : emptyHash;
  const headers = {host:url.host, 'x-amz-content-sha256':payload, 'x-amz-date':now};
  if (source) Object.assign(headers, {
    'content-length':String(entry.bytes), 'content-type':entry.mime, 'if-none-match':'*',
    'x-amz-meta-sha256':entry.sha256
  });
  const names = Object.keys(headers).sort();
  const signed = names.join(';');
  const canonical = [method, url.pathname, '', names.map(name => name + ':' + headers[name] + '\n').join(''), signed, payload].join('\n');
  const key = hmac(hmac(hmac(hmac('AWS4' + secret, date), 'auto'), 's3'), 'aws4_request');
  const signature = hmac(key, ['AWS4-HMAC-SHA256', now, scope, hash(canonical)].join('\n')).toString('hex');
  headers.authorization = 'AWS4-HMAC-SHA256 Credential=' + access + '/' + scope + ', SignedHeaders=' + signed + ', Signature=' + signature;
  return fetch(url, {
    method, headers, redirect:'error', signal:AbortSignal.timeout(180000),
    ...(source ? {body:createReadStream(source), duplex:'half'} : {})
  });
}

function counters() {
  return {head:0, get:0, putAttempts:0, put:0, downloadedBytes:0, uploadedBytes:0, cacheHits:0};
}

function cachePath(root, entry) {
  return resolve(root, '.cache/asset-blobs', entry.sha256);
}

async function downloadBlob(root, entry, stats, destination) {
  stats.get++;
  const response = await requestObject('GET', entry);
  if (!response.ok) throw Error('R2 GET ' + response.status + ': ' + entry.key);
  await atomicFile(root, destination, async temporary => {
    await pipeline(response.body, createWriteStream(temporary));
    if (!await fileMatches(root, temporary, entry)) throw Error('R2 object failed SHA-256 or size verification: ' + entry.key);
  });
  stats.downloadedBytes += entry.bytes;
}

async function hydrateBlob(root, entry, stats, from) {
  const cache = cachePath(root, entry);
  if (await fileMatches(root, cache, entry)) stats.cacheHits++;
  else if (from) await atomicFile(root, cache, async temporary => {
    await copyFile(from, temporary);
    if (!await fileMatches(root, temporary, entry)) throw Error('Asset changed while caching: ' + from);
  });
  else await downloadBlob(root, entry, stats, cache);
  return cache;
}

async function restoreBlobs(root, entries) {
  root = await realpath(root);
  const stats = counters();
  const distinct = new Map();
  for (const entry of entries) distinct.set(validateObject(entry).sha256, entry);
  for (const entry of distinct.values()) await hydrateBlob(root, entry, stats);
  return stats;
}

async function restoreObjects(root, paths) {
  root = await realpath(root);
  const index = readObjectIndex(root);
  const stats = counters();
  for (const path of new Set(paths)) {
    const entry = Object.hasOwn(index, path) ? index[path] : undefined;
    if (!entry) throw Error('Asset missing from objects.json: ' + path);
    const target = repoPath(root, path);
    const local = await fileMatches(root, target, entry);
    const cache = await hydrateBlob(root, entry, stats, local ? target : undefined);
    if (!local) await atomicFile(root, target, temporary => copyFile(cache, temporary));
  }
  return stats;
}

async function uploadObject(entry, source, stats) {
  const head = async () => {
    stats.head++;
    const response = await requestObject('HEAD', entry);
    if (response.status === 404) return false;
    if (!response.ok) throw Error('R2 HEAD ' + response.status + ': ' + entry.key);
    if (response.headers.get('content-length') !== String(entry.bytes) ||
        response.headers.get('x-amz-meta-sha256') !== entry.sha256) {
      throw Error('Existing R2 object metadata does not match: ' + entry.key);
    }
    return true;
  };
  if (await head()) return;
  stats.putAttempts++;
  const response = await requestObject('PUT', entry, source);
  await response.body?.cancel();
  if (response.status === 412 && await head()) return;
  if (!response.ok) throw Error('R2 PUT ' + response.status + ': ' + entry.key);
  stats.put++;
  stats.uploadedBytes += entry.bytes;
}

async function commitObjects(root, paths, {dryRun = false} = {}) {
  root = await realpath(root);
  const stats = counters();
  const index = readObjectIndex(root);
  const known = new Set(Object.values(index).map(entry => entry.key));
  const additions = new Map();
  const uploads = new Map();
  for (const path of new Set(paths)) {
    const source = await realpath(repoPath(root, path));
    if (!contained(root, source)) throw Error('Asset path escapes repository: ' + path);
    const extension = extname(path).toLowerCase();
    const info = await stat(source);
    if (!info.isFile() || !mediaTypes[extension]) throw Error('Unsupported asset file: ' + path);
    const sha256 = await digestFile(source);
    const entry = validateObject({key:objectKey(sha256, extension), sha256, bytes:info.size, mime:mediaTypes[extension]});
    additions.set(path, entry);
    if (dryRun) continue;
    if (!known.has(entry.key)) uploads.set(entry.key, {entry, source});
    await hydrateBlob(root, entry, stats, source);
  }
  const queued = [...uploads.values()];
  for (let index = 0; index < queued.length; index += 6) {
    await Promise.all(queued.slice(index, index + 6).map(({entry, source}) => uploadObject(entry, source, stats)));
  }
  if (!dryRun && additions.size) {
    const merged = {...readObjectIndex(root), ...Object.fromEntries(additions)};
    const sorted = Object.fromEntries(Object.keys(merged).sort().map(path => [path, merged[path]]));
    await atomicFile(root, resolve(root, 'objects.json'), temporary => writeFile(temporary, JSON.stringify(sorted, null, 2) + '\n'));
  }
  return {...stats, objects:additions.size};
}

module.exports = {readObjectIndex, restoreObjects, restoreBlobs, commitObjects};

if (require.main === module) {
  const [, , command, ...args] = process.argv;
  const dryRun = args.includes('--dry-run');
  const paths = args.filter(arg => arg !== '--dry-run');
  const root = resolve(__dirname, '..');
  if (!paths.length || !['put', 'restore'].includes(command) || (dryRun && command !== 'put')) {
    console.error('Usage: node tools/asset-objects.cjs put [--dry-run] PATH... | restore PATH...');
    process.exitCode = 1;
  } else {
    const operation = command === 'put' ? commitObjects(root, paths, {dryRun}) : restoreObjects(root, paths);
    operation.then(stats => console.log(JSON.stringify(stats))).catch(error => {
      console.error(error.message);
      process.exitCode = 1;
    });
  }
}
