#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=2
: "${LS_RUNTIME_ROOT:?Set to pinned toolchain project with installed Three r187, esbuild and playwright-core.}"
pin=b270e3a6c52b9add60f51040ef9847a43adde294
base=https://raw.githubusercontent.com/Ares-X/LonelySail/$pin
fetch() {
 if [ -n "${LS_PIN_CHECKOUT:-}" ]; then
  test "$(git -C "$LS_PIN_CHECKOUT" rev-parse HEAD)" = "$pin"
  cp "$LS_PIN_CHECKOUT/$1" "$2"
 else curl -fsSL "$base/$1" -o "$2"; fi
}
if [ ! -e original.glb ]; then fetch art/studio/cthulhu-statue/v1/model.glb original.glb; fi
mkdir -p game
for f in asset-gltf gltf-resource; do fetch "src/render/scene/$f.js" "game/$f.js"; done
fetch src/startup/cover-state.js game/cover-state.js
node decode-source.cjs
blender -b -t 2 --python-exit-code 1 --python decimate.py
python build.py
python geometry-check.py
node qualify-tablet.cjs
if [ -n "${LS_PIN_CHECKOUT:-}" ]; then python identity-check.py "$LS_PIN_CHECKOUT"; fi
