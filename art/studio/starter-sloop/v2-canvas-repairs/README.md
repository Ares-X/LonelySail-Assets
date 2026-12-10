# 开局破帆小船 · 修补布随风贴合

这是素材草稿 [#452](https://github.com/Ares-X/LonelySail/pull/452) 的**帆布动画窄修版**。旧帆偏风时，形变各自计算，补布会吃进主帆或局部浮开，边缘看起来少了一角。新版本按原来的布面、正反面和垫高位置，让补布和缝线一起跟着主帆形变。没有补掉原来的帆洞。

- 原草稿 GLB SHA-256 `41034c6c1c1a4d38b0ea2ceb030ad41717e442c4682e6397b9268c86228e0b2f`，来自 #452 头 `c075ec6c14c11d333844d8e678fa0102582b3ee3`。新 SHA-256 `7d27d0f9223bb6b15352677a7d40e4d089ff474fa9b6e9f48d04b18f8bec87a5`，1,732,680 B、10,726 三角面、8 图元。只修改四个补布/缝线形变的 POSITION 和其边界元数据。主帆原有两条形变、所有 rest 顶点/法线/拓扑/UV/原贴图，以及 32 条撕口纤维的形变数据均逐字节保留。
- 在同一 7 m 诊断尺度下，两方向满风补布到主帆最近面的 p95 间隙分别从 **47.86 / 49.22 mm 降到 14.06 / 14.63 mm**；不动时仍是作者原来的 14.59 mm。用精确重叠投影检查两层前后顺序：补布/主帆因风越界的三角对 562→0，缝线/主帆 91→0，缝线/补布 0→0。撕口纤维的 35 个原有接触不变。Y/Z 坐标不动，重叠区域的两端约束覆盖全权重 −1…1。补布 161 个姿势无反面翻转，最大边长比例 1.408→1.299。
- 拒绝了把撕口纤维一起重绑的试验：尽管消除了该试验的穿插，但最细一条边拉长到 5.87 倍，采样法线翻转 200 次。这个版本不会试图修理原撕口细线、求真实布料物理或改变帆力。
- 真实 b270e3a6c52b9add60f51040ef9847a43adde294 游戏 GLTF loader / Three r187 / Chromium 158 软件 WebGL2 预览：两版本各 41 个档位，每档 3 个帆洞两面射线，全部保持贯通；36 张同机位图无 GL 错误，六张静止对照 PNG 完全一致。独立加载/释放和提前取消通过，保留原涂装/风压预览接口。不是关卡、物理、硬件性能或上线验收，也不含舵轴、舵柄或船员改动。

`preview-compare.webp` 上半展示低补布风压时的缺角变化，下半是反方向；`preview-wind.webp` 是同机位两方向和中立姿势。JSON 附真实几何与渲染数据。

## 独立复现

从包的 `source/` 执行。放入 #452 上述 SHA 的原候选 GLB 到 `inputs/model.glb`，而非高模、Mac 文件或 FBX。Python 核心依赖 NumPy 2.3.5、SciPy 1.17.0；重作渲染板用 Pillow 13.0。浏览器验证用 three 0.187.0、esbuild 0.28.2、playwright-core 1.65.2、Chromium 158；`./node_modules` 用项目依赖，`./game` 指向 b270 游戏源码目录，脚本会检验加载器的三个 Git blob。

```sh
mkdir -p inputs work
python bind.py inputs/model.glb work/first.glb work/first.json
python constrain.py inputs/model.glb work/first.glb work/first.json work/repairs-only.glb work/binding.json
python verify.py inputs/model.glb work/repairs-only.glb work/binding.json work/verify.json
CHROMIUM_PATH=/path/to/chromium node chrome-test.mjs work/repairs-only.glb results-repairs
python compose.py
```

独立全流程重跑的 GLB 与 attachment-proof.json 逐字节一致。只作为待审素材，不接入默认游戏、不上线。
