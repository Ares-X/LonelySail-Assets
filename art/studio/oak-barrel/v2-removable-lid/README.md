# 码头橡木桶 · 可拆厚盖

基线 `f5d45a6712081e57783db361a9e8338385ac3323` 的 `assets/harbour/oak-barrel.glb`。原始模型：Tevy [Wooden barrel](https://tevy.dev/models/wooden-barrel)，许可 CC0-1.0。原桶和生产数据未修改。本款只进待集成草稿区。

使用 glTF +Y 向上和米制坐标。500 面桶身 + 48 面独立桶盖，两个图元；原三张 JPEG 逐字节保留。保留桶沿与可见底部。盖自落座位置上提 0.22m。Blender 4.3.2 可用 `blender -b -P art/studio/oak-barrel/v2-removable-lid/source/build.py -- assets/harbour/oak-barrel.glb /tmp/oak-barrel.blend-export.glb` 重建。

运行时：用现有 `loadVoyageGLTF` 载入完整场景，别压成静态单网格。 `bindOakBarrelLift(scene, invalidateWorksShadow)` 返回 `setOpen`、`advance(dt)` 和 `dispose`；回调只在姿态改变时触发。绑定现有游戏前，必须让宿主按盖子姿态变更请求重画 works 阴影，而不是强制每帧重画；当前缓存只看货具数量，数量不变时旧阴影会留下。不要直接接入默认游戏。

独立验收：导出再导入后 301 个 1mm 静态姿位无相交；实际项目货具加载器七槽全加载，保留原坐标与偏航、提盖 0.22m，原位复位像素全等，第二实例不被染指，WebGL 无错误。示意是隔离测试码头场景，不是发布构建；未验证正式关卡 shadows 及 GPU 性能。
