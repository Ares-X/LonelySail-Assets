// Cloudflare Pages static assets send the whole file even when a range was requested.
// Serve single MP3 byte ranges in the already deployed Pages project, only on the OST route.
const pathnamePattern = /^\/ost\/audio\/v1\/[a-f0-9]{64}\.mp3$/;
const singleRange = /^bytes=(\d*)-(\d*)$/;
const maxTrackBytes = 25 * 1024 * 1024;

function offsets(match, length) {
  const [,first,last] = match;
  if (first === '') {
    const suffix = Number(last);
    return suffix > 0 ? [Math.max(0, length - suffix), length - 1] : null;
  }
  const start = Number(first);
  const end = last === '' ? length - 1 : Math.min(Number(last), length - 1);
  return start < length && start <= end ? [start,end] : null;
}

async function fetchAsset(request, {ASSETS}) {
  const range = request.headers.get('range')?.match(singleRange);
  const url = new URL(request.url);
  if (request.method !== 'GET' || !pathnamePattern.test(url.pathname) || !range ||
      (!range[1] && !range[2])) return ASSETS.fetch(request);

  const req = new Request(request);
  req.headers.delete('range');
  req.headers.delete('if-range');
  req.headers.set('accept-encoding','identity');
  const from = await ASSETS.fetch(req);
  if (from.status !== 200 || !from.headers.get('content-type')?.startsWith('audio/mpeg') ||
      from.headers.has('content-encoding')) return from;

  const ifRange = request.headers.get('if-range');
  if (ifRange && (ifRange.startsWith('W/') || !ifRange.startsWith('"') ||
      ifRange !== from.headers.get('etag'))) return from;

  const length = Number(from.headers.get('content-length'));
  if (!Number.isSafeInteger(length) || length <= 0 || length > maxTrackBytes) return from;
  const span = offsets(range,length);
  const headers = new Headers(from.headers);
  headers.set('accept-ranges','bytes');

  if (!span) {
    void from.body?.cancel().catch(()=>{});
    headers.set('content-range','bytes */'+length);
    headers.delete('content-length');
    headers.set('cache-control','no-store');
    return new Response(null,{status:416,headers});
  }

  const [start,end] = span;
  // Known immutable asset sizes are small; keep the path bounded and preserve exact source bytes.
  const data = await from.arrayBuffer();
  if (data.byteLength !== length) return new Response(null,{status:502,headers:{'cache-control':'no-store'}});
  headers.set('content-range','bytes '+start+'-'+end+'/'+length);
  headers.set('content-length',String(end+1-start));
  return new Response(data.slice(start,end+1),{status:206,headers});
}

export default {fetch:fetchAsset};
