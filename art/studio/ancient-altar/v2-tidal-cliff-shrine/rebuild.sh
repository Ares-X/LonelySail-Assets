#!/usr/bin/env bash
# Copy these scripts into an isolated scratch folder; do not run in the catalog directory.
set -euo pipefail
Q=b270e3a6c52b9add60f51040ef9847a43adde294
base="https://raw.githubusercontent.com/Ares-X/LonelySail/$Q"
mkdir -p game
if ! test -f original.glb; then curl -fLsS "$base/art/studio/ancient-altar/v1/model.glb" -o original.glb; fi
for p in src/render/scene/asset-gltf.js src/render/scene/gltf-resource.js src/startup/cover-state.js; do
 curl -fLsS "$base/$p" -o "game/${p##*/}"
done
sha256sum -c <<'LIST'
b92c1b3c9de572bc00df1ade5ba26fc5af05cefa27b0a174ac439419b0bbe1f2  game/asset-gltf.js
e9383a4b57e31410303c7a9d33725907482ace9c9050c5f0e903a4c5f1ace057  game/gltf-resource.js
ce0d80bdc09f22ba1fc82b288968ecb6555e8edbc79f1ad542b9bc91ac483db8  game/cover-state.js
LIST
node decode-source.cjs
python foliage-mask.py
OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=2 blender -b -t 3 --factory-startup --python-exit-code 3 --python decimate.py
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python build.py
OPENBLAS_NUM_THREADS=2 python geometry-probe.py > geometry-proof.json
OPENBLAS_NUM_THREADS=2 python exterior-probe.py
node test-mount.mjs
node test-game-loader.cjs
node review-shrine.cjs
