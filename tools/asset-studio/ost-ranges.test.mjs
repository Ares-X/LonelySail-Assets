import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createOstRangeHandler} from './ost-ranges.mjs';
const path='/ost/audio/v1/'+'a'.repeat(64)+'.mp3',url='https://assets.lonelysail.app'+path;
const enc=TextEncoder.prototype.encode.bind(new TextEncoder());
const len=4096;const whole=Uint8Array.from({length:len},(_,i)=>i<3?enc('ID3')[i]:i%247);
const lengths={[path]:len};
class LocalFixed extends TransformStream {constructor(n){super();assert.ok(n>0);}}
const worker=createOstRangeHandler(lengths,LocalFixed);
const next=(range,header={})=>new Request(url,{headers:{...header,...(range?{range}:{})}});
function mock(data=whole,options={}){
 let pulls=0,cancels=0;const seen=[];
 const ASSETS={async fetch(req){
   seen.push(req);
   let off=0;
   return new Response(new ReadableStream({
    async pull(c){
     pulls++;
     if(off>0&&options.hold)await options.hold;
     if(off>=data.length){c.close();return;}
     const chunk=data.slice(off,off+(options.slice||512));
     off+=chunk.length;c.enqueue(chunk);
    },
    cancel(){cancels++;}
   }),{status:200,headers:{'content-type':'audio/mpeg',etag:'"hash"',...options.headers}});
 }};
 return {ASSETS,seen,pulls:()=>pulls,cancels:()=>cancels};
}
test('streams the initial bytes before upstream releases the rest',async()=>{
 let release;const hold=new Promise(r=>{release=r});
 const s=mock(whole,{hold});
 const r=await worker.fetch(next('bytes=0-'),s);
 assert.equal(r.status,206);assert.equal(r.headers.get('content-length'),String(len));
 assert.equal(r.headers.get('content-range'),'bytes 0-4095/4096');
 const reader=r.body.getReader();assert.deepEqual((await reader.read()).value,whole.slice(0,512));
 assert.ok(s.pulls()<4);
 release();let got=512;
 for(;;){const q=await reader.read();if(q.done)break;got+=q.value.length;}
 assert.equal(got,len);
});
test('sliced, suffix, seek and clamped ranges return exact bytes; empty returns 416',async()=>{
 for(const [asked,lo,hi]of [['0-1',0,2],['0-65535',0,4096],['913-1203',913,1204],['1499-',1499,4096],['-70',4026,4096],['4095-5000',4095,4096]]){
  const m=mock();const r=await worker.fetch(next('bytes='+asked),m);
  assert.equal(r.status,206);assert.equal(r.headers.get('content-length'),String(hi-lo));
  assert.deepEqual(new Uint8Array(await r.arrayBuffer()),whole.slice(lo,hi));
  assert.equal(m.seen[0].headers.has('range'),false);
 }
 for(const v of ['bytes=4096-','bytes=200-199','bytes=-0']){
  const r=await worker.fetch(next(v),mock());assert.equal(r.status,416);
  assert.equal(r.headers.get('content-range'),'bytes */4096');assert.equal(r.headers.get('cache-control'),'no-store');
 }
});
test('zero-to-one browser probes stop upstream early',async()=>{
 const m=mock();const r=await worker.fetch(next('bytes=0-1'),m);
 assert.equal((await r.arrayBuffer()).byteLength,2);
 assert.ok(m.pulls()<6);assert.equal(m.cancels(),1);
});
test('cancel an admitted play without draining the remaining MP3',async()=>{
 const s=mock();const r=await worker.fetch(next('bytes=0-'),s);
 const rd=r.body.getReader();assert.equal((await rd.read()).value.byteLength,512);
 await rd.cancel('next track');await new Promise(r=>setTimeout(r,0));
 assert.equal(s.cancels(),1);assert.ok(s.pulls()<8);
});
test('standard full and If-Range mismatches do not read the entire file in worker',async()=>{
 for(const [range,headers] of [[undefined,{}],['bytes=0-1',{'if-range':'"old"'}],['bytes=0-1',{'if-range':'W/"hash"'}],['bytes=0-1,3-4',{}]]){
  const r=await worker.fetch(next(range,headers),mock());assert.equal(r.status,200);
  assert.deepEqual(new Uint8Array(await r.arrayBuffer()),whole);
 }
 const r=await worker.fetch(next('bytes=0-1',{'if-range':'"hash"'}),mock());assert.equal(r.status,206);
 assert.deepEqual(new Uint8Array(await r.arrayBuffer()),whole.slice(0,2));
});
test('metadata length mismatch, invalid signature and truncation cannot masquerade as MP3',async()=>{
 const bad=whole.slice();bad[0]=99;
 assert.equal((await worker.fetch(next('bytes=0-1'),mock(bad))).status,502);
 assert.equal((await worker.fetch(next('bytes=0-1'),mock(whole,{headers:{'content-length':'99'}}))).status,502);
 const r=await worker.fetch(next('bytes=0-'),mock(whole.slice(0,1800)));
 await assert.rejects(r.arrayBuffer(),/ended before/);
});
test('signature split across multiple tiny chunks is recognized',async()=>{
 const r=await worker.fetch(next('bytes=1-6'),mock(whole,{slice:1}));
 assert.deepEqual(new Uint8Array(await r.arrayBuffer()),whole.slice(1,7));
});
test('bounded seek path neither uses the stream pump nor returns a partial truncated file',async()=>{
 const seek=createOstRangeHandler(lengths,class {constructor(){throw Error('unexpected streaming seek');}});
 const result=await seek.fetch(next('bytes=3900-3939'),mock(whole));
 assert.equal(result.status,206);
 assert.deepEqual(new Uint8Array(await result.arrayBuffer()),whole.slice(3900,3940));
 const broken=await seek.fetch(next('bytes=3900-3939'),mock(whole.slice(0,4000)));
 assert.equal(broken.status,502);
});
