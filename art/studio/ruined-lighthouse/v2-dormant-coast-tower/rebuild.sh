#!/usr/bin/env bash
set -euo pipefail
pin=https://raw.githubusercontent.com/Ares-X/LonelySail/b270e3a6c52b9add60f51040ef9847a43adde294
mkdir -p game
test -s original.glb || curl -fsSL "$pin/art/studio/ruined-lighthouse/v1/model.glb" -o original.glb
for p in src/render/scene/{asset-gltf,gltf-resource}.js src/startup/cover-state.js; do curl -fsSL "$pin/$p" -o "game/${p##*/}"; done
node decode-source.cjs
OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=2 blender -b -t 3 --factory-startup --python-exit-code 3 --python decimate.py
OPENBLAS_NUM_THREADS=2 python build.py
OPENBLAS_NUM_THREADS=2 python geometry-check.py
node qualify-lighthouse.cjs
