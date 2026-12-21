'use strict';

const token = /^[a-z0-9][a-z0-9-]*$/;
const draftStates = ['参考阶段','效果图','建模中','待审核','待集成','源文件','已停用'];
const reviewStates = ['通过','需修改','不通过','备注'];
const draftModelPath = /^art\/studio\/[\w./-]+\.glb$/i;
const modelPath = /^assets\/[\w./-]+\.glb$/i;
const imagePath = /^(?:assets\/discover|art\/studio)\/[\w./-]+\.(?:png|jpe?g|webp|avif)$/i;
function validToken(value){return typeof value==='string'&&token.test(value);}
function versionKey(id,version){return id+'--'+version;}

function glbJSON(bytes) {
  if(bytes.length<20 || bytes.toString('ascii',0,4)!=='glTF' ||
      bytes.readUInt32LE(4)!==2 || bytes.readUInt32LE(8)!==bytes.length ||
      bytes.toString('ascii',16,20)!=='JSON' || 20+bytes.readUInt32LE(12)>bytes.length)
    throw Error('Expected a self-contained glTF 2.0 GLB');
  const data=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
  if((data.buffers||[]).some(b=>b.uri!==undefined) ||
     (data.images||[]).some(i=>!Number.isInteger(i.bufferView)))
    throw Error('GLB must embed its buffers and images');
  return data;
}

function imagesFor(images,publish){
  return (images||[]).map(({file,label,kind='reference',commit})=>{
    if(!['reference','game','preview'].includes(kind)||typeof label!=='string'||!label)
      throw Error('Invalid Studio image label or kind: '+file);
    if(commit!==undefined&&!/^[0-9a-f]{7,40}$/.test(commit))throw Error('Invalid evidence commit: '+file);
    return {...publish(file,imagePath),label,kind,...(commit?{commit}:{})};
  });
}
function lodsFor(lods,publish,allowed){
  const seen=new Set();
  return (lods||[]).map(({level,file})=>{
    if(!validToken(level)||level==='base'||seen.has(level))throw Error('Invalid or duplicate LOD: '+level);
    seen.add(level);
    return {level,...publish(file,allowed)};
  });
}
function publishedDrafts(catalog,publish){
  const keys=new Set();
  return catalog.filter(entry=>entry.publish===true).map(entry=>{
    const {id:assetId,version,title,category,status,description,images=[],model,author,license,source,issue,lods=[]}=entry;
    if(!validToken(assetId)||!validToken(version)||!title||!category||!draftStates.includes(status))
      throw Error('Invalid public draft metadata: '+assetId);
    if((!images.length&&!model)||(status==='待集成'&&!model)||(!model&&lods.length))
      throw Error('Draft requires actual media/model: '+assetId);
    const id=versionKey(assetId,version);
    if(keys.has(id))throw Error('Duplicate draft version: '+id);
    keys.add(id);
    return {id,assetId,version,kind:'draft',title,category,status,description,author,license,source,issue,
      catalogPath:'art/studio/catalog.json',images:imagesFor(images,publish),
      lods:lodsFor(lods,publish,draftModelPath),reviews:[],
      ...(model?{model:publish(model,draftModelPath)}:{})};
  });
}
function validateReview(review){
  if(!review||!reviewStates.includes(review.verdict)||typeof review.reviewer!=='string'||
     !review.reviewer.trim()||review.reviewer.length>80||typeof review.notes!=='string'||
     !review.notes.trim()||review.notes.length>5000||typeof review.date!=='string'||
     !Number.isFinite(Date.parse(review.date))||
     (review.commit!==undefined&&!/^[0-9a-f]{7,40}$/.test(review.commit))||
     (review.modelSha256!==undefined&&!/^[0-9a-f]{64}$/.test(review.modelSha256)))
    throw Error('Invalid Studio review');
  const {reviewer,verdict,notes,date,commit,modelSha256}=review;
  return {reviewer:reviewer.trim(),verdict,notes:notes.trim(),date,...(commit?{commit}:{}),...(modelSha256?{modelSha256}:{})};
}
function applyRecords(assets,records,publish,officialFiles){
  const byVersion=new Map(assets.map(asset=>[versionKey(asset.assetId,asset.version),asset]));
  const seen=new Set();
  for(const record of records){
    const key=versionKey(record.assetId,record.version);
    if(!validToken(record.assetId)||!validToken(record.version)||seen.has(key))
      throw Error('Invalid or duplicate Studio version record: '+key);
    seen.add(key);
    const asset=byVersion.get(key);
    if(!asset)continue; // historical/unpublished versions must not leak into the site
    asset.reviews=(record.reviews||[]).filter(r=>r.publish===true).map(validateReview)
      .sort((a,b)=>Date.parse(b.date)-Date.parse(a.date));
    if(record.publish!==true)continue;
    asset.images.push(...imagesFor(record.images,publish));
    if(record.thumbnail)asset.thumbnail=publish(record.thumbnail,imagePath);
    if(record.lods?.length){
      if(!asset.model||asset.lods.length)throw Error('LOD records require a base model and one definition: '+key);
      const allowed=asset.kind==='official'?modelPath:draftModelPath;
      if(asset.kind==='official'&&record.lods.some(l=>!officialFiles.has(l.file)))
        throw Error('Official LOD must refer to a catalogued asset: '+key);
      asset.lods=lodsFor(record.lods,publish,allowed);
    }
  }
}

function assertDefaultSceneDrawable(data, label) {
  const pending=[...(data.scenes?.[data.scene ?? 0]?.nodes ?? [])], visited=new Set();
  while(pending.length){
    const index=pending.pop();
    if(visited.has(index))continue;
    visited.add(index);
    const node=data.nodes?.[index];
    if(!node)continue;
    if(node.children)pending.push(...node.children);
    const primitives=data.meshes?.[node.mesh]?.primitives ?? [];
    if(primitives.some(p=>{
      const minimum=[1,2,2,2,3,3,3][p.mode ?? 4];
      const positions=data.accessors?.[p.attributes?.POSITION]?.count;
      const count=p.indices===undefined?positions:data.accessors?.[p.indices]?.count;
      return positions>0 && count>=minimum;
    }))return;
  }
  throw Error('GLB default scene has no drawable primitive: '+label);
}

module.exports={assertDefaultSceneDrawable,validToken,versionKey,glbJSON,imagesFor,lodsFor,publishedDrafts,validateReview,applyRecords};
