#!/usr/bin/env bash
set -euo pipefail
pin=https://raw.githubusercontent.com/Ares-X/LonelySail/b270e3a6c52b9add60f51040ef9847a43adde294
mkdir -p game
if ! test -s original.glb; then curl -fsSL "$pin/art/studio/compass/v1/model.glb" -o original.glb; fi
for p in src/render/scene/{asset-gltf,gltf-resource}.js src/startup/cover-state.js; do curl -fsSL "$pin/$p" -o "game/${p##*/}"; done
OPENBLAS_NUM_THREADS=2 python build.py
node review-compass.cjs
