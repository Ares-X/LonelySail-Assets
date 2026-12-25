# 真海豚 · 游戏版 / v1

- 游戏用途、关联 Issue、基准游戏 commit：船头伴游的一群海豚。基准 `Ares-X/LonelySail@257bb6f6`。
- 物种：短吻真海豚（*Delphinus delphis*）。深色背部在背鳍下方收成一个尖，胸侧黄褐，尾柄灰，腹部白，合成沙漏形花纹。
- 制作方式、作者、来源、许可：`source/build.py` 从零生成网格和贴图，没有用别人的模型、照片或生成服务。对照过维基共享资源上的真海豚照片，只看比例和花纹，没有取用图片。本仓脚本生成，版权归 Ares-X；不授予第三方许可。
- 交付文件、原始输入及必要 SHA-256：`assets/wildlife/common-dolphin.glb`，SHA-256 `013ce19b4e27490f9b33ec02865136b187e07ba84edf5df82e766a376fb2e2d6`。没有外部输入。
- 单位、XYZ 尺寸、原点、前向轴、游戏缩放比例：+Y 向上，头朝 +Z，和座头鲸 v3-breach 用同一副脊柱，所以身长做成 15 个单位，原点在身体中线中部。游戏里乘以 0.14，成体约 2.1 米。
- 可动节点/骨骼/clip，pivot、局部轴、参数单位与调用示例：没有骨骼和动画。顶点属性 `_FIN`（0 到 1）写明每个点跟随胸鳍的程度，左右由 X 的正负区分，肩点在 (±0.84, -0.87, 2.9)。身体由游戏按 16 个脊柱站位弯曲，见游戏仓 `src/wildlife/whale-body.js` 和 `src/shaders/wgsl/humpback.vert.wgsl`。
- PBR 材质、纹理、LOD、必要水线/碰撞代理/挂点：颜色 2048×1024，JPEG。湿润和反光由游戏着色器给出。没有法线贴图和 LOD。
- 可运行的重建、预览、优化、导出命令及工具版本：

  ```bash
  uv run --python 3.12 --with numpy==2.2.6 --with pillow==11.3.0 art/studio/common-dolphin/v1/source/build.py assets/wildlife/common-dolphin.glb
  ```

- 实际游戏接入入口、可用代码或源码永久链接：游戏仓 `src/wildlife/dolphins.js` 和 `src/render/passes/dolphins.js`。
- 真实面数、材质 primitive、字节大小、贴图尺寸：12,870 三角面，6,591 顶点，1 个 primitive，371,668 字节。
- 验收截图、测试设备、已完成检查、已知问题与未测试项：在 Apple 芯片 Mac 的 Chromium 里看过侧面、跃起、入水、船头伴游和傍晚逆光。没测 Windows 独显和手机。
