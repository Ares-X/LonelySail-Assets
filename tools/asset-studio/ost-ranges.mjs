// Cloudflare Pages' static ASSETS binding may ignore Range. The build inserts
// exact sizes from media which passed the SHA-256 check, so no full download
// is needed to discover the end offset before starting a single byte range.
const trackLengths = Object.freeze(/* @OST_LENGTHS@ */ {});
const pathnamePattern = /^\/ost\/audio\/v1\/[a-f0-9]{64}\.mp3$/;
const singleRange = /^bytes=(\d*)-(\d*)$/;
const maxTrackBytes = 25 * 1024 * 1024;
function offsets([,first,last],length) {
  if (!first) {
    const suffix=Number(last);
    return suffix>0?[Math.max(0,length-suffix),length-1]:null;
  }
  const start=Number(first), end=last?Math.min(Number(last),length-1):length-1;
  return start<length && start<=end?[start,end]:null;
}
const mp3 = b => b[0]===255 && (b[1]&224)===224 || b[0]===73 && b[1]===68 && b[2]===51;
const cancel = (reader,reason) => {void reader.cancel(reason).catch(()=>{});};
async function initialBytes(reader) {
  const chunks=[];let size=0;
  while (size<3) {
    const r=await reader.read();
    if (r.done) break;
    if (r.value.byteLength) {chunks.push(r.value);size+=r.value.byteLength;}
  }
  const marker=new Uint8Array(3);let p=0;
  for(const c of chunks) {
    const x=c.subarray(0,3-p);marker.set(x,p);p+=x.byteLength;
    if(p===3)break;
  }
  return size>=3 && mp3(marker)?chunks:null;
}
function rangeBody(reader,first,start,end,Fixed) {
  let seen=0;
  const source=new ReadableStream({
    async pull(controller) {
      try {
        for(;;) {
          const r=first.length?{value:first.shift()}:await reader.read();
          if (r.done) throw new Error('OST asset ended before range end');
          const c=r.value, next=seen+c.byteLength;
          const lo=Math.max(0,start-seen),hi=Math.min(c.byteLength,end+1-seen);
          const complete=next>end;
          seen=next;
          if (hi>lo) controller.enqueue(c.subarray(lo,hi));
          if (complete) {
            controller.close();
            cancel(reader,'end of requested range');
            return;
          }
          if (hi>lo) return;
        }
      } catch(e) {
        controller.error(e);
        cancel(reader,e);
      }
    },
    cancel(reason) {cancel(reader,reason);}
  });
  const stream=new Fixed(end-start+1);
  void source.pipeTo(stream.writable).catch(()=>{});
  return stream.readable;
}
function plain(response,label) {
  if (response.status!==200||!response.headers.get('content-type')?.startsWith('audio/mpeg')) return response;
  const h=new Headers(response.headers);
  h.set('accept-ranges','bytes');h.set('x-lonelysail-ost-range',label);
  return new Response(response.body,{status:200,headers:h});
}
function invalid(reason) {
  return new Response(null,{status:502,headers:{'cache-control':'no-store','x-lonelysail-ost-range':reason}});
}
export function createOstRangeHandler(lengths, Fixed=globalThis.FixedLengthStream) {
  return {async fetch(request,{ASSETS}) {
    const pathname=new URL(request.url).pathname;
    if(request.method!=='GET'||!pathnamePattern.test(pathname)) return ASSETS.fetch(request);
    const ask=request.headers.get('range');
    const range=ask?.match(singleRange);
    if(!range||(!range[1]&&!range[2]))return plain(await ASSETS.fetch(request),ask?'unsupported-range':'full');
    const length=lengths[pathname];
    if(!Number.isSafeInteger(length)||length<3||length>maxTrackBytes)
      return plain(await ASSETS.fetch(request),'unindexed-range');
    const req=new Request(request);
    req.headers.delete('range');req.headers.delete('if-range');req.headers.set('accept-encoding','identity');
    const upstream=await ASSETS.fetch(req);
    if(upstream.status!==200||!upstream.headers.get('content-type')?.startsWith('audio/mpeg'))return upstream;
    const condition=request.headers.get('if-range');
    if(condition&&(!condition.startsWith('"')||condition!==upstream.headers.get('etag'))) return plain(upstream,'if-range-mismatch');
    const span=offsets(range,length);
    const headers=new Headers(upstream.headers);
    headers.set('accept-ranges','bytes');headers.delete('content-encoding');
    headers.set('x-lonelysail-ost-range','partial');
    if(!span){
      await upstream.body?.cancel().catch(()=>{});
      headers.set('content-range','bytes */'+length);headers.delete('content-length');
      headers.set('cache-control','no-store');
      return new Response(null,{status:416,headers});
    }
    const [start,end]=span;
    const advertised=upstream.headers.get('content-length');
    if(start>0){
      // Pages does not reliably honor Range on ASSETS. Keep the existing
      // bounded read path for seeks; the streaming pump is for initial play.
      if(advertised!==null&&Number(advertised)!==length){
        await upstream.body?.cancel().catch(()=>{});
        return invalid('invalid-upstream-length');
      }
      let data;
      try {data=await upstream.arrayBuffer();}
      catch {return invalid('upstream-read-error');}
      if(data.byteLength!==length||!mp3(new Uint8Array(data,0,Math.min(3,data.byteLength))))return invalid('invalid-upstream');
      headers.set('content-range','bytes '+start+'-'+end+'/'+length);
      headers.set('content-length',String(end+1-start));
      return new Response(data.slice(start,end+1),{status:206,headers});
    }
    const reader=upstream.body?.getReader();
    if(!reader)return invalid('no-upstream');
    if(advertised!==null&&Number(advertised)!==length){cancel(reader,'indexed length mismatch');return invalid('invalid-upstream-length');}
    let first;
    try {first=await initialBytes(reader);} catch(e) {cancel(reader,e);return invalid('upstream-read-error');}
    if(!first){cancel(reader,'invalid MP3 signature');return invalid('invalid-upstream');}
    headers.set('content-range','bytes '+start+'-'+end+'/'+length);
    headers.set('content-length',String(end+1-start));
    return new Response(rangeBody(reader,first,start,end,Fixed),{status:206,headers});
  }};
}
export default createOstRangeHandler(trackLengths);