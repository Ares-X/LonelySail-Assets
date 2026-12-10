# 起航港交接箱 · v2 解扣再开盖

这是未发布的独立 Studio 试件。不替换 `assets/harbour/delivery-crate.glb`，不增加港口交互或流程。

- 原件为 James Ray Cock / Poly Haven 的 `wooden_crate_01`（CC0-1.0），使用仓库已整理的 512² 版本作为重建输入。可动部件是箱盖与铜扣，保留原有网格、贴图和材质。原素材共 6,576 三角面。
- 原件坐标为米、+Y 向上；箱盖和铜扣沿本地 X 轴动作，铜扣在翻转初段还沿相对 Z 滑出 8 mm。直接翻转被原箱扣环挡住。用 `source/interlock.mjs` 驱动，不能用单独欧拉插值替代轨迹。
- 578 段内采样与 409 个开盖姿态未碰固定箱体；原港口位置 375 个姿态未碰六个邻件。真实游戏 GLB 加载器 + Chromium 软件 WebGL2 验证 608 项动作断言、双实例隔离，合盖与归位画面均等同原件。
- 可复现，无需 Python 第三方包：`python source/build.py assets/harbour/delivery-crate.glb model.glb`。
- 后轴是该素材的局部旋转基准，不新造或宣称源模型中存在可见的铰链五金。未接入港口玩家动作、碰撞、开箱内容或发布；未测实机性能。
