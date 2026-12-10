# 浅帆三桅船 / v2-static-exterior

《孤帆》素材工作室的静态外观候选。原模型是浅色帆布、开敞中段和细索的三桅轮廓，不是黑珍珠、开局小船或双桅船。只用作远处环境船的外观参考，不据此设定船种、商船航线、可登船甲板或正式玩法。

保留 [三帆船 v1](../v1/) 原配色和造型。源 `art/studio/three-mast-ship/v1/model.glb`，基准 `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `005c9995e1b887e28f6833788c4504734e3da9c9ddfcd3fc400941b9080d5058`。

| | 三角面 | GLB 字节 | 颜色图 |
|---|---:|---:|---|
| v1 | 931,450 | 6,462,284 | 4096² |
| v2 | 109,982 | 4,119,616 | 1024² |

单材质、单图元普通自包含 GLB，不需 Meshopt/Draco、外部图或运行时生成。保持 +Y 向上、+Z 船首，原点与 v1 一致；制作尺寸约宽 0.377m、高 0.892m、长 0.979m。可视比例、水线、足底、阴影、水动力和航向都需要另行接入；此包未提供相关规则或自动 LOD。

## 保留细轮廓，不做假拆件

原模型是一个 GLB primitive、26 个按位置焊接后的连通域。最大连通域横跨船身和上部索桅，不把导出网格硬说成已经分离的独立帆、桅、绳。预处理按实际连通域和 UV 边界分别归组，不把近接的帆边或细绳焊成一个部件；先做有界几何归组，再减掉多余外观密度。通过原几何多角度视线提取可见桅尖、帆边、细索和船身外缘，在减面阶段保留锁定点。近看仍可发现绳索/小件简化，不用于英雄船特写。

## 复现

Blender 4.3.2 / glTF I/O 4.3.47、Python（NumPy、SciPy、Pillow 13.0.0）、Node 24 / Three r187 / esbuild 0.28.2 / playwright-core 1.65.2。下面的操作读取确切原件，验证使用该版本实际游戏加载器文件。

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
export PYTHONDONTWRITEBYTECODE=1
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/three-mast-ship/v1/model.glb" > work/source.glb
build() {
  d=$1
  mkdir -p "$d"
  node source/unpack.mjs work/source.glb "$d/expanded.glb"
  blender -t 2 -b --python-exit-code 1 --python source/protect_rig.py -- "$d/expanded.glb" "$d/outline.npy"
  python source/precluster.py "$d/expanded.glb" "$d/clustered.glb" --edges "$d/outline.npy"
  python source/resize.py "$d/clustered.glb" "$d/sized.glb" --size 1024
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- "$d/sized.glb" "$d/outline.npy" "$d/model.glb" --triangles 110000
}
build work/A
build work/B
cmp work/A/model.glb work/B/model.glb
cmp work/A/model.build.json work/B/model.build.json
cp work/A/model.glb work/A/model.build.json .
blender -t 2 -b --python-exit-code 1 --python source/audit.py -- work/A/expanded.glb model.glb geometry-qa.json
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb work/results "$GAME"
python source/compose.py work/results . --rebuild work/B
```

## 验收

- `preview.webp` 为优化候选实渲。 `preview-compare.webp` 为同机位近看整船和帆索裁切，`preview-distance.webp` 是保持比例、距离和独立测试氛围的远景对照。不是游戏内画面。
- 六机位实际几何轮廓检测，最差索桅区域精确重合约 99.00%；在约 2.4mm 作业网格误差内，原先细线覆盖最少保留 99.89%。三个原桅柱走廊的 158、278、142 条可见行全部保留；已锁定的 30,255 个坐标在末次减面后逐点保留，不把这些数据当作动画或可受力证明。
- 实际 Chromium 同机位 WebGL2 对照中，七个整船轮廓测试最小约 99.18%，模拟远景约 99.23%。原配色、同观察位置与曝光保持；轮廓测量不是游戏画质或真实设备帧率测试。
- 原版通过实际游戏加载器会报缺少 Meshopt，本版无须改项目依赖。两个实例分别加载并清理，一个实例释放后不影响另一份；前置/网络请求取消通过。从固定原件独立复跑后，交付 GLB 与构建证据均逐字节一致。没有实测海面、玩法、实际设备帧率或生产。
