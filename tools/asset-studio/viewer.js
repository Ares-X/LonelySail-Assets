import { WebGPURenderer, Scene, Group, PerspectiveCamera, Color, HemisphereLight, DirectionalLight, Box3, Vector3, AnimationMixer, GridHelper, UnsignedByteType, RGBAFormat } from 'three/webgpu';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { parseGLTF, disposeGltfObject } from './gltf-resource.js';

const presets={day:[0xc8e4ff,0x635341,1.8,0xffe0ba,3,0x253238],moon:[0x7797d7,0x252a42,.65,0xb3cbff,1.3,0x101b2b],storm:[0xa5b4c6,0x4a4e52,.9,0xdbe7ef,1.5,0x30393f]};
const directions={iso:[1,.65,1],front:[0,0,1],side:[1,0,0],rear:[0,0,-1],top:[0,1,.0001]};
const maps=['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap','alphaMap','bumpMap','displacementMap','lightMap','clearcoatMap','clearcoatNormalMap','clearcoatRoughnessMap','transmissionMap','thicknessMap','sheenColorMap','sheenRoughnessMap','specularIntensityMap','specularColorMap','iridescenceMap','iridescenceThicknessMap','anisotropyMap'];
function abort(signal){if(signal.aborted)throw signal.reason;}
async function createRenderer(signal){
  if(!navigator.gpu)throw Error('此浏览器不支持 WebGPU；仍可查看参考图。');
  abort(signal);
  const renderer=new WebGPURenderer({antialias:true,alpha:false});
  // r187 installs an implicit WebGL fallback; opt out before init. Isolated Studio only.
  renderer._getFallback=null;
  try{
    await renderer.init();abort(signal);
    if(!renderer.backend.isWebGPUBackend)throw Error('未获得 WebGPU 后端。');
    return renderer;
  }catch(error){
    // dispose() waits for init; a rejected init can also reject disposal.
    await renderer.dispose().catch(()=>{});
    throw error;
  }
}
function lights(scene){
  const sky=new HemisphereLight(),key=new DirectionalLight(),rim=new DirectionalLight(0xaacbff,1);
  key.position.set(4,8,5);rim.position.set(-5,2,-3);scene.add(sky,key,rim);
  return which=>{
    const [s,g,ambient,k,intensity,bg]=presets[which];
    sky.color.setHex(s);sky.groundColor.setHex(g);sky.intensity=ambient;key.color.setHex(k);key.intensity=intensity;
    return bg;
  };
}
function mipBytes(w,h,bytesPerPixel,mipmaps){
  let sum=w*h*bytesPerPixel;
  while(mipmaps&&(w>1||h>1)){
    w=Math.max(1,Math.floor(w/2));h=Math.max(1,Math.floor(h/2));sum+=w*h*bytesPerPixel;
  }
  return sum;
}
function textureInfo(texture){
  const image=texture.image,w=image?.width??0,h=image?.height??0;
  let bytes=null;
  if(texture.isCompressedTexture&&texture.mipmaps?.length&&texture.mipmaps.every(m=>m.data?.byteLength!=null))
    bytes=texture.mipmaps.reduce((sum,m)=>sum+m.data.byteLength,0);
  else if(!texture.isCubeTexture&&!texture.isDataArrayTexture&&!texture.isData3DTexture&&
      texture.type===UnsignedByteType&&texture.format===RGBAFormat&&w>0&&h>0)
    bytes=mipBytes(w,h,4,texture.generateMipmaps);
  return {name:texture.name||'Texture',width:w,height:h,bytes,compressed:!!texture.isCompressedTexture,colorSpace:texture.colorSpace||'linear / data'};
}
function inspect(asset){
  const nodes=[],meshes=[],materials=[],materialIndex=new Map(),textures=new Map(),buffers=new Set(),lodGroups=[];
  let triangles=0;
  function addMaterial(material){
    if(materialIndex.has(material))return materialIndex.get(material);
    const index=materials.length;materialIndex.set(material,index);
    const channels=[];
    for(const channel of maps){
      const texture=material[channel];
      if(!texture?.isTexture)continue;
      if(!textures.has(texture))textures.set(texture,textureInfo(texture));
      channels.push({channel,...textures.get(texture)});
    }
    materials.push({material,label:material.name||'Material '+(index+1),type:material.type,
      color:material.color?.getHexString(),metalness:material.metalness,roughness:material.roughness,
      opacity:material.opacity,transparent:material.transparent,normalScale:material.normalScale?.toArray(),
      maps:channels,wireframe:material.wireframe});
    return index;
  }
  function visit(node,depth){
    if(node.isMesh||node.isGroup||node.isLOD){
      nodes.push({node,label:'  '.repeat(depth)+(node.name||node.type)+(node.isMesh?' · Mesh':''),visible:node.visible});
    }
    if(node.isLOD&&node.levels.length>1)lodGroups.push({node,levels:node.levels.map(l=>l.object.name||l.object.type)});
    if(node.isMesh){
      const g=node.geometry, count=(g.index?.count??g.attributes.position?.count??0)/3*(node.isInstancedMesh?node.count:1);
      triangles+=count;
      for(const attr of [g.index,...Object.values(g.attributes),...Object.values(g.morphAttributes).flat()]){
        const arr=attr?.isInterleavedBufferAttribute?attr.data.array:attr?.array;
        if(arr?.buffer)buffers.add(arr.buffer);
      }
      const indices=(Array.isArray(node.material)?node.material:[node.material]).map(addMaterial);
      meshes.push({node,visible:node.visible,triangles:count,materials:indices});
    }
    for(const child of node.children)visit(child,depth+1);
  }
  visit(asset.scene,0);
  const tx=[...textures.values()];
  return {nodes,meshes,materials,lodGroups,triangles,textureCount:tx.length,
    geometryBytes:[...buffers].reduce((n,b)=>n+b.byteLength,0),
    textureBytes:tx.reduce((n,t)=>n+(t.bytes??0),0),unknownTextures:tx.filter(t=>t.bytes===null).length};
}
async function loadSlot(url,signal){
  abort(signal);
  const response=await fetch(url,{signal});
  if(!response.ok)throw Error('模型读取失败 ('+response.status+')');
  const asset=await parseGLTF(await response.arrayBuffer(),MeshoptDecoder);
  try{
    abort(signal);asset.scene.updateMatrixWorld(true);
    const bounds=new Box3().setFromObject(asset.scene);
    if(bounds.isEmpty())throw Error('模型无可见网格');
    const size=bounds.getSize(new Vector3()),radius=size.length()/2;
    if(!(radius>0))throw Error('模型尺寸无效');
    // Translate only. No rescaling; comparison cameras use the larger bound.
    const root=new Group();root.add(asset.scene);
    root.position.copy(bounds.getCenter(new Vector3())).negate();
    const scene=new Scene(),light=lights(scene);
    scene.add(root);
    const step=10**Math.floor(Math.log10(radius)),grid=new GridHelper(step*20,20,0x48565a,0x333f43);
    grid.position.y=-size.y/2;scene.add(grid);
    const mixer=new AnimationMixer(asset.scene);
    const info=inspect(asset);
    return {asset,root,scene,grid,light,size,radius,info,mixer,action:null,
      dispose(){mixer.stopAllAction();mixer.uncacheRoot(asset.scene);disposeGltfObject(asset.scene);grid.geometry.dispose();grid.material.dispose();}};
  }catch(error){disposeGltfObject(asset.scene);throw error;}
}
function frameCamera(camera,radius,which='iso',target=new Vector3()){
  const vfov=camera.fov*Math.PI/180,hfov=2*Math.atan(Math.tan(vfov/2)*camera.aspect);
  const distance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.12;
  camera.near=radius/1000;camera.far=radius*100;camera.updateProjectionMatrix();
  camera.position.copy(target).addScaledVector(new Vector3(...directions[which]).normalize(),distance);camera.lookAt(target);
}
function blobFromCanvas(canvas,type='image/png'){
  return new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('无法读取渲染画面')),type));
}
function mib(value){return (value/1048576).toFixed(2)+' MiB';}
function slotSummary(slot){
  const info=slot.info;
  return {nodes:info.nodes.map(({label})=>label),materials:info.materials.map(({material,wireframe,...m})=>m),
    lodGroups:info.lodGroups.map(({node,levels})=>({name:node.name||'LOD',levels})),
    dimensions:slot.size.toArray(),triangles:Math.round(info.triangles),meshCount:info.meshes.length,
    textureCount:info.textureCount,textureBytes:info.textureBytes,unknownTextures:info.unknownTextures,geometryBytes:info.geometryBytes};
}
function statsText(slot){
  const i=slot.info;
  return Math.round(i.triangles).toLocaleString()+' 面 · '+i.meshes.length+' Mesh · '+i.materials.length+' 材质\n纹理估算 '+mib(i.textureBytes)+(i.unknownTextures?' + '+i.unknownTextures+' 个格式未知':'')+' · 几何 CPU buffers '+mib(i.geometryBytes);
}

