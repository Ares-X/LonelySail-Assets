# 座头鲸 · 游戏版 / v3-breach

- 游戏用途、关联 Issue、基准游戏 commit：海面上的座头鲸、蓝鲸和灰鲸共用这一只，按鲸种换色、改胸鳍长度和体长。基准 `Ares-X/LonelySail@48080a05`。
- 制作方式、作者、来源、许可：由本仓 `humpback-whale/v1` 重新打包，作者自制，版权归 Ares-X；不授予第三方许可。
- 交付文件、原始输入及必要 SHA-256：`assets/wildlife/humpback.glb`，SHA-256 `ff92aa65887a0648f48c156c3fef152f94c48b846fceaf6d60e80d23404c25fb`。输入是 `art/studio/humpback-whale/v1/model.glb`，SHA-256 `aa9b27eb682fbe79ef44c92007e4a514c6c86afa7c773eaa54fa9fa89d6a9266`，脚本会先核对。
- 单位、XYZ 尺寸、原点、前向轴、游戏缩放比例：米制、+Y 向上，头朝 +Z。吻端到尾叶缺口 15 米，原点在身体中线中部。v1 是上扬的姿态，脚本沿脊柱中线把它拉直，所以平放时脊柱就是 Z 轴。游戏里不再缩放。
- 可动节点/骨骼/clip，pivot、局部轴、参数单位与调用示例：没有骨骼和动画。顶点属性 `_FIN`（0 到 1）写明每个点跟随胸鳍的程度，左右由 X 的正负区分。身体由游戏按 16 个脊柱站位弯曲，见游戏仓 `src/wildlife/whale-body.js` 和 `src/shaders/wgsl/humpback.vert.wgsl`。
- PBR 材质、纹理、LOD、必要水线/碰撞代理/挂点：颜色 2048×2048、法线 1024×1024，都是 JPEG，粗糙度由游戏着色器给出。没有 LOD。
- 可运行的重建、预览、优化、导出命令及工具版本：Blender 5.3.1。先从 R2 恢复 v1 的 `model.glb`，再运行

  ```bash
  blender -b --python-exit-code 1 --python art/studio/humpback-whale/v3-breach/source/pack.py -- art/studio/humpback-whale/v1/model.glb assets/wildlife/humpback.glb
  ```

- 实际游戏接入入口、可用代码或源码永久链接：游戏仓 `src/render/passes/humpback.js`。
- 真实面数、材质 primitive、字节大小、贴图尺寸：18,960 三角面，17,262 顶点，1 个 primitive，1,610,012 字节。
- 验收截图、测试设备、已完成检查、已知问题与未测试项：在 Apple 芯片 Mac 的 Chromium 里看过远景、跃起、砸水、浮出和尾鳍下潜。蓝鲸和灰鲸是换色的座头鲸，近看头形不对。没测 Windows 独显和手机。
