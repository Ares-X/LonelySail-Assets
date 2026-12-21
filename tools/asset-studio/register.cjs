'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {randomUUID}=require('node:crypto');
const {validToken,glbJSON,assertDefaultSceneDrawable,versionKey,validateReview}=require('./asset-data.cjs');
const {commitObjects}=require('../asset-objects.cjs');
const root=path.resolve(__dirname,'../..');
const json=(file)=>JSON.parse(fs.readFileSync(file,'utf8'));
function write(file,data){
  const temporary=file+'.'+randomUUID()+'.tmp';
  try{
    fs.writeFileSync(temporary,JSON.stringify(data,null,2)+'\n');
    fs.renameSync(temporary,file);
  }finally{fs.rmSync(temporary,{force:true});}
}
function directories(folder){
  return fs.readdirSync(folder,{withFileTypes:true}).filter(d=>d.isDirectory()).map(d=>d.name).sort();
}
async function registerBatch(repo,folder,{category,publish=false,dryRun=false}={}){
  if(!validToken(category))throw Error('Specify --category <slug> (e.g. vessels)');
  const catalogPath=path.join(repo,'art/studio/catalog.json');
  const catalog=json(catalogPath);
  const known=new Set(catalog.map(a=>versionKey(a.id,a.version)));
  const plan=[];
  for(const id of directories(folder)){
    if(!validToken(id))throw Error('Invalid asset ID: '+id);
    for(const version of directories(path.join(folder,id))){
      if(!validToken(version)||known.has(versionKey(id,version)))throw Error('Invalid or existing asset version: '+id+'/'+version);
      const from=path.join(folder,id,version);
      const dest='art/studio/'+id+'/'+version;
      const images=[],lods=[],copies=[];
      let model;
      for(const item of fs.readdirSync(from,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
        if(!item.isFile()||!(/^[\w-]+\.(?:glb|png|jpe?g|webp|avif)$/i.test(item.name)))continue;
        const file=dest+'/'+item.name,source=path.join(from,item.name);
        if(item.name.toLowerCase().endsWith('.glb')){
          assertDefaultSceneDrawable(glbJSON(fs.readFileSync(source)), source);
          if(item.name==='model.glb')model=file;
          else if(/^lod-[a-z0-9-]+\.glb$/.test(item.name))lods.push({level:item.name.slice(0,-4),file});
          else throw Error('Use model.glb or lod-<level>.glb: '+source);
        }else{
          const kind=item.name.startsWith('game-')?'game':item.name.startsWith('preview-')?'preview':'reference';
          images.push({file,label:item.name,kind});
        }
        if(fs.statSync(source).size>25*1024*1024&&publish)throw Error('Pages file size limit: '+source);
        copies.push({source,file});
      }
      if(!model&&!images.length)throw Error('No supported media: '+from);
      if(lods.length&&!model)throw Error('LOD requires model.glb: '+from);
      plan.push({entry:{id,version,title:id,category,status:model?'待审核':'效果图',publish,
        description:'待补充实际用途、作者与授权。',images,...(model?{model}:{}),...(lods.length?{lods}:{})},copies});
      known.add(versionKey(id,version));
    }
  }
  if(!plan.length)throw Error('Use input folder layout <asset-id>/<version>/model.glb or images');
  if(!dryRun){
    const uploads=plan.flatMap(entry=>entry.copies);
    for(const {source,file} of uploads){
      const to=path.join(repo,file);
      fs.mkdirSync(path.dirname(to),{recursive:true});
      if(fs.existsSync(to)){
        if(!fs.readFileSync(source).equals(fs.readFileSync(to)))throw Error('Destination already contains different bytes: '+file);
      }else fs.copyFileSync(source,to,fs.constants.COPYFILE_EXCL);
    }
    const stats=await commitObjects(repo,uploads.map(entry=>entry.file));
    console.error('Studio import: '+JSON.stringify(stats));
    write(catalogPath,[...catalog,...plan.map(p=>p.entry)]);
  }
  return plan.map(p=>p.entry);
}
function registerReview(repo,input,{publish=false}={}){
  const {assetId,version,...review}=input;
  const candidates=json(path.join(repo,'art/studio/catalog.json'));
  const official=json(path.join(repo,'assets/catalog.json'));
  if(!validToken(assetId)||!validToken(version)||
      (!candidates.some(a=>a.id===assetId&&a.version===version)&&
       !official.some(a=>a.id===assetId&&a.sha256.slice(0,12)===version)))
    throw Error('Review does not match an existing asset version');
  const clean=validateReview(review);
  const file=path.join(repo,'art/studio/records.json'),records=json(file);
  let record=records.find(r=>r.assetId===assetId&&r.version===version);
  if(!record){record={assetId,version,reviews:[]};records.push(record);}
  record.reviews??=[];
  if(record.reviews.some(r=>r.reviewer===clean.reviewer&&r.date===clean.date&&r.notes===clean.notes&&r.verdict===clean.verdict))
    throw Error('Review already recorded');
  record.reviews.push({...clean,publish});
  write(file,records);
  return record;
}
module.exports={registerBatch,registerReview};
async function main(){
  const [command,input,...args]=process.argv.slice(2);
  const allowed=new Set(command==='import'?['--category','--publish','--dry-run']:['--publish']);
  let category,publish=false,dryRun=false;
  if(!input||!['import','review'].includes(command))throw Error('Usage: import <folder> --category <slug> [--publish] [--dry-run] | review <json> [--publish]');
  for(let i=0;i<args.length;i++){
    if(!allowed.has(args[i]))throw Error('Unknown option: '+args[i]);
    if(args[i]==='--category')category=args[++i];
    else if(args[i]==='--publish')publish=true;
    else if(args[i]==='--dry-run')dryRun=true;
  }
  const result=command==='import'?await registerBatch(root,path.resolve(input),{category,publish,dryRun}):registerReview(root,json(path.resolve(input)),{publish});
  console.log(JSON.stringify(result,null,2));
}
if(require.main===module)main().catch(error=>{console.error(error);process.exitCode=1;});
