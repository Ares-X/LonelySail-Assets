const OPEN_LATCH_DEG = 30;
const MAX_LID_DEG = 102;
const RAD = Math.PI / 180;
const RELEASE = [[0,0],[-1,0],[-1,2],[-1,4],[-1,6],[-2,6],[-2,8],[-3,8],[-4,8],[-5,8],[-6,8],[-7,8],[-8,8],[-9,8],[-10,8],[-11,8],[-12,8],[-13,8],[-14,8],[-15,8],[-16,8],[-17,8],[-18,8],[-19,8],[-20,8],[-21,8],[-22,8],[-23,8],[-24,8],[-25,8],[-26,8],[-27,8],[-28,8],[-29,8],[-30,8]];
const STATES = new Set(['latched', 'released', 'open']);

/** Local Studio motion for the exact authored delivery crate. No gameplay or renderer changes. */
export function attachDeliveryCrate(scene, { openAngle = 86 } = {}) {
  const root = scene?.getObjectByName('DeliveryCrate');
  const lid = root?.getObjectByName('RearLidHinge');
  const latch = lid?.getObjectByName('FrontLatchPin');
  const valid = (o) => o?.userData.openingSign === -1 &&
    String(o.userData.axis) === '1,0,0';
  if (!valid(lid) || !valid(latch)) throw new TypeError('Expected versioned delivery crate pivots');
  if (!Number.isFinite(openAngle) || openAngle <= 0 || openAngle > MAX_LID_DEG) {
    throw new RangeError('Open angle must be between 0 and 102 degrees');
  }
  const base = [lid.rotation.x, latch.rotation.x, latch.position.z];
  let target = 'latched', lidAngle = 0, latchAngle = 0, disposed = false;
  const commit = () => {
    lid.rotation.x = base[0] - lidAngle * RAD;
    const u = latchAngle / OPEN_LATCH_DEG * (RELEASE.length - 1);
    const i = Math.min(RELEASE.length - 2, Math.floor(u));
    const t = u - i;
    const [a, z] = RELEASE[i], [b, w] = RELEASE[i + 1];
    latch.rotation.x = base[1] + (a + (b - a) * t) * RAD;
    latch.position.z = base[2] + (z + (w - z) * t) / 1000;
  };
  const live = () => { if (disposed) throw new Error('Delivery crate preview is disposed'); };
  return {
    get state() { return { target, lidAngle, latchAngle }; },
    setTarget(state) {
      live();
      if (!STATES.has(state)) throw new RangeError('Unknown delivery crate state');
      target = state;
    },
    update(seconds) {
      live();
      if (!Number.isFinite(seconds) || seconds < 0) throw new RangeError('Invalid frame time');
      let left = Math.min(seconds, .25);
      // First bring a raised lid down before touching the release, even on a reversal.
      const nextLid = target === 'open' ? openAngle : 0;
      const nextLatch = target === 'latched' ? 0 : OPEN_LATCH_DEG;
      const approach = (from, to, rate) => {
        const remaining = Math.abs(to - from) / rate;
        if (remaining <= left) { left -= remaining; return to; }
        const value = from + Math.sign(to - from) * left * rate;
        left = 0;
        return value;
      };
      if (nextLid < lidAngle) lidAngle = approach(lidAngle, nextLid, 98);
      if (lidAngle === 0) latchAngle = approach(latchAngle, nextLatch, 130);
      if (latchAngle === OPEN_LATCH_DEG && nextLid > lidAngle) {
        lidAngle = approach(lidAngle, nextLid, 84);
      }
      commit();
      return this.state;
    },
    dispose() {
      if (disposed) return;
      lidAngle = latchAngle = 0;
      commit();
      disposed = true;
    },
  };
}
