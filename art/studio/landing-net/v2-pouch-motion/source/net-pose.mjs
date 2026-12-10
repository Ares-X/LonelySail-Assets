export function attachLandingNetPose(holder) {
  const bag=holder.getObjectByName('landing_net_bag');
  if (!bag?.morphTargetInfluences || bag.morphTargetInfluences.length!==2)
    throw Error('Use the validated landing-net morph asset');
  const initial=holder.position.clone();
  const rest=()=>{holder.position.copy(initial);bag.morphTargetInfluences.fill(0);};
  function setPose(lift,sag,trail) {
    const y=Math.max(0,lift);
    holder.position.copy(initial);
    holder.position.y+=y;
    const available=Math.max(0,Math.min(1,(y-.025)/.16));
    bag.morphTargetInfluences[0]=Math.max(0,Math.min(sag,available));
    bag.morphTargetInfluences[1]=Math.max(-.7,Math.min(.7,trail))*available;
  }
  return {setPose,rest};
}
