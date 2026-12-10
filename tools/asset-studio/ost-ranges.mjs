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
  if (request.method !== 'GET' || !pathnamePattern.test(url.pathname)) return ASSETS.fetch(request);
  const plain = (response, label) => {
    if (response.status !== 200 || !response.headers.get('content-type')?.startsWith('audio/mpeg')) return response;
    const headers = new Headers(response.headers);
    headers.set('accept-ranges','bytes');
    headers.set('x-lonelysail-ost-range',label);
    return new Response(response.body,{status:200,headers});
  };
  if (!range || (!range[1] && !range[2])) {
    return plain(await ASSETS.fetch(request),request.headers.has('range')?'unsupported-range':'full');
  }

  const req = new Request(request);
  req.headers.delete('range');
  req.headers.delete('if-range');
  req.headers.set('accept-encoding','identity');
  const from = await ASSETS.fetch(req);
  if (from.status !== 200 || !from.headers.get('content-type')?.startsWith('audio/mpeg')) return from;

  const ifRange = request.headers.get('if-range');
  if (ifRange && (ifRange.startsWith('W/') || !ifRange.startsWith('"') ||
      ifRange !== from.headers.get('etag'))) return plain(from,'if-range-mismatch');

  const advertised = Number(from.headers.get('content-length'));
  if (advertised > maxTrackBytes) return plain(from,'upstream-too-large');
  // ASSETS can hand Functions a fresh body with no Content-Length (or a decoded body).
  // The build already bounds all public audio objects and pins their unencoded hashes.
  const data = await from.arrayBuffer();
  const length = data.byteLength;
  const marker = new Uint8Array(data,0,Math.min(3,length));
  const mp3 = marker[0] === 255 && (marker[1]&224) === 224 ||
    marker[0] === 73 && marker[1] === 68 && marker[2] === 51;
  if (!length || length > maxTrackBytes || !mp3)
    return new Response(null,{status:502,headers:{'cache-control':'no-store','x-lonelysail-ost-range':'invalid-upstream'}});
  const span = offsets(range,length);
  const headers = new Headers(from.headers);
  headers.set('accept-ranges','bytes');
  headers.delete('content-encoding');
  headers.set('x-lonelysail-ost-range','partial');

  if (!span) {
    headers.set('content-range','bytes */'+length);
    headers.delete('content-length');
    headers.set('cache-control','no-store');
    return new Response(null,{status:416,headers});
  }

  const [start,end] = span;
  headers.set('content-range','bytes '+start+'-'+end+'/'+length);
  headers.set('content-length',String(end+1-start));
  return new Response(data.slice(start,end+1),{status:206,headers});
}

export default {fetch:fetchAsset};
