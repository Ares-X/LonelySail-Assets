# 丹霞舱内望远镜 · v2
这是 Studio 审核候选，不替换 `assets/vessels/cabin-spyglass.glb`，不改相机或船舱控制，禁止自动发布。

- 原素材来自 Grab3D（CC0-1.0），使用仓库已整理的原模型作为重建输入，SHA-256 `a4a91a47ca31f0a02dd072da1aada99b0a7f1f4ad58ddf7d94acb88e69241b49`。
- `model.glb` 采用米、+Y 向上，`InnerDrawtube` 沿本地 +X 拉出 0–20 mm。`FixedBody`（主体、木座、物镜）完全独立于滑动节点。
- 用原素材重建三片实心端盖为环形口，做出可穿行的内层圆筒，在前 2 mm 保持变径细颈。0–20 mm 每 0.25 mm 抽样，81 个位置相对于实际固定件均未产生交叠；20 mm 仍保留机械连通。不是一般用途碰撞体。
- 真实游戏 GLB 加载器、Three/WebGL2 软件测试验证节点、双实例独立、归位像素一致。与旧原件静止外观仅靠近伸缩结合处有小差异。未验证实机性能。现有 `CabinFittings` 会把节点烘成一个静态 VAO，不能只替换模型就启用伸缩。
- 在保留 glTF 节点的场景中，可按实例使用 `source/drawtube-runtime.mjs` 的 `attachCabinSpyglass(scene)`；它不会改变镜头或默认渲染器。输入单位米。
- 可复现：`python source/build.py /path/to/assets/vessels/cabin-spyglass.glb model.glb`（需要 NumPy）。附模型和验收图，原文件不重复上传。
