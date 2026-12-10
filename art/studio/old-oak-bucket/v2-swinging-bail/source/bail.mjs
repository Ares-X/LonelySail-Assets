export function attachOakBucketBail(scene) {
  const root = scene?.getObjectByName('OakBucket');
  const pin = root?.getObjectByName('IronBailPivot');
  if (!pin || String(pin.userData.relativeAxis) !== '1,0,0' ||
      pin.userData.previewDegrees !== 50) {
    throw new TypeError('Expected the independent iron bail on the optional oak bucket');
  }
  const start = pin.rotation.x;
  let active = true;
  return {
    setAngle(degrees) {
      if (!active) throw new Error('Bucket controller is disposed');
      if (!Number.isFinite(degrees)) throw new RangeError('Angle must be finite');
      const n = Math.min(50, Math.max(-50, degrees));
      pin.rotation.x = start + n * Math.PI / 180;
      return n;
    },
    dispose() {
      if (!active) return;
      pin.rotation.x = start;
      active = false;
    },
  };
}
