// The caller supplies a cloned instance and owns the pickup interaction.
export function bindSpyglassTelescope(root) {
  const telescope = root.getObjectByName('Spyglass_Telescope');
  if (!telescope) throw Error('Missing Spyglass_Telescope');
  const y = telescope.position.y;
  return {
    setLift(m) {
      if (!Number.isFinite(m)) throw TypeError('Lift must be finite');
      telescope.position.y = y + Math.max(0, Math.min(.08, m));
      telescope.updateMatrixWorld(true);
    },
    reset() { telescope.position.y = y; telescope.updateMatrixWorld(true); },
  };
}
