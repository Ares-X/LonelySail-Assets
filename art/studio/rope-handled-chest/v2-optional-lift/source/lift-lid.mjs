/** Pass the loaded candidate's scene. Progress is preview-only, not player state. */
export function attachLiftLid(root) {
  const lid=root.getObjectByName('wooden_crate_02_lid');
  if (!lid?.getObjectByName('wooden_crate_02_lid_supports')) throw new Error('Use the v2-optional-lift chest GLB');
  const closed=lid.position.clone();
  return {
    setProgress(progress) {
      const phase=Math.min(1,Math.max(0,progress));
      lid.position.set(closed.x+.64*Math.max(0,phase*2-1),closed.y+.16*Math.min(1,phase*2),closed.z);
    },
    reset() { lid.position.copy(closed); }
  };
}
