// Owns only the authored lid transform. Host must invalidate its works shadow
// when revision changes; changing the caster's position does not change slot count.
export function bindOakBarrelLift(root, invalidateWorksShadow) {
 if (typeof invalidateWorksShadow !== 'function') throw new TypeError('Pass the works-shadow invalidator');
 const matches=[];
 root.traverse(node=>{if(node.isMesh&&node.name==='Barrel_LiftOff_Lid')matches.push(node)});
 if(matches.length!==1)throw new Error('Expected one authored barrel lift lid');
 const [lid]=matches,rest=lid.position.y,max=.22,speed=.55;
 let height=0,target=0,revision=0,disposed=false;
 function put(value) {
  if(value===height)return false;
  height=value;lid.position.y=rest+height;lid.updateMatrix();
  invalidateWorksShadow(++revision);
  return true;
 }
 return {
  get height(){return height},get revision(){return revision},
  setOpen(open){if(!disposed)target=open?max:0;},
  advance(dt){
   if(disposed||!Number.isFinite(dt)||dt<=0)return false;
   const step=speed*dt,delta=target-height;
   return put(Math.abs(delta)<=step?target:height+Math.sign(delta)*step);
  },
  dispose(){if(disposed)return;disposed=true;put(0);}
 };
}
