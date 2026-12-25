# 克苏鲁 · 游戏版 / v3-game

- 游戏用途、关联 Issue、基准游戏 commit：远海雾里的沉睡者，替换原来用距离场拼出的身体。基准 `Ares-X/LonelySail@48080a05`。
- 制作方式、作者、来源、许可：由本仓 `cthulhu/v2-1-fog` 的 `lod-0.glb` 重新打包，作者自制，版权归 Ares-X；不授予第三方许可。
- 交付文件、原始输入及必要 SHA-256：`assets/apparitions/cthulhu.glb`，SHA-256 `bb8629e18e4218406bc42cdd170327ecfc32f340740a9a7e66dcf0518cf3fc8e`。输入 `art/studio/cthulhu/v2-1-fog/lod-0.glb`，SHA-256 `1c38286a97ed7d9c4d0dd0df8ab3812db86b2dfa8c85a7e3ae7aca06a64d7c87`，脚本会先核对。
- 单位、XYZ 尺寸、原点、前向轴、游戏缩放比例：沿用原雕塑的单位，翼展为 1，+Y 向上，脸朝 +Z，身体底部在 Y=0。大小由游戏的 `sleeperSize` 决定。
- 可动节点/骨骼/clip，pivot、局部轴、参数单位与调用示例：没有骨骼、形变目标和动画。原来的 29 个形变目标合成四个顶点属性，由顶点着色器驱动：`_HEAD` 是跟随头部的程度，`_SWAY` 和 `_CURL` 是触须沿共同节拍的正弦、余弦位移，`_SPREAD` 是翼的张开和两肋的呼吸。节点 `extras.stir` 是三组位移的单位长度，`extras.neck` 是转头的竖轴位置。
- PBR 材质、纹理、LOD、必要水线/碰撞代理/挂点：颜色 2048×2048 JPEG。眼睛的光和皮肤的湿光由游戏着色器给出。没有 LOD。
- 可运行的重建、预览、优化、导出命令及工具版本：Blender 5.3.1。先从 R2 恢复输入，再运行

  ```bash
  blender -b --python-exit-code 1 --python art/studio/cthulhu/v3-game/source/pack.py -- art/studio/cthulhu/v2-1-fog/lod-0.glb assets/apparitions/cthulhu.glb
  ```

- 实际游戏接入入口、可用代码或源码永久链接：游戏仓 `src/render/passes/sleeper.js`、`src/shaders/wgsl/sleeper-body.vert.wgsl`。
- 真实面数、材质 primitive、字节大小、贴图尺寸：10,767 三角面，12,677 顶点，1 个 primitive，1,291,124 字节。
- 验收截图、测试设备、已完成检查、已知问题与未测试项：在 Apple 芯片 Mac 的 Chromium 里看过刚显形、中距离和最近处，以及白天、黄昏和夜里。没测 Windows 独显和手机。
