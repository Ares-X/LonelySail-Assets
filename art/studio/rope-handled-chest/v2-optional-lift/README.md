# 绳柄船箱 · v2-optional-lift
只新增可抬取的绳柄船箱候选。正式港口船箱和玩法代码不变；一律不是替换默认美术或现成可交互道具。
- 模型坐标米制、+Y 向上，原枢轴和箱体不动。289,636 字节、5,352 三角形、3 个绘制图元。箱体 4,492 三角面逐面相同，保留原 684 面盖板，新增 176 面木质支承；正式道具原版 5,176 面、2 个图元。
- 箱盖是独立节点，支承是其子节点。向上 0.16 m 后才向 +X 平移（最多 0.64 m），关盖反向。两段不并行。调用 source/lift-lid.mjs 中的 attachLiftLid(gltf.scene)；setProgress(0、0.5、1) 分别对应关盖、抬起和移开，reset 恢复原局部位姿。这不是铰链、玩家手部动画、库存、持盖停放、甲板碰撞或道具物理。
- 原模型是仓库 assets/harbour/rope-handled-chest.glb，SHA-256 7d99bb58022c94037a6678cfdf2b1f44ed62b2ed06060f60a12bb8aa996348d5，改自 Poly Haven Wooden Crate 02，James Ray Cock / Jurita Burger，CC0-1.0。公开输入不重复保存。当前候选 SHA-256 d42db7a329cf937d64a956c51af03122862f1df716f1066e3a5d7bfc25a329db。
- 验证基准 b270e3a6c52b9add60f51040ef9847a43adde294。Blender 4.3.2 重导入实际模型 289 个姿势无箱体穿插；按原港口摆位对另外六件货具的 289 个姿势没有几何交叠。用原版 harbourCargoScene 和资产解析器的本地 Chromium/WebGL2 抽帧：七件货具正常构建/释放，设置候选时 +1 draw、+176 tris，候选关盖–开盖–复原画面逐像素一致。未测完整游戏、真机帧率或实际玩家交互。
- 上传素材工作室草稿（publish:false），不发布、不改游戏现有资产。

## 重建与几何复验
在仓库根目录执行（Blender 4.3.2）：
    blender -b -t 2 --python art/studio/rope-handled-chest/v2-optional-lift/source/build.py -- assets/harbour/rope-handled-chest.glb /tmp/chest-lift.glb
    blender -b -t 2 --python art/studio/rope-handled-chest/v2-optional-lift/source/verify.py -- assets/harbour/rope-handled-chest.glb /tmp/chest-lift.glb /tmp/chest-verification.json
重建的 GLB 与提交版字节一致。support-fits.json 保留支持件的可编辑坐标；三个验收 JSON 是同一候选的本地测量。港口正式导入链为 src/render/scene/harbour-cargo.js。模型包不含另存一份原纹理、源 GLB 或整套引擎。
