#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=2
: "${LS_RUNTIME_ROOT:?Set to project tree with Three r187 and, for QA, esbuild/playwright-core.}"
pin=b270e3a6c52b9add60f51040ef9847a43adde294
base=https://raw.githubusercontent.com/Ares-X/LonelySail/$pin
fetch() {
 if [ -n "${LS_PIN_CHECKOUT:-}" ]; then
  test "$(git -C "$LS_PIN_CHECKOUT" rev-parse HEAD)" = "$pin"
  cp "$LS_PIN_CHECKOUT/$1" "$2"
 else curl -fsSL "$base/$1" -o "$2"; fi
}
if [ ! -e original.glb ]; then fetch art/studio/gothic-church/v1/model.glb original.glb; fi
mkdir -p game
for f in asset-gltf gltf-resource; do fetch "src/render/scene/$f.js" "game/$f.js"; done
fetch src/startup/cover-state.js game/cover-state.js
node decode-source.cjs
cp source-geometry.glb detail-geometry.glb
blender -b -t 2 --python-exit-code 1 --python decimate.py
python build.py
python audit-source.py
python geometry-check.py
node qualify-church.cjs
python measure-lod-photo.py