export async function createViewer(host,urls,signal,onStats){
  const renderer=await createRenderer(signal);
  const slots=[];
  let controls,observer,disposed=false;
  const camera=new PerspectiveCamera(40,1,.01,1000),target=new Vector3();
  let width=1,height=1,radius=1,background=presets.day[5],gridVisible=true;
  function resize(){
    width=Math.max(host.clientWidth,2);height=Math.max(host.clientHeight,1);
    camera.aspect=Math.floor(width/slots.length)/height;camera.updateProjectionMatrix();
    renderer.setSize(width,height,false);
  }
  function dispose(){
    if(disposed)return;disposed=true;
    renderer.setAnimationLoop(null);observer?.disconnect();controls?.dispose();
    renderer.domElement.remove();
    for(const slot of slots)slot.dispose();
    return renderer.dispose();
  }
  try{
    // Sequential loading avoids competing GPU uploads and cleans each successful slot on error.
    for(const url of urls)slots.push(await loadSlot(url,signal));
    abort(signal);
    radius=Math.max(...slots.map(s=>s.radius));
    renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    host.append(renderer.domElement);
    controls=new OrbitControls(camera,renderer.domElement);
    controls.enableDamping=true;controls.minDistance=radius*.08;controls.maxDistance=radius*30;
    // Keep a comparison's two halves equal in logical pixels.
    resize();observer=new ResizeObserver(resize);observer.observe(host);
    function cameraView(which){
      controls.target.copy(target);frameCamera(camera,radius,which,controls.target);controls.update();
    }
    function light(which){
      for(const slot of slots)background=slot.light(which);
      renderer.setClearColor(new Color(background),1);
    }
    function wire(on){
      for(const slot of slots)for(const item of slot.info.materials){
        item.material.wireframe=on||item.wireframe;item.material.needsUpdate=true;
      }
    }
    function grid(on){gridVisible=on;for(const slot of slots)slot.grid.visible=on;}
    function play(index,on){
      const name=slots[0].asset.animations[index]?.name;
      for(const [i,slot] of slots.entries()){
        if(!on){if(slot.action)slot.action.paused=true;continue;}
        const clip=i===0?slot.asset.animations[index]:slot.asset.animations.find(c=>c.name===name);
        if(!clip){slot.action?.stop();slot.action=null;continue;}
        const next=slot.mixer.clipAction(clip);
        if(slot.action!==next){slot.action?.stop();slot.action=next;next.reset();}
        next.paused=false;next.play();
      }
    }
    function isolate(slotIndex,nodeIndex){
      const slot=slots[slotIndex];
      const chosen=slot.info.nodes[nodeIndex]?.node;
      const allowed=new Set();chosen?.traverse(n=>allowed.add(n));
      for(const item of slot.info.meshes)item.node.visible=item.visible&&(!chosen||allowed.has(item.node));
      const info=slot.info.meshes.filter(m=>m.node.visible);
      return {meshes:info.length,triangles:Math.round(info.reduce((sum,m)=>sum+m.triangles,0))};
    }
    function chooseLOD(slotIndex,groupIndex,level){
      const group=slots[slotIndex].info.lodGroups[groupIndex]?.node;
      if(!group)return;
      group.autoUpdate=level<0;
      if(level>=0)for(const [i,item] of group.levels.entries())item.object.visible=i===level;
    }
    function render(){
      // One canvas, one device, one camera, two disjoint viewports. Scene backgrounds
      // remain null: an opaque Scene.background would force-clear the other half.
      const calls=[];
      renderer.setScissorTest(slots.length>1);
      const pane=Math.floor(width/slots.length);
      for(const [i,slot] of slots.entries()){
        renderer.autoClear=i===0;
        renderer.setViewport(i*pane,0,pane,height);
        renderer.setScissor(i*pane,0,pane,height);
        renderer.render(slot.scene,camera);
        const info=renderer.info.render;
        calls.push(info.drawCalls??info.calls??null);
      }
      renderer.autoClear=true;renderer.setScissorTest(false);
      renderer.setViewport(0,0,width,height);
      return calls;
    }
    async function screenshot(){
      render();
      return blobFromCanvas(renderer.domElement);
    }
    light('day');cameraView('iso');grid(gridVisible);
    let last=performance.now(),windowStart=last,frames=0,calls=[];
    renderer.setAnimationLoop(()=>{
      if(disposed)return;
      const now=performance.now(),dt=Math.min((now-last)/1000,.1);last=now;
      for(const slot of slots)slot.mixer.update(dt);
      controls.update();calls=render();frames++;
      if(now-windowStart>=500){
        const fps=frames*1000/(now-windowStart);
        const labels=slots.map((s,i)=>(slots.length>1?(i===0?'A · ':'B · '):'')+statsText(s)+'\nDraw calls '+(calls[i]??'不可用'));
        onStats('WebGPU · '+fps.toFixed(0)+' FPS（整个预览）\n'+labels.join('\n\n'));
        frames=0;windowStart=now;
      }
    });
    return {dispose,cameraView,light,wire,grid,play,isolate,chooseLOD,screenshot,
      summaries:slots.map(slotSummary),clips:slots[0].asset.animations.map((clip,i)=>clip.name||'动画 '+(i+1))};
  }catch(error){await dispose();throw error;}
}

// Generate true GLB thumbnails sequentially with one small GPU context.
// The gallery owns cancellation; no frame loop, no server-side upload.
export async function renderThumbnails(entries,signal,onImage,onError){
  const renderer=await createRenderer(signal);
  renderer.setPixelRatio(1);renderer.setSize(320,200,false);
  const camera=new PerspectiveCamera(40,320/200,.01,1000);
  try{
    for(const entry of entries){
      abort(signal);
      let slot;
      try{
        slot=await loadSlot(entry.url,signal);slot.grid.visible=false;
        renderer.setClearColor(new Color(slot.light('day')),1);frameCamera(camera,slot.radius);
        renderer.render(slot.scene,camera);
        const blob=await blobFromCanvas(renderer.domElement,'image/webp');
        abort(signal);onImage(entry.id,blob);
      }catch(error){if(signal.aborted)throw signal.reason;onError(entry.id,error);}
      finally{slot?.dispose();}
    }
  }finally{await renderer.dispose();}
}
