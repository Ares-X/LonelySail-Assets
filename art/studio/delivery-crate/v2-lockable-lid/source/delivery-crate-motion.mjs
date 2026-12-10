// Pass the exact loaded crate node (for example, the "交接木箱" berth slot).
// The caller owns game input, frame updates, and model lifetime.
export function bindDeliveryCrate(root) {
  const lid = root.getObjectByName('delivery_lid_pivot');
  const slide = root.getObjectByName('delivery_latch_slide');
  if (!lid || !slide || slide.parent !== lid) throw new Error('This GLB has no delivery-crate rig');
  const rest = slide.position.y, closed = lid.rotation.x;
  let lift = 0, angle = 0;
  const stop = (-100 * Math.PI) / 180;
  function apply() {
    slide.position.y = rest + .05 * lift;
    lid.rotation.x = closed + stop * angle;
  }
  function step(seconds, open) {
    let t = Math.max(0, seconds);
    if (open) {
      const lifting = Math.min(t, (1 - lift) * .22);
      lift = Math.min(1, lift + lifting / .22); t -= lifting;
      if (lift > 1 - 1e-8) lift = 1;
      angle = Math.min(1, angle + t / .72);
    } else {
      const falling = Math.min(t, angle * .72);
      angle = Math.max(0, angle - falling / .72); t -= falling;
      if (angle < 1e-8) angle = 0;
      lift = Math.max(0, lift - t / .22);
    }
    apply();
  }
  function reset() { lift = angle = 0; apply(); }
  return {step, reset};
}
