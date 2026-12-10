// Bind on an instance cloned from this asset GLB. Material and geometry may be shared.
export function bindTopApple(root) {
  const found=[];
  root.traverse(o=>{ if(o.isMesh && /^ProduceCrate_TopApple$/.test(o.name)) found.push(o); });
  if(found.length!==1) throw new Error('Expected exactly one separable top apple');
  const apple=found[0], rest=apple.position.clone();
  let lift=0, disposed=false;
  // GLB is authored at metre scale. Apply along the asset root's +Y, even if parent nodes have been reparented.
  const baseRoot=apple.parent.localToWorld(rest.clone());
  root.worldToLocal(baseRoot);
  return Object.freeze({
    setLift(meters) {
      if(disposed) throw new Error('Top apple binding disposed');
      if(!Number.isFinite(meters)) throw new TypeError('Expected a finite lift in metres');
      lift=Math.max(0,Math.min(.2,meters));
      if(lift===0) apple.position.copy(rest);
      else {
        const pos=baseRoot.clone();pos.y+=lift;
        root.localToWorld(pos);
        apple.position.copy(apple.parent.worldToLocal(pos));
      }
      apple.updateMatrixWorld(true);
      return lift;
    },
    get lift(){ return lift; },
    dispose(){ apple.position.copy(rest);apple.updateMatrixWorld(true);lift=0;disposed=true; }
  });
}
