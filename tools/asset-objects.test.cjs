'use strict';

const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {mkdir, mkdtemp, readFile, rm, writeFile} = require('node:fs/promises');
const {tmpdir} = require('node:os');
const {dirname, join} = require('node:path');
const {test} = require('node:test');
const {commitObjects, readObjectIndex, restoreObjects} = require('./asset-objects.cjs');

async function sandbox(t) {
  const root = await mkdtemp(join(tmpdir(), 'lonelysail-r2-test-'));
  t.after(() => rm(root, {recursive:true, force:true}));
  return root;
}

async function sample(root, path, bytes) {
  const target = join(root, path);
  await mkdir(dirname(target), {recursive:true});
  await writeFile(target, bytes);
}

function simulateR2(t) {
  for (const [name, val] of Object.entries({
    R2_ACCOUNT_ID:'0123456789abcdef0123456789abcdef', R2_BUCKET:'example-assets',
    R2_ACCESS_KEY_ID:'test-access', R2_SECRET_ACCESS_KEY:'test-secret'
  })) {
    const previous = process.env[name];
    process.env[name] = val;
    t.after(() => {
      if (previous === undefined) delete process.env[name];
      else process.env[name] = previous;
    });
  }
  const stored = new Map();
  t.mock.method(globalThis, 'fetch', async (url, request) => {
    assert.match(request.headers.authorization, /^AWS4-HMAC-SHA256 /);
    const existing = stored.get(url.pathname);
    if (request.method === 'HEAD') {
      if (!existing) return new Response(null, {status:404});
      return new Response(null, {headers:{
        'content-length':String(existing.length),
        'x-amz-meta-sha256':createHash('sha256').update(existing).digest('hex')
      }});
    }
    if (request.method === 'GET') return new Response(existing ?? null, {status:existing ? 200 : 404});
    assert.equal(request.method, 'PUT');
    assert.equal(request.headers['if-none-match'], '*');
    const bytes = await new Response(request.body).bytes();
    if (stored.has(url.pathname)) return new Response(null, {status:412});
    stored.set(url.pathname, bytes);
    return new Response(null, {status:200});
  });
  return stored;
}

test('identical bytes use one conditional PUT and recover with one cold GET', async t => {
  simulateR2(t);
  const root = await sandbox(t);
  const first = 'art/studio/example/v1/model.glb';
  const renamed = 'art/studio/copy/v1/model.glb';
  await sample(root, first, 'asset fixture');
  await sample(root, renamed, 'asset fixture');
  const imported = await commitObjects(root, [first, renamed]);
  assert.equal(imported.head, 1);
  assert.equal(imported.put, 1);
  assert.equal(readObjectIndex(root)[first].key, readObjectIndex(root)[renamed].key);
  assert.equal((await commitObjects(root, [first])).head, 0);

  const fresh = await sandbox(t);
  await writeFile(join(fresh, 'objects.json'), await readFile(join(root, 'objects.json')));
  const restored = await restoreObjects(fresh, [first, renamed]);
  assert.equal(restored.get, 1);
  assert.equal(restored.cacheHits, 1);
  assert.equal(await readFile(join(fresh, renamed), 'utf8'), 'asset fixture');
  assert.equal((await restoreObjects(fresh, [renamed])).get, 0);
});

test('concurrent importers retain one copy and verify the winner after a conditional conflict', async t => {
  const r2 = simulateR2(t);
  const roots = await Promise.all([sandbox(t), sandbox(t)]);
  const path = 'assets/item.webp';
  await Promise.all(roots.map(root => sample(root, path, 'shared content')));
  const imports = await Promise.all(roots.map(root => commitObjects(root, [path])));
  assert.equal(imports[0].put + imports[1].put, 1);
  assert.equal(r2.size, 1);
  assert.deepEqual(readObjectIndex(roots[0]), readObjectIndex(roots[1]));
});

test('a corrupted R2 response and escaped paths do not materialize data', async t => {
  const r2 = simulateR2(t);
  const root = await sandbox(t);
  const path = 'assets/item.webp';
  await sample(root, path, 'verified');
  await commitObjects(root, [path]);
  await rm(join(root, '.cache'), {recursive:true, force:true});
  await rm(join(root, path));
  r2.set([...r2.keys()][0], Buffer.from('replaced'));
  await assert.rejects(restoreObjects(root, [path]), /SHA-256 or size verification/);
  await assert.rejects(readFile(join(root, path)), {code:'ENOENT'});
  await assert.rejects(commitObjects(root, ['../outside.webp']), /Invalid asset path/);
});
