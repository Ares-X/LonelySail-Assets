import {Color} from 'three';
const validHex=h=>h===null||typeof h==='string'&&/^#[0-9a-f]{6}$/i.test(h);
export function createStarterSloopLook(gltf) {
 const root=gltf.scene.clone(true);
 const channels={hull:[],sail:[]},parts={};
 const mats=new Set(),cloth=[];
 root.traverse(o=>{
  if(o.userData.partId)parts[o.userData.partId]=o;
  if(!o.isMesh)return;
  const k=o.material.name.startsWith('Paint_Sail_')?'sail':o.material.name.startsWith('Paint_Hull_')?'hull':null;
  if(k){
   o.material=o.material.clone();
   mats.add(o.material);channels[k].push({material:o.material,original:o.material.color.clone()});
  }
  if(o.morphTargetDictionary?.WindPort!==undefined&&o.morphTargetDictionary?.WindStarboard!==undefined)cloth.push(o);
 });
 if(channels.hull.length!==1||channels.sail.length!==1||cloth.length!==3||!parts['deck.cargo.barrel'])throw new Error('unexpected starter sloop roles');
 const barrel=parts['deck.cargo.barrel']; const barrelParent=barrel.parent;
 let wind=0;
 function setPaint({hull=null,sail=null}={}){
  if(!validHex(hull)||!validHex(sail))throw new Error('Expected #RRGGBB or null');
  for(const [key,value]of Object.entries({hull,sail}))for(const e of channels[key]){
   e.material.color.copy(e.original);if(value)e.material.color.multiply(new Color(value)).multiplyScalar(1.7);
  }
 }
 function setCargoVisible(show) {if(show){if(barrel.parent!==barrelParent)barrelParent.add(barrel);}else barrel.removeFromParent();}
 function setAcrossWind(mps,seconds=1/60){
  if(!Number.isFinite(mps)||!Number.isFinite(seconds)||seconds<0)throw new Error('Expected finite across-wind / time');
  wind+=(Math.tanh(mps/11)-wind)*(-Math.expm1(-Math.min(.125,seconds)*7.3));
  for(const o of cloth){
   o.morphTargetInfluences[o.morphTargetDictionary.WindPort]=Math.max(0,wind);
   o.morphTargetInfluences[o.morphTargetDictionary.WindStarboard]=Math.max(0,-wind);
  }
  return wind;
 }
 function dispose(){for(const m of mats)m.dispose();root.removeFromParent();}
 return {root,setPaint,setCargoVisible,setAcrossWind,parts,cloth,dispose};
}
