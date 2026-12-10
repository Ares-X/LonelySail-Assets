# 港口抄网 · v2-pouch-motion
候选素材，未接游戏操作。兼容 #187 的 Tevy CC0 港口道具外观：弯木、麻绳、透明遮罩、网圈和手柄均保留。#47 的玩家实际抄鱼仍使用独立程序化渲染器；本 PR 不替换玩家装备，不改变鱼、水面、水花、输入、下潜或结算。
- 输入仓库文件 assets/harbour/landing-net.glb（SHA-256 2d3e9ace13202e9cedbdf23946e364ddcc7f72f022f75df7258e6a4e96526042）。Tevy 原件 https://tevy.dev/models/fishing-landing-net，CC0-1.0；沿用原刊作者、作者素材版号与授权；不重复上传原件。
- 输出自包含 GLB，84,172 B，原 1,956 三角面、2 图元不增，米制 +Y 向上，原节点枢轴不变。原材质、遮罩和中立顶点数据未改。新增具名的袋体 NetSag 与 NetTrail 两态，固定 80 个焊接后的外缘点和实测接触范围。
- 可用 source/net-pose.mjs：attachLandingNetPose(holder) 后 setPose(liftM, sag01, trail)，提起不足时按净空约束形变，rest() 回到原位。形变有效区 NetSag [0,1]，NetTrail [-.7,.7]；不要直接驱动未验的全量。不是连续流体模拟。
- 不能直接覆盖现有港口 model：原 harbour-cargo 的 setFromObject(object) 包进形变包围盒，让网在静止时抬高约 12.25 cm。仅本地 A/B 验证将落位盒改用 setFromObject(object,true) 时，原版与变体静置图逐像素一致，关闭与复位相同；实际渲染仍保留动态范围。本素材 PR **不修改** 该模块或游戏默认数据。下一步真实接入需验证完整玩家路径。
- Blender 4.3.2 重导入验证 231 项限幅形变，无新增网圈碰撞或反向翻面；按原港口位置和最小抬高门限再对另外 6 件货具测 330 个姿态，零冲突。当前原生港口模块的软件 WebGL2 验证加载/释放及真实姿势，无页面/GL 错误，无真机帧率结论。
- 可复现：仓库根目录运行 python art/studio/landing-net/v2-pouch-motion/source/build.py assets/harbour/landing-net.glb /tmp/landing-net.glb（Python 3 + NumPy），得到与候选 SHA-256 1ea087a2fcf23e11723364149ea7b62027516cc762fcb9ceeb9807a1b30720ce 一致的 GLB。source/ 中保留本版同一候选各验证记录；两张图仅为本地真实对照，非部署。
