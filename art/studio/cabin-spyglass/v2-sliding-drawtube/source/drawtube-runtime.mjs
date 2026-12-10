const MAX_TRAVEL_M = 0.020;

/** Drive the internal drawtube of the standalone studio asset, not the stock voyage VAO. */
export function attachCabinSpyglass(modelRoot) {
  const mount = modelRoot?.getObjectByName('CabinSpyglass');
  const tube = mount?.children.find(node => node.name === 'InnerDrawtube');
  const base = mount?.children.find(node => node.name === 'FixedBody');
  const axis = tube?.userData.axis;
  if (!base || !tube || !Array.isArray(axis) || axis.length !== 3 ||
      axis[0] !== 1 || axis[1] !== 0 || axis[2] !== 0) {
    throw new TypeError('Expected the standalone cabin spyglass with a +X drawtube');
  }
  const initial = tube.position.x;
  let released = false;
  const setExtensionMeters = (meters) => {
    if (released) throw new Error('Drawtube preview is disposed');
    if (!Number.isFinite(meters)) throw new RangeError('Extension must be finite');
    const travel = Math.min(MAX_TRAVEL_M, Math.max(0, meters));
    tube.position.x = initial + travel;
    return travel;
  };
  return {
    maxExtensionMeters: MAX_TRAVEL_M,
    setExtensionMeters,
    dispose() {
      if (released) return;
      tube.position.x = initial;
      released = true;
    },
  };
}
