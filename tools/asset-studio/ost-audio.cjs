'use strict';

const {trackIds: coverTrackIds} = require('./ost-covers.cjs');
const ostTrackManifest = 'art/studio/soundtrack/v1-first-edition/tracks.json';
const ostAudioPrefix = 'ost/audio/v1/';
const audioId = 'sail-on-lone-sail-instrumental';
const trackIds = Object.freeze([coverTrackIds[0],audioId,...coverTrackIds.slice(1)]);
const renamed = new Map([
  ['sail-on-lone-sail','Sail_On_Lone_Sail.mp3'],
  [audioId,'Sail_On_Lone_Sail_Instrumental.mp3'],
  ['the-restless-main','The_Restless_Main.mp3']
]);
const sourcePrefix=ostTrackManifest.slice(0,-'tracks.json'.length);
const digest = /^[a-f0-9]{64}$/;

function ostAudioFiles(album,index) {
  if (!album || album.schemaVersion!==1 || album.version!=='v1-first-edition' ||
      !Array.isArray(album.tracks) || album.tracks.length!==trackIds.length ||
      typeof album.publish!=='boolean') throw Error('Invalid OST album manifest');
  const seen=new Set();
  const audio=album.tracks.map((track,i)=>{
    const id=trackIds[i];
    const file='audio/'+(renamed.get(id)??id+'.mp3');
    const motif=id===audioId?trackIds[0]:id;
    if (!track || track.id!==id || track.sequence!==i+1 || track.file!==file ||
        track.motif!==motif || track.cover_id!==motif ||
        !['vocal','instrumental'].includes(track.arrangement) ||
        (id===audioId && track.arrangement!=='instrumental') ||
        ![track.title,track.title_zh,track.use].every(s=>typeof s==='string'&&s.trim()) ||
        !Number.isFinite(track.seconds) || track.seconds<=0 ||
        !digest.test(track.sha256) || seen.has(track.sha256) ||
        !Number.isSafeInteger(track.bytes) || track.bytes<=0 ||
        !Number.isSafeInteger(track.channels) || track.channels<1 ||
        !Number.isSafeInteger(track.sample_rate_hz) || track.sample_rate_hz<8000 ||
        (Object.hasOwn(track,'lyrics') && (!Array.isArray(track.lyrics) || !track.lyrics.length ||
          track.arrangement!=='vocal' || track.lyrics.some(section=>typeof section!=='string' || !section.trim())))) {
      throw Error('Invalid OST track metadata: '+id);
    }
    const {sha256,bytes}=track;
    seen.add(sha256);
    const path=sourcePrefix+file, key='sha256/'+sha256+'.mp3',mime='audio/mpeg';
    const entry=Object.hasOwn(index,path)?index[path]:undefined;
    if (!entry || entry.key!==key || entry.sha256!==sha256 || entry.bytes!==bytes || entry.mime!==mime)
      throw Error('Missing or mismatched OST audio object: '+path);
    return {id,path,key,sha256,bytes,mime,url:ostAudioPrefix+sha256+'.mp3'};
  });
  return album.publish ? audio : [];
}

function checkOstMP3(bytes,url) {
  let offset=0;
  if (bytes.length>=10 && bytes.toString('latin1',0,3)==='ID3') {
    const size=bytes.subarray(6,10);
    if (size.some(x=>x&128)) throw Error('Invalid OST MP3 ID3 size: '+url);
    offset=10+size.reduce((n,x)=>(n<<7)|x,0);
    if (bytes[3]===4 && bytes[5]&16) offset+=10;
  }
  const second=bytes[offset+1], third=bytes[offset+2];
  // Sync, MPEG version other than reserved, Layer III, real bitrate and sample rate.
  if (bytes.length<offset+4 || bytes[offset]!==255 || (second&224)!==224 ||
      (second&24)===8 || (second&6)!==2 || !((third&240)>>>4) ||
      (third&240)===240 || (third&12)===12) throw Error('Invalid OST MP3 frame: '+url);
}

module.exports={ostTrackManifest,ostAudioPrefix,ostAudioFiles,checkOstMP3};
