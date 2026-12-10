import {Group} from 'three';
import {createDeepSeaFish} from './animate.mjs';

/** Optional only for #451's Deep Sea Fish pair; never selects tiers for arbitrary models. */
export function createDeepSeaFishLOD(acquire, {
  lengthMeters = 1, phaseSeconds = 0, farAtPx = 64, nearAtPx = 96,
  castShadow = false, receiveShadow = false, layersMask = 1,
} = {}) {
  if (typeof acquire !== 'function') throw new TypeError('Expected a tier lease loader');
  if (!Number.isFinite(lengthMeters) || lengthMeters <= 0 || !Number.isFinite(phaseSeconds) ||
      !Number.isFinite(farAtPx) || farAtPx <= 0 || !Number.isFinite(nearAtPx) || nearAtPx <= farAtPx ||
      !Number.isInteger(layersMask) || layersMask < -2147483648 || layersMask > 4294967295)
    throw new RangeError('Invalid fish scale, phase, thresholds, or render layer');

  const root = new Group();
  root.name = 'DeepSeaFishLODRoot';
  let active = null, pending = null, wanted = 'near';
  let elapsed = phaseSeconds, speed = 1, error = null, cleanupError = null, disposed = false;
  const snapshot = () => ({
    tier: active?.tier ?? null, desiredTier: wanted, pendingTier: pending?.tier ?? null,
    phaseSeconds: active?.fish.action.time ?? elapsed, error, cleanupError, disposed,
  });
  const release = lease => {
    try { lease?.release(); } catch (e) { cleanupError = e; }
  };
  const retire = slot => {
    if (!slot) return;
    try { slot.fish.dispose(); } catch (e) { cleanupError = e; }
    finally { release(slot.lease); }
  };
  const cancelPending = () => {
    const old = pending;
    pending = null; // Invalidated before synchronous AbortSignal listeners.
    old?.controller.abort();
  };

  function loadWanted() {
    if (disposed || pending || active?.tier === wanted) return;
    const req = {tier: wanted, controller: new AbortController(), task: null};
    pending = req;
    error = null;
    const valid = () => !disposed && pending === req && wanted === req.tier;
    req.task = (async () => {
      let lease = null, fish = null;
      try {
        await Promise.resolve(); // User loader never re-enters before request is recorded.
        if (!valid()) return;
        lease = await acquire(req.tier, {signal: req.controller.signal});
        if (!lease || typeof lease.release !== 'function' || !lease.gltf)
          throw new TypeError('A fish lease must provide gltf and an independent release()');
        if (!valid()) return; // Even a loader ignoring abort must surrender its lease.
        const clip = lease.gltf.animations?.find(a => a.name === 'Swim');
        if (!clip || !Number.isFinite(clip.duration) || clip.duration <= 0 ||
            (active && clip.duration !== active.fish.action.getClip().duration))
          throw new Error('The verified near/far Swim clip durations must agree');

        fish = createDeepSeaFish(lease.gltf, {lengthMeters});
        fish.root.traverse(o => { o.layers.mask = layersMask; });
        fish.skin.castShadow = castShadow;
        fish.skin.receiveShadow = receiveShadow;
        // Stage hidden. Both visibility changes happen without an await; the
        // old model remains visible even during the new child's "added" event.
        fish.root.visible = false;
        root.add(fish.root);
        if (!valid()) return;
        // Even a synchronous "added" observer could advance the old actor.
        // Sample now, immediately before committing, and pose the new actor.
        const phase = active?.fish.action.time ?? elapsed;
        fish.action.time = (phase % clip.duration + clip.duration) % clip.duration;
        fish.update(0, speed);
        const previous = active;
        active = {tier: req.tier, fish, lease};
        fish = null;
        lease = null;
        if (previous) previous.fish.root.visible = false;
        active.fish.root.visible = true;
        root.updateWorldMatrix(true, true);
        retire(previous);
      } catch (e) {
        if (valid()) error = e;
      } finally {
        if (fish) {
          try { fish.dispose(); } catch (e) { cleanupError = e; }
        }
        release(lease);
        if (pending === req) pending = null;
      }
    })();
  }

  function setProjectedSize(lengthPx, {pinNear = false} = {}) {
    if (!Number.isFinite(lengthPx) || lengthPx < 0) throw new RangeError('Expected projected fish length in CSS pixels');
    if (disposed) return;
    const next = pinNear || lengthPx >= nearAtPx ? 'near' : lengthPx <= farAtPx ? 'far' : wanted;
    if (next === wanted) return; // Errors do not retry every rendered frame.
    wanted = next;
    error = null;
    cancelPending();
    loadWanted();
  }

  function update(dt, rate = 1) {
    if (!Number.isFinite(dt) || dt < 0 || !Number.isFinite(rate) || rate < 0 || !Number.isFinite(dt * rate))
      throw new RangeError('Invalid fish time step');
    if (disposed) return;
    speed = rate;
    if (active) active.fish.update(dt, rate);
    else {
      const next = elapsed + dt * rate;
      if (!Number.isFinite(next)) throw new RangeError('Invalid elapsed fish phase');
      elapsed = next;
    }
  }

  function retry() {
    if (!disposed && error) loadWanted();
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    cancelPending();
    const old = active;
    if (old) elapsed = old.fish.action.time;
    active = null;
    retire(old);
    root.removeFromParent();
  }

  loadWanted();
  return {
    root, setProjectedSize, update, retry, dispose,
    get status() { return snapshot(); },
    // Snapshot only; an intervening request has its own promise.
    whenSettled() { return pending?.task ?? Promise.resolve(); },
  };
}
