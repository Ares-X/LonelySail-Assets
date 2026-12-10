# #479 stern pennant staff · local optional fit

The exact [#479](https://github.com/Ares-X/LonelySail/pull/479) stock pennant floats 40.674 mm (model units) from the rest of the ship. The original v1 does too. A reed-thin aft staff has now been **newly authored**, not recovered from the scan. No default effect, animation, game integration or publish.

The removable socket is seated at X=.078, Z=-.424 in the real stock stern timber. A 93.44 mm tapered pole supports the unmodified gold hem with three lashings at its actual 3D edge. Stock positions, normals, UV, index order and original JPEG remain byte-identical. The new part uses UVs sampled from existing rail/cord materials, with one standard GLB primitive and no added texture or decoder. 10,184 bytes and 220 triangles added. Across 1,610 triangle candidates, only the socket’s genuine contact with stock rail and three lashings on the cloth are found (no contacts with the remainder of sail/rig). The geometry is static, not a dynamic collision or cloth demonstration.

## Verify/reproduce

Save the pinned original from `e3d3d4948bfb2b1f520699a84b633f49dbc98aed/art/studio/three-mast-ship/v2-static-exterior/model.glb` as `source.glb`; this path is relative to Ares-X/LonelySail on GitHub. `build.py` rejects input unless it matches `cbca11d438ef9d53dccdef118fca0c58165c89cc2846025f5836e1a6620bdf56`.

```sh
python -B build.py  # NumPy, SciPy, Pillow; writes prototype.glb and geometry-proof.json
LS_TEST_NODE_MODULES=/path/to/game/node_modules CHROMIUM_PATH=/path/to/chromium node verify.mjs
```

Use the verified stock asset by default. For this isolated variant only, an exclusively owned parsed geometry can replay the static rollback by calling `geometry.setDrawRange(0, mesh.userData.optionalSternPennantStaff.stockIndexCount)`; use `totalIndexCount` to show the optional fixture again. Do not use draw-range toggles to hide individual instances that share geometry. The stock rollback deliberately restores the stock floating flag, not a gameplay “unequip” action.

`preview-compare-close.png` and `preview-compare-whole.png` are the two actual-render proof images, not game frames. `render-proof.json` records the source and exact prototype hashes. Three r187/Chromium software WebGL2: three close azimuths and one full styling view, 1 draw throughout. Enabled candidate changed only the pole/hoist region; rollback was pixel-identical to original in all four views.

