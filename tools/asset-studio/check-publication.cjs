'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');

const root=path.resolve(__dirname,'../..');
const output=path.join(root,'dist-assets');
const previousFile=path.join(root,'.cache/studio-previous-publication.json');
const state=JSON.parse(fs.readFileSync(path.join(output,'publication.json'),'utf8'));
const studio='https://assets.lonelysail.app/';
const preview='https://migration-preview.lonelysail-assets.pages.dev/';
const ostPreview='https://ost-preview.lonelysail-assets.pages.dev/';

async function compare(target,force) {
  let previous;
  try {
    const response=await fetch(new URL('publication.json',target),{cache:'no-store',signal:AbortSignal.timeout(12000)});
    if (response.ok && response.headers.get('content-type')?.includes('application/json')) previous=await response.json();
  } catch (error) {
    console.log('No previous publication digest available: '+error.message);
  }
  fs.mkdirSync(path.dirname(previousFile),{recursive:true});
  fs.writeFileSync(previousFile,JSON.stringify(previous?.files??{}));
  const status=force || state.sha256!==previous?.sha256;
  const send='changed='+status;
  if(process.env.GITHUB_OUTPUT)fs.appendFileSync(process.env.GITHUB_OUTPUT,send+'\n');
  console.log(send);
}

async function readFileHash(url) {
  const response=await fetch(url,{cache:'no-store',redirect:'error',signal:AbortSignal.timeout(60000)});
  if(!response.ok)throw Error(response.status+' '+url);
  const digest=createHash('sha256');
  for await(const chunk of response.body)digest.update(chunk);
  return digest.digest('hex');
}

async function verify(deployment,full) {
  const base=new URL(deployment);
  if(base.protocol!=='https:'||!base.hostname.endsWith('.lonelysail-assets.pages.dev')||
      base.username||base.password||base.pathname!=='/'||base.search||base.hash)throw Error('Unexpected Studio deployment URL');
  const previous=JSON.parse(fs.readFileSync(previousFile,'utf8'));
  const changed=[],unchanged=[];
  for(const [file,digest] of Object.entries(state.files)){
    if (['_headers','_worker.js','_routes.json','404.html'].includes(file)) continue;
    (digest===previous[file]?unchanged:changed).push([file,digest]);
  }
  const names=full?[...changed,...unchanged]:[...changed,...unchanged.filter(([name])=>name.startsWith('media/')||name.startsWith('releases/')).slice(0,3)];
  const checks=new Map(names);
  checks.set('index.html',state.files['index.html']);
  for(const file of ['manifest.json','publication.json']){
    const bytes=fs.readFileSync(path.join(output,file));
    checks.set(file,createHash('sha256').update(bytes).digest('hex'));
  }
  checks.delete('index.html');
  checks.set('',state.files['index.html']);
  // On a fresh deployment each OST track reaches the audio Worker's asset store at its own time and
  // answers 404 until then. Wait up to 90 seconds per track before checking content and seeks.
  const audio=Object.keys(state.files).filter(file=>/^ost\/audio\/v1\/[a-f0-9]{64}\.mp3$/.test(file));
  await Promise.all(audio.map(async file=>{
    for(let attempt=0;attempt<18;attempt++){
      const probe=await fetch(new URL(file,base),{headers:{Range:'bytes=0-2'},cache:'no-store',redirect:'error',
        signal:AbortSignal.timeout(20000)}).catch(()=>null);
      await probe?.body?.cancel();
      if(probe&&probe.status!==404)return;
      await new Promise(resolve=>setTimeout(resolve,5000));
    }
  }));
  const all=[...checks];
  for(let i=0;i<all.length;i+=4)
    await Promise.all(all.slice(i,i+4).map(async ([file,digest])=>{
      const url=new URL(file,base);
      if(await readFileHash(url)!==digest)throw Error('Published content differs: '+url);
    }));
  // Audio is streamed, so byte identity on a 200 is not enough: verify each CDN can serve a precise seek.
  for(let i=0;i<audio.length;i+=4) {
    await Promise.all(audio.slice(i,i+4).map(async file=>{
      const local=fs.readFileSync(path.join(output,file));
      const start=Math.floor(local.length*0.60);
      const end=start+255;
      const range=await fetch(new URL(file,base),{headers:{Range:'bytes='+start+'-'+end},
        cache:'no-store',redirect:'error',signal:AbortSignal.timeout(15000)});
      if (range.status!==206 || range.headers.get('content-range')!=='bytes '+start+'-'+end+'/'+local.length ||
          !range.headers.get('content-type')?.startsWith('audio/mpeg') ||
          !range.headers.get('cache-control')?.includes('immutable') ||
          !Buffer.from(await range.arrayBuffer()).equals(local.subarray(start,end+1))) {
        throw Error('OST byte-range playback contract failed: '+file+' HTTP '+range.status+
          ' Content-Range='+range.headers.get('content-range')+' Cache-Control='+range.headers.get('cache-control')+
          ' Function='+range.headers.get('x-lonelysail-ost-range'));
      }
    }));
  }
  if (audio.length) console.log('OST byte-range playback verified: '+audio.length+'/'+audio.length);
  const missing=await fetch(new URL('media/this-file-does-not-exist.glb',base),{signal:AbortSignal.timeout(15000)});
  if(missing.status!==404||missing.headers.get('cache-control')?.includes('immutable'))
    throw Error('Missing media should return 404 without long-lived caching');
  console.log('Studio checked '+all.length+' published paths; '+changed.length+' changed, '+unchanged.length+' unchanged in snapshot');
}

async function main(){
  const [command,value,...flags]=process.argv.slice(2);
  if(command==='compare')return compare(value==='preview'?preview:value==='ost-preview'?ostPreview:studio,flags.includes('--force'));
  if(command==='verify')return verify(value,flags.includes('--full'));
  throw Error('Use compare <preview|ost-preview|stable> [--force] or verify <deployment URL> [--full]');
}
main().catch(error=>{console.error(error);process.exitCode=1;});
