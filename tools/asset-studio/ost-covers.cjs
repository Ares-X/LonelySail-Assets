'use strict';

const ostCoverManifest = 'art/studio/soundtrack/v1-first-edition/covers-release.json';
const ostCoverPrefix = 'ost/covers/v1/';
const sourcePrefix = 'art/studio/soundtrack/v1-first-edition/covers/';
const trackIds = [
  'sail-on-lone-sail', 'the-restless-main', 'tides-of-the-nameless',
  'salt-and-the-setting-sun', 'the-candlelit-cabin', 'stars-below-the-surface',
  'the-bronze-beneath-the-tide', 'salt-and-splintered-wood', 'sails-against-the-horizon',
  'rite-of-the-sunless-sea', 'the-harbor-lantern', 'anchor-at-daybreak', 'the-quiet-latitude'
];
const digest = /^[a-f0-9]{64}$/;

function hasKeys(value, keys) {
  return value && typeof value === 'object' && !Array.isArray(value) &&
    Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value,key));
}

function ostCoverFiles(manifest, index) {
  if (!hasKeys(manifest,['schemaVersion','hero','tracks']) || manifest.schemaVersion !== 1 ||
      !hasKeys(manifest.tracks,trackIds)) {
    throw Error('OST covers v1 requires one hero and all 13 first-edition tracks');
  }
  const seen = new Set();
  return [['album-hero',manifest.hero],...trackIds.map(id => [id,manifest.tracks[id]])].map(([id,cover])=>{
    const path = sourcePrefix + id + '.webp';
    if (!hasKeys(cover,['path','sha256','bytes']) || cover.path !== path ||
        typeof cover.sha256 !== 'string' || !digest.test(cover.sha256) ||
        !Number.isSafeInteger(cover.bytes) || cover.bytes < 20 || seen.has(cover.sha256)) {
      throw Error('Invalid or duplicate OST cover metadata: ' + id);
    }
    seen.add(cover.sha256);
    const {sha256,bytes} = cover;
    const key = 'sha256/' + sha256 + '.webp';
    const mime = 'image/webp';
    const entry = Object.hasOwn(index,path) ? index[path] : undefined;
    if (!entry || entry.key !== key || entry.sha256 !== sha256 || entry.bytes !== bytes || entry.mime !== mime) {
      throw Error('Missing or mismatched OST cover object: ' + path);
    }
    return {path,key,sha256,bytes,mime,url:ostCoverPrefix + sha256 + '.webp'};
  });
}

function checkOstWebP(bytes, url) {
  if (bytes.length < 20 || bytes.toString('latin1',0,4) !== 'RIFF' ||
      bytes.readUInt32LE(4) !== bytes.length - 8 || bytes.toString('latin1',8,12) !== 'WEBP' ||
      !['VP8 ','VP8L','VP8X'].includes(bytes.toString('latin1',12,16))) {
    throw Error('Invalid WebP OST cover: ' + url);
  }
}

module.exports = {trackIds,ostCoverManifest,ostCoverPrefix,ostCoverFiles,checkOstWebP};
