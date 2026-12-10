const $ = id=>document.getElementById(id);
const elements = Object.fromEntries(['version','search','category','state','list','title','status','description','show-images','show-model','stage','hero','message','caption','thumbs','model-controls','meta','runtime','lighting','clips','clip-row','play','wire','local','overview-button','gallery','gallery-grid','gallery-count','gallery-empty','detail','meta-empty','asset-links','related-section','related','count-all','count-draft','count-official','thumb-progress','image-filters','compare-controls','compare-target','lod-a-field','lod-a','lod-b-field','lod-b','stage-labels','slot-a-label','slot-b-label','grid-toggle','download-snapshot','game-evidence','evidence-list','review-section','review-list','review-form','review-author','review-verdict','review-notes','inspect-section','inspect-slot-field','inspect-slot','inspect-node','node-info','inspect-material','material-info','embedded-lod-group-field','embedded-lod-group','embedded-lod-level-field','embedded-lod-level','local-picker'].map(id=>[id,$(id)]));
const e = elements;
const categories = {vessels:'船只 / 船舱',wildlife:'海洋生物',archaeology:'遗迹',camp:'露营',harbour:'港口',coast:'海岸'};
let assets = [], selected, view, viewer, generation = 0, pending, localURL, scope='all', buildCommit;
let imageKind='all', localFiles=[], thumbObserver, thumbController, thumbTimer;
let thumbWork=Promise.resolve(), disposal=Promise.resolve();
const thumbnailCache=new Map();
function message(text) {e.message.textContent=text;e.message.hidden=!text;}
function pressed(button,value){button.setAttribute('aria-pressed',String(value));}
function bytes(value){return Number.isFinite(value)?(value/1024).toFixed(1)+' KiB':'—';}
function clearViewer(){
  generation++;
  pending?.abort();pending=undefined;
  if(viewer){const previous=viewer;viewer=undefined;disposal=disposal.then(()=>previous.dispose()).catch(error=>console.warn('Studio disposal',error));}
  e['model-controls'].hidden=true;e['inspect-section'].hidden=true;e['stage-labels'].hidden=true;
  e['compare-controls'].hidden=true;e['game-evidence'].hidden=true;
  e.runtime.textContent='选择有 3D 模型的资产查看。';
}
function kindLabel(a){return a.kind==='official'?'正式':a.kind==='draft'?'草稿':'本地';}
function stateTag(a){
  const tag=document.createElement('span');tag.className='stage-tag '+(a.kind||'');
  tag.textContent=kindLabel(a)+' · '+a.status;return tag;
}
function filtered(){
  const q=e.search.value.toLocaleLowerCase().trim();
  return assets.filter(a=>(scope==='all'||a.kind===scope)&&(!e.category.value||a.category===e.category.value)&&
    (!e.state.value||a.status===e.state.value)&&(!q||[a.title,a.id,a.assetId,a.description,a.version].join(' ').toLocaleLowerCase().includes(q)));
}
function renderList(){
  const items=filtered();
  e.list.replaceChildren();
  for(const a of items){
    const b=document.createElement('button');b.className='asset';pressed(b,a===selected);
    const title=document.createElement('span');title.textContent=a.title;
    const info=document.createElement('small');info.textContent=(categories[a.category]||a.category)+' · '+a.version;
    b.append(title,info,stateTag(a));b.onclick=()=>select(a);e.list.append(b);
  }
  if(!items.length)e.list.textContent='没有匹配素材';
  e['count-all'].textContent=String(assets.length);
  e['count-draft'].textContent=String(assets.filter(a=>a.kind==='draft').length);
  e['count-official'].textContent=String(assets.filter(a=>a.kind==='official').length);
  if(!e.gallery.hidden)renderGallery(items);
}
function stopThumbnails(){
  thumbObserver?.disconnect();thumbObserver=undefined;
  thumbController?.abort();thumbController=undefined;
  clearTimeout(thumbTimer);
  return thumbWork;
}
function thumbnailImage(visual,url,label,generated=false){
  const img=document.createElement('img');img.src=url;img.alt=label;img.loading='lazy';
  if(generated)img.dataset.generated='true';
  const badge=document.createElement('span');badge.className='thumb-origin';badge.textContent=label;
  visual.replaceChildren(img,badge);
  img.onerror=()=>{visual.replaceChildren(fileType({model:true}));};
}
function autoThumbnails(entries){
  if(!entries.length){e['thumb-progress'].textContent='缩略图已就绪。';return;}
  if(!navigator.gpu){e['thumb-progress'].textContent='当前浏览器无 WebGPU；保留参考图和文件占位。';return;}
  const controller=new AbortController();thumbController=controller;
  const queued=new Map();let completed=0,failed=0;
  e['thumb-progress'].textContent='可见 GLB 缩略图按需生成…';
  const byElement=new Map(entries.map(entry=>[entry.visual,entry]));
  function flush(){
    const batch=[...queued.values()];queued.clear();
    if(!batch.length||controller.signal.aborted)return;
    thumbWork=thumbWork.then(async()=>{
      await disposal;
      if(controller.signal.aborted)return;
      const {renderThumbnails}=await import('./viewer.js');
      if(controller.signal.aborted)return;
      await renderThumbnails(batch.map(({id,url})=>({id,url})),controller.signal,(id,blob)=>{
        const entry=batch.find(item=>item.id===id);
        if(controller.signal.aborted)return;
        const url=URL.createObjectURL(blob);
        const previous=thumbnailCache.get(entry.key);if(previous)URL.revokeObjectURL(previous);
        thumbnailCache.set(entry.key,url);thumbnailImage(entry.visual,url,'GLB 实时渲染',true);
        completed++;e['thumb-progress'].textContent='本次已渲染 '+completed+' 张'+(failed?' · '+failed+' 张不可用':'')+'；滚动继续。';
      },(id,error)=>{
        failed++;e['thumb-progress'].textContent='缩略图：'+completed+' 成功 / '+failed+' 不可用（保留原图）。';
        console.warn('Thumbnail unavailable',id,error.message);
      });
    }).catch(error=>{
      if(!controller.signal.aborted)e['thumb-progress'].textContent='WebGPU 缩略图不可用：'+error.message;
    });
  }
  thumbObserver=new IntersectionObserver((records,observer)=>{
    if(controller.signal.aborted)return;
    for(const record of records)if(record.isIntersecting){
      const item=byElement.get(record.target);
      if(item){queued.set(item.id,item);observer.unobserve(record.target);}
    }
    clearTimeout(thumbTimer);thumbTimer=setTimeout(flush,100);
  },{rootMargin:'120px'});
  for(const entry of entries)thumbObserver.observe(entry.visual);
}
function renderGallery(items){
  stopThumbnails();
  const thumbnailEntries=[];
  e['gallery-count'].textContent=items.length+' 项';
  e['gallery-empty'].hidden=items.length>0;e['gallery-grid'].replaceChildren();
  for(const a of items){
    const card=document.createElement('button');card.className='gallery-card';
    const visual=document.createElement('span');visual.className='visual';
    const key=a.model?.sha256||a.id;
    if(a.thumbnail)thumbnailImage(visual,a.thumbnail.url,'已登记缩略图');
    else if(a.model&&thumbnailCache.has(key))thumbnailImage(visual,thumbnailCache.get(key),'GLB 实时渲染',true);
    else{
      if(a.images.length)thumbnailImage(visual,a.images[0].url,a.images[0].kind==='game'?'游戏实景':'参考图');
      else visual.append(fileType(a));
      if(a.model)thumbnailEntries.push({id:a.id,key,url:a.model.url,visual});
    }
    const body=document.createElement('span');body.className='card-body';
    const title=document.createElement('strong');title.textContent=a.title;
    const info=document.createElement('small');info.textContent=(categories[a.category]||a.category)+' · '+a.version;
    const detail=document.createElement('small');detail.textContent=a.model?bytes(a.model.bytes)+(a.triangles==null?'':' · '+a.triangles.toLocaleString()+' 面'):a.images.length+' 张参考 / 游戏图';
    body.append(stateTag(a),title,info,detail);card.append(visual,body);card.onclick=()=>select(a);e['gallery-grid'].append(card);
  }
  autoThumbnails(thumbnailEntries);
}
function fileType(a){const span=document.createElement('span');span.className='file-type';span.textContent=a.model?'GLB':'参考图';return span;}
function showOverview(){
  clearViewer();stopThumbnails();selected=undefined;view='overview';
  if(localURL){URL.revokeObjectURL(localURL);localURL=undefined;}
  e.hero.removeAttribute('src');e.thumbs.replaceChildren();e.detail.hidden=true;e.gallery.hidden=false;
  e.meta.replaceChildren();e['meta-empty'].hidden=false;e['related-section'].hidden=true;
  const url=new URL(location.href);url.searchParams.delete('asset');history.replaceState(null,'',url);
  renderList();
}
function setScope(next){
  scope=next;e.state.value='';
  for(const button of document.querySelectorAll('[data-scope]'))pressed(button,button.dataset.scope===scope);
  showOverview();
}
function link(label,url,download){
  const a=document.createElement('a');a.textContent=label;a.href=url;
  if(download)a.download=download;else{a.target='_blank';a.rel='noopener noreferrer';}
  return a;
}
function renderLinks(a,image){
  e['asset-links'].replaceChildren();
  if(image)e['asset-links'].append(link('查看高清原图 ↗',image.url));
  if(a.model)e['asset-links'].append(link('下载 GLB',a.model.url,a.assetId+'-'+a.version+'.glb'));
  if(a.catalogPath&&buildCommit)e['asset-links'].append(link('GitHub 素材清单 ↗','https://github.com/Ares-X/LonelySail-Assets/blob/'+buildCommit+'/'+a.catalogPath));
  if(Number.isInteger(a.issue))e['asset-links'].append(link('开发 Issue #'+a.issue+' ↗','https://github.com/Ares-X/LonelySail/issues/'+a.issue));
}
function renderRelated(a){
  e.related.replaceChildren();
  const related=assets.filter(other=>other.assetId===a.assetId&&other.id!==a.id);
  e['related-section'].hidden=!related.length;
  for(const other of related){
    const button=document.createElement('button');button.textContent=kindLabel(other)+' · '+other.version+' · '+other.status;
    button.onclick=()=>select(other);e.related.append(button);
  }
}
function renderMetadata(a){
  e.meta.replaceChildren();e['meta-empty'].hidden=true;
  const data=[['素材 ID',a.assetId],['版本',a.version],['类型',kindLabel(a)],['记录 ID',a.id],['类别',categories[a.category]||a.category],['状态',a.status],['模型大小',a.model?bytes(a.model.bytes):'暂无'],['面数',a.triangles],['顶点',a.vertices],['材质 primitive',a.materialPrimitives],['尺寸 (m)',a.dimensionsMetersXYZ?.map(n=>n.toFixed(2)).join(' × ')],['LOD',a.lods?.length?['base',...a.lods.map(l=>l.level)].join(' / '):a.lod|| (a.model?'单级模型；无登记 LOD':undefined)],['动画',a.animation],['作者',a.author],['许可证',a.license||(a.kind==='draft'?'未记录，正式集成前确认':undefined)],['SHA-256',a.model?.sha256],['评审记录',a.reviews?.length]];
  for(const [label,value] of data){
    if(value==null)continue;
    const row=document.createElement('div'),dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=label;dd.textContent=String(value);row.append(dt,dd);e.meta.append(row);
  }
  if(a.source&&/^https:\/\//.test(a.source)){
    const row=document.createElement('div'),dt=document.createElement('dt'),dd=document.createElement('dd'),aLink=document.createElement('a');
    dt.textContent='来源';aLink.href=a.source;aLink.target='_blank';aLink.rel='noopener noreferrer';aLink.textContent='原始素材 ↗';dd.append(aLink);row.append(dt,dd);e.meta.append(row);
  }
}
function resetOptions(select,options){
  select.replaceChildren();
  for(const [value,label] of options)select.add(new Option(label,value));
}
function levelOptions(asset){
  return [['base','Base · 原模型'],...(asset.lods||[]).map(l=>[l.level,l.level+' · '+bytes(l.bytes)])];
}
function modelFor(asset,level){
  return level==='base'?asset.model:asset.lods.find(l=>l.level===level);
}
function configureCompare(a){
  const options=[['','单模型']];
  if(a.model){
    const others=assets.filter(b=>b.model&&(b.id!==a.id||a.lods?.length));
    others.sort((x,y)=>Number(y.assetId===a.assetId)-Number(x.assetId===a.assetId));
    for(const b of others)options.push([b.id,(b.id===a.id?'同素材不同 LOD':(b.assetId===a.assetId?'同素材 · ':'其他素材 · ')+b.title)+' · '+b.version]);
  }
  resetOptions(e['compare-target'],options);
  resetOptions(e['lod-a'],a.model?levelOptions(a):[]);
  resetOptions(e['lod-b'],[]);e['lod-b-field'].hidden=true;
  e['lod-a-field'].hidden=!(a.lods?.length);
}
function compareAsset(){return assets.find(a=>a.id===e['compare-target'].value);}
function setCompareLevels(){
  const other=compareAsset();
  e['lod-b-field'].hidden=!other?.lods?.length;
  resetOptions(e['lod-b'],other?levelOptions(other):[]);
  if(other?.id===selected.id&&other.lods?.length)e['lod-b'].value=other.lods[0].level;
}
function renderReviews(a){
  e['review-section'].hidden=a.kind==='local';
  e['review-list'].replaceChildren();e['review-notes'].value='';
  if(!a.reviews?.length){const p=document.createElement('p');p.textContent='暂无已提交的评审结论。';e['review-list'].append(p);return;}
  for(const review of a.reviews){
    const card=document.createElement('article');card.className='review';
    const title=document.createElement('strong');title.textContent=review.verdict+' · '+review.reviewer;
    const meta=document.createElement('small');meta.textContent=' '+review.date+(review.commit?' · '+review.commit.slice(0,10):'')+(review.modelSha256&&a.model?.sha256!==review.modelSha256?' · 模型内容不同，需复核':'');
    const note=document.createElement('p');note.textContent=review.notes;card.append(title,meta,note);e['review-list'].append(card);
  }
}
function gameEvidence(a,other){
  e['evidence-list'].replaceChildren();
  const images=[a,...(other&&other!==a?[other]:[])].flatMap(asset=>asset.images.filter(i=>i.kind==='game').map(i=>({asset,image:i})));
  e['game-evidence'].hidden=!images.length;
  for(const {asset,image} of images){
    const item=link('',image.url);const pic=document.createElement('img');pic.src=image.url;pic.alt=image.label;pic.loading='lazy';
    const caption=document.createElement('small');caption.textContent=asset.title+' · '+image.label+(image.commit?' · '+image.commit.slice(0,10):' · 截图版本未登记');
    item.append(pic,caption);e['evidence-list'].append(item);
  }
}
function downloadBlob(blob,name){
  const url=URL.createObjectURL(blob);const a=link('',url,name);a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function select(a){
  stopThumbnails();
  if(localURL&&a.id!=='local'){URL.revokeObjectURL(localURL);localURL=undefined;}
  selected=a;e.gallery.hidden=true;e.detail.hidden=false;e.title.textContent=a.title;e.status.textContent=kindLabel(a)+' · '+a.status;
  e.description.textContent=(a.description||'')+(a.kind==='official'?' · 当前开发版资产库，不代表已发布生产版。':'');
  e['show-model'].disabled=!a.model;e['show-images'].disabled=!a.images.length;
  const url=new URL(location.href);if(a.id==='local')url.searchParams.delete('asset');else url.searchParams.set('asset',a.id);history.replaceState(null,'',url);
  renderMetadata(a);renderRelated(a);renderLinks(a);configureCompare(a);renderReviews(a);imageKind='all';renderList();
  if(a.images.length||!a.model)showImages();else void showModel();
}
function showImages(){
  clearViewer();view='images';e['image-filters'].hidden=false;
  for(const button of document.querySelectorAll('[data-image-kind]'))pressed(button,button.dataset.imageKind===imageKind);
  const images=selected.images.filter(i=>imageKind==='all'||i.kind===imageKind);
  pressed(e['show-images'],true);pressed(e['show-model'],false);
  e.thumbs.hidden=false;e.thumbs.replaceChildren();e.caption.textContent='';
  function imageAt(i){
    const img=images[i];e.hero.src=img.url;e.hero.alt=img.label;e.hero.hidden=false;e.caption.textContent=img.label+(img.commit?' · '+img.commit.slice(0,10):(img.kind==='game'?' · 截图版本未登记':''));message('');renderLinks(selected,img);
    for(const [index,button] of Array.from(e.thumbs.children).entries())pressed(button,index===i);
  }
  if(!images.length){e.hero.hidden=true;e.hero.removeAttribute('src');renderLinks(selected);message('暂无已提交参考图。');return;}
  images.forEach((img,i)=>{
    const button=document.createElement('button');button.className='thumb';
    const pic=document.createElement('img');pic.src=img.url;pic.alt='';pic.loading='lazy';
    const name=document.createElement('span');name.textContent=img.label;
    button.append(pic,name);button.onclick=()=>imageAt(i);e.thumbs.append(button);
  });
  imageAt(0);
}
function formatMaterial(item){
  if(!item)return '没有可检查的材质。';
  const n=value=>Number.isFinite(value)?value.toFixed(3):'—';
  const lines=[item.label+' · '+item.type,'Base color '+(item.color?'#'+item.color:'—'),
    'Metalness '+n(item.metalness)+' · Roughness '+n(item.roughness),
    'Opacity '+n(item.opacity)+(item.transparent?' · transparent':''),'Normal scale '+(item.normalScale?.join(' × ')||'—')];
  for(const map of item.maps)lines.push(map.channel+' · '+map.width+' × '+map.height+' · '+(map.bytes==null?'格式未知':bytes(map.bytes))+' · '+map.colorSpace);
  return lines.join('\n');
}
function slotIndex(){return Number(e['inspect-slot'].value);}
function populateEmbeddedLevels(){
  const group=viewer.summaries[slotIndex()].lodGroups[Number(e['embedded-lod-group'].value)];
  resetOptions(e['embedded-lod-level'],[['-1','自动距离 LOD'],...(group?.levels.map((name,i)=>[String(i),'LOD '+i+' · '+name])||[])]);
  e['embedded-lod-level-field'].hidden=!group;
}
function populateInspection(){
  const i=slotIndex(),s=viewer.summaries[i];
  resetOptions(e['inspect-node'],[['-1','全部部件'],...s.nodes.map((label,j)=>[String(j),label])]);
  resetOptions(e['inspect-material'],s.materials.map((m,j)=>[String(j),m.label]));
  resetOptions(e['embedded-lod-group'],s.lodGroups.map((g,j)=>[String(j),g.name]));
  e['embedded-lod-group-field'].hidden=!s.lodGroups.length;
  populateEmbeddedLevels();
  const info=viewer.isolate(i,-1);
  e['node-info'].textContent=s.dimensions.map(n=>n.toFixed(2)).join(' × ')+' m · '+info.meshes+' Mesh';
  e['material-info'].textContent=formatMaterial(s.materials[0]);
}
async function showModel(){
  const thumbnailsDone=stopThumbnails();
  clearViewer();view='model';renderLinks(selected);pressed(e['show-model'],true);pressed(e['show-images'],false);
  e['image-filters'].hidden=true;e.hero.hidden=true;e.hero.removeAttribute('src');e.thumbs.hidden=true;
  e.caption.textContent='拖动旋转 · 滚轮缩放 · 右键平移';
  if(!selected.model){message('暂无可预览的 3D 模型');return;}
  const current=selected,other=compareAsset();
  const modelA=modelFor(current,e['lod-a'].value||'base'),modelB=other?modelFor(other,e['lod-b'].value||'base'):null;
  e['compare-controls'].hidden=false;
  const token=generation,controller=new AbortController();pending=controller;
  message('加载 WebGPU 预览…');
  gameEvidence(current,other);
  try{
    await thumbnailsDone;await disposal;
    const {createViewer}=await import('./viewer.js');
    if(token!==generation)return;
    const next=await createViewer(e.stage,[modelA.url,...(modelB?[modelB.url]:[])],controller.signal,stats=>{if(token===generation)e.runtime.textContent=stats;});
    if(token!==generation){await next.dispose();return;}
    viewer=next;message('');e['model-controls'].hidden=false;e.lighting.value='day';pressed(e.wire,false);pressed(e['grid-toggle'],true);pressed(e.play,false);e.play.textContent='播放';
    e['stage-labels'].hidden=!other;
    e['slot-a-label'].textContent='A · '+current.title+' / '+(e['lod-a'].value||'base');
    e['slot-b-label'].textContent=other?'B · '+other.title+' / '+(e['lod-b'].value||'base'):'';
    if(other)e.caption.textContent+=' · A/B 同一相机与灯光；仅中心对齐，不改变模型比例。';
    e.clips.replaceChildren();
    next.clips.forEach((name,i)=>e.clips.add(new Option(name,String(i))));
    e['clip-row'].hidden=!next.clips.length;
    e['inspect-section'].hidden=false;e['inspect-slot-field'].hidden=!other;e['inspect-slot'].value='0';populateInspection();
  }catch(err){if(token===generation){message('3D 预览不可用：'+err.message);e.runtime.textContent='未运行 WebGPU 模型预览。';}}
}
e['show-images'].onclick=()=>{imageKind='all';showImages();};e['show-model'].onclick=()=>void showModel();
for(const button of document.querySelectorAll('[data-image-kind]'))button.onclick=()=>{imageKind=button.dataset.imageKind;showImages();};
e['compare-target'].onchange=()=>{setCompareLevels();void showModel();};
e['lod-a'].onchange=e['lod-b'].onchange=()=>void showModel();
e['grid-toggle'].onclick=()=>{if(viewer){const on=e['grid-toggle'].getAttribute('aria-pressed')!=='true';viewer.grid(on);pressed(e['grid-toggle'],on);}};
e['download-snapshot'].onclick=async()=>{
  if(!viewer)return;
  const button=e['download-snapshot'],current=viewer,asset=selected;
  button.disabled=true;
  try{downloadBlob(await current.screenshot(),asset.assetId+'-'+asset.version+'-preview.png');}
  catch(error){e.runtime.textContent='截图失败：'+error.message;}
  finally{button.disabled=false;}
};
e['inspect-slot'].onchange=()=>{if(viewer){for(let i=0;i<viewer.summaries.length;i++)viewer.isolate(i,-1);populateInspection();}};
e['inspect-node'].onchange=()=>{if(viewer){const r=viewer.isolate(slotIndex(),Number(e['inspect-node'].value));e['node-info'].textContent=r.meshes+' 可见 Mesh · '+r.triangles.toLocaleString()+' 面';}};
e['inspect-material'].onchange=()=>{if(viewer)e['material-info'].textContent=formatMaterial(viewer.summaries[slotIndex()].materials[Number(e['inspect-material'].value)]);};
e['embedded-lod-group'].onchange=()=>{if(viewer)populateEmbeddedLevels();};
e['embedded-lod-level'].onchange=()=>{if(viewer)viewer.chooseLOD(slotIndex(),Number(e['embedded-lod-group'].value),Number(e['embedded-lod-level'].value));};
e['review-form'].onsubmit=event=>{
  event.preventDefault();if(!selected||selected.kind==='local')return;
  const {assetId,version,model}=selected,reviewer=e['review-author'].value.trim(),notes=e['review-notes'].value.trim();
  if(!reviewer||!notes)return;
  const currentModel=model?modelFor(selected,e['lod-a'].value||'base'):null;
  const review={assetId,version,reviewer,verdict:e['review-verdict'].value,notes,date:new Date().toISOString(),commit:buildCommit,
    ...(currentModel?.sha256?{modelSha256:currentModel.sha256}:{})};
  downloadBlob(new Blob([JSON.stringify(review,null,2)+'\n'],{type:'application/json'}),assetId+'-'+version+'-review.json');
};
e.hero.onerror=()=>{if(view==='images')message('图片加载失败，请刷新页面。');};
e['overview-button'].onclick=showOverview;
for(const button of document.querySelectorAll('[data-scope]'))button.onclick=()=>setScope(button.dataset.scope);
e.search.oninput=renderList;e.category.onchange=renderList;e.state.onchange=renderList;
for(const button of document.querySelectorAll('[data-view]'))button.onclick=()=>viewer?.cameraView(button.dataset.view);
e.lighting.onchange=()=>viewer?.light(e.lighting.value);
e.wire.onclick=()=>{if(viewer){const on=e.wire.getAttribute('aria-pressed')!=='true';viewer.wire(on);pressed(e.wire,on);}};
e.play.onclick=()=>{if(viewer){const on=e.play.getAttribute('aria-pressed')!=='true';viewer.play(Number(e.clips.value),on);pressed(e.play,on);e.play.textContent=on?'暂停':'播放';}};
e.clips.onchange=()=>{if(viewer){viewer.play(Number(e.clips.value),true);pressed(e.play,true);e.play.textContent='暂停';}};
function openLocal(index){
  const file=localFiles[index];if(!file)return;
  if(localURL)URL.revokeObjectURL(localURL);
  localURL=URL.createObjectURL(file);
  select({id:'local',assetId:'local',version:'local',kind:'local',title:file.name,category:'本地',status:'本地候选',description:'只在当前浏览器查看。',images:[],lods:[],reviews:[],model:{url:localURL,bytes:file.size}});
}
e.local.onchange=()=>{
  localFiles=[...e.local.files].filter(file=>/\.glb$/i.test(file.name));if(!localFiles.length)return;
  resetOptions(e['local-picker'],localFiles.map((file,i)=>[String(i),file.name+' · '+bytes(file.size)]));
  e['local-picker'].hidden=localFiles.length<2;openLocal(0);
};
e['local-picker'].onchange=()=>openLocal(Number(e['local-picker'].value));
window.addEventListener('pagehide',event=>{if(!event.persisted){stopThumbnails();clearViewer();if(localURL)URL.revokeObjectURL(localURL);for(const url of thumbnailCache.values())URL.revokeObjectURL(url);}});
try{
  const response=await fetch('./manifest.json',{cache:'no-cache'});if(!response.ok)throw Error('HTTP '+response.status);
  const manifest=await response.json();assets=manifest.assets;buildCommit=manifest.commit;
  e.version.textContent=manifest.commit.slice(0,10)+' · '+new Date(manifest.updatedAt).toLocaleString();
  for(const c of [...new Set(assets.map(a=>a.category))])e.category.add(new Option(categories[c]||c,c));
  const assetKey=new URL(location.href).searchParams.get('asset');
  const target=assets.find(a=>a.id===assetKey)||assets.find(a=>a.assetId===assetKey);
  if(target)select(target);else showOverview();
}catch(err){e.version.textContent='清单读取失败';e['gallery-empty'].hidden=false;e['gallery-empty'].textContent='素材清单读取失败：'+err.message;}
