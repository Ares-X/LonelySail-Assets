#!/usr/bin/env bash
set -euo pipefail
B=https://raw.githubusercontent.com/Ares-X/LonelySail/b270e3a6c52b9add60f51040ef9847a43adde294
mkdir -p game
if ! test -s original.glb; then curl -fsSL "$B/art/studio/sextant/v1/model.glb" -o original.glb; fi
cp original.glb game/model.glb
for x in src/render/scene/{asset-gltf,gltf-resource}.js src/startup/cover-state.js; do curl -fsSL "$B/$x" -o "game/${x##*/}"; done
OPENBLAS_NUM_THREADS=2 python optimize-static.py 2048 1024 512 model.glb
OPENBLAS_NUM_THREADS=2 python optimize-static.py 1024 768 512 small.glb
OPENBLAS_NUM_THREADS=2 python inspect-source.py
OPENBLAS_NUM_THREADS=2 python instrument-geometry-audit.py
node qualify-static.cjs
