# 果箱：可拾取的顶层苹果

这是资产工作室候选，不是正式游戏中的可拾取物，也不替换现有码头资源。原始模型为 Tevy 的 Crate of Produce（CC0，来源和上游记录见 `assets/catalog.json`）。只划分原三角形索引，保留原模型的顶点、法线、UV、顶点色、三个 JPEG 和材质；苹果 50 面，其余 1,886 面。模型保留原位置、尺寸和坐标，Y 朝上；两部分共享材质。

```sh
python3 art/studio/produce-crate/v2-pickable-apple/source/build.py assets/harbour/produce-crate.glb /tmp/produce-crate.glb
```

加载 GLB 后，先克隆每个实例的节点，再调用 `bindTopApple(instance)`。 `setLift(metres)` 沿局部 +Y 限制在 0–0.2m； `dispose()` 恢复原位。此控制器不管理玩家交互、拾取存档或碰撞体；0.2m 只覆盖已经验证的直线抬起，不表示可任意旋转。若纳入现有静态实例，应独立渲染可动苹果，并接入动态阴影失效。

Blender 重新导入：201 个标定抬升位置，与其余果箱无三角形相交。浏览器真实 Three.js 加载，三个机位下闭合与原版逐像素相同；两个实例互不影响，放回画面完全恢复。正式场景、玩家动作和移动端尚未验收。

按基线的真实港口货具加载和材质接口，在独立 Chromium 测试中保持坐标 (1.49, 0.012, 4.45)、航向 −0.21 rad。原件与候选在近/宽景均逐像素相同，抬升精确 0.2 m、复位逐像素相同，七个货具槽均就绪；不等于完整网页导航、离线入口或真实动态阴影验收。
