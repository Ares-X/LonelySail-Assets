
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const W=496,H=340;
const s=new T.Scene(), lamp=new T.DirectionalLight(0xffefce,2.2);
lamp.position.set(.9,1.2,-.7);s.add(new T.HemisphereLight(0xe0eeff,0xa99d8c,1.65),lamp);
const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(W,H,false);
r.toneMapping=T.ACESFilmicToneMapping;r.setClearColor(0xd6e1e6,1);
const gl=r.getContext(), check=(x,y)=>{if(!x)throw new Error(y)};
const read=async name=>{const x=await fetch('/'+name);check(x.ok,'Unavailable '+name);return new GLTFLoader().parseAsync(await x.arrayBuffer(),'');};
const mesh=o=>{let m;o.traverse(o=>{if(o.isMesh)m=o});return m;};
function sample(root,camera){
 s.add(root);r.render(s,camera);
 const pix=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,pix);
 check(gl.getError()===gl.NO_ERROR,'actual WebGL staff inspection failed');root.removeFromParent();
 return{pix,calls:r.info.render.calls,faces:r.info.render.triangles};
}
function diff(a,b){
 let n=0,left=W,right=-1,top=H,bottom=-1;
 for(let i=0;i<a.length;i+=4){
  if(a[i]===b[i]&&a[i+1]===b[i+1]&&a[i+2]===b[i+2]&&a[i+3]===b[i+3])continue;
  n++;const x=(i/4)%W,y=H-1-Math.floor(i/4/W);
  left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);
 }
 return {changedPixels:n,bounds:n?[left,top,right,bottom]:null};
}
const views=[
  {a:0,c:[.048,-.108,-.397],scale:.110,key:'Starboard close: timber seat and gold hem'},
  {a:315,c:[.044,-.108,-.394],scale:.112,key:'Starboard aft oblique: new staff clear of cloth'},
  {a:285,c:[.046,-.114,-.389],scale:.109,key:'Stern oblique: fixed height and lashing'},
  {a:332,c:[0,-.006,0],scale:.54,key:'Whole model: original sail layout and gold cloth'},
 ];
const run=async()=>{
 const [old,add]=await Promise.all(['source.glb','prototype.glb'].map(read));
 const {geometry:g,userData:d}=mesh(add.scene), slot=d.optionalSternPennantStaff;
 check(slot.version===1&&slot.stockIndexCount===mesh(old.scene).geometry.index.count&&slot.totalIndexCount===g.index.count,'count/ownership disagreement');
 const tags=['Exact #479 stock','Optional newly authored staff','Removable fixture disabled'];
 const canvas=document.createElement('canvas');canvas.width=W*3;canvas.height=(H+24)*views.length+26;
 const ctx=canvas.getContext('2d');ctx.fillStyle='#ecf0f1';ctx.fillRect(0,0,canvas.width,canvas.height);
 ctx.fillStyle='#304353';ctx.font='bold 15px sans-serif';tags.forEach((t,x)=>ctx.fillText(t,x*W+12,18));
 const tile=document.createElement('canvas');tile.width=W;tile.height=H;const t=tile.getContext('2d');
 const proof=[];
 for(const [row,v] of views.entries()){
  const [x0,y0,z0]=v.c,a=T.MathUtils.degToRad(v.a),h=v.scale,w=W/H*h;
  const c=new T.OrthographicCamera(-w,w,h,-h,.001,12);
  c.position.set(x0+1.8*Math.cos(a),y0+.11,z0+1.8*Math.sin(a));c.lookAt(x0,y0,z0);
  const original=sample(old.scene,c);
  g.setDrawRange(0,slot.totalIndexCount);const candidate=sample(add.scene,c);
  g.setDrawRange(0,slot.stockIndexCount);const reverted=sample(add.scene,c);
  g.setDrawRange(0,slot.totalIndexCount);const restoredStaff=sample(add.scene,c);
  const changed=diff(original.pix,candidate.pix);
  const rolledBack=diff(original.pix,reverted.pix);
  check(changed.changedPixels>0&&rolledBack.changedPixels===0&&diff(restoredStaff.pix,candidate.pix).changedPixels===0,'Fixture not visible or cleanly reversible');
  check([original,candidate,reverted].every(x=>x.calls===1)&&original.faces===109982&&candidate.faces===110202&&reverted.faces===109982,'Unexpected draw/triangle budget');
  for(const [col,p] of [original,candidate,reverted].entries()){
   const off=new Uint8ClampedArray(p.pix.length);
   for(let y=0;y<H;y++)off.set(p.pix.subarray(y*W*4,(y+1)*W*4),(H-1-y)*W*4);
   t.putImageData(new ImageData(off,W,H),0,0);ctx.drawImage(tile,col*W,26+row*(H+24));
  }
  ctx.fillText(v.key,12,26+row*(H+24)+H+17);
  proof.push({view:v.a,calls:1,stock:original.faces,prototype:candidate.faces,removed:reverted.faces,changed,rolledBack});
 }
 const preview=(start,count)=>{
  const proofCanvas=document.createElement('canvas'), top=26, rowHeight=H+24;
  proofCanvas.width=canvas.width;proofCanvas.height=top+count*rowHeight;
  const proofContext=proofCanvas.getContext('2d');
  proofContext.drawImage(canvas,0,0,canvas.width,top,0,0,canvas.width,top);
  proofContext.drawImage(canvas,0,top+start*rowHeight,canvas.width,count*rowHeight,0,top,canvas.width,count*rowHeight);
  return proofCanvas.toDataURL('image/png').split(',')[1];
 };
 const png=canvas.toDataURL('image/png').split(',')[1], glVersion=gl.getParameter(gl.VERSION);
 const closePNG=preview(0,3), wholePNG=preview(3,1);
 r.dispose();return {png,closePNG,wholePNG,proof,gl:glVersion,three:T.REVISION};
};
window.shipQC=run();
