# 开局破帆小船 · v1-weathered

游戏初始等级船只的素材候选。原模型是项目作者直接提供的船模。保留原桅、横桁、舷缘及船壳体量，移去装饰飘旗和一只多余木桶，剩一只可独立取下的旧桶。单帆切出真实贯通裂口，补两块有走线的旧布，外舷各放一段真的补板配旧木钉。褪色木板使用原贴图结构，不以涂黑或抹掉细节代替风化。

## 交付、尺寸和模块

- `model.glb`：1,732,612 字节，10,726 三角面、8 个图元；原版 3,406,324 字节、9,529 三角面、1 个图元。分材质/模块增加 draw，**不是减面/性能提升承诺**；一个 2048² JPEG 复用源 UV、两张 256² 编程生成的修补布/补板小图。无解码扩展、外部贴图、骨骼或 DCC 依赖。SHA-256 `41034c6c1c1a4d38b0ea2ceb030ad41717e442c4682e6397b9268c86228e0b2f`。
- +Y 向上、+Z 朝船首，原点为原始模型的中心；不是世界水线。Y 范围 [−0.46118, 0.46021]（去旗），宽 0.32568、长 0.99951，均为归一化资产单位。如要对齐约 7 m 长初始船，按原本 Z 跨度等比缩放约 7.0034，得到约 2.281 m 梁宽，再由游戏实测水线及船员空间。与当前程序化白鹭 2.24 m 的船宽相近，不等于可以替换现有碰撞、摄像机和舵力模型。
- `hull.external` 和 `sail.main.gaff` 的涂装材质独立。船壳补板、补帆和缝线保留各自颜色，不染成一片。甲板/索具固定，`deck.cargo.barrel` 是当前唯一实际可卸载装饰，不能把它当任意通用挂点。`helm.rudder.blade` 是分出的实物网格，归一化候选 pivot [0, −0.384, −0.377]，本包未验舵角扫掠，不应把该 pivot 直接接为操纵状态。
- 主帆、补块、缝线随两向低幅位移。预览形变上限 0.026 归一化单位；所测最顶与最底边带最大位移约 0.00152。呼吸式风压表现，不是物理布料求解、航力或全部绳结固定证明。没有新增可行走碰撞、可进舱证明或单独 LOD；现有游戏默认船型和数据均未改。

## 接入与复现

制作输入由项目作者提供，原件继续保留在作者私有档案，不作为公开源再上传；本包也不包含第二份 FBX。原 `boat_45_p2_4k_textured.glb` SHA-256 `b883e9c675a0da5568ead63e78749976f2f0958a0479143ce19dd9e75f10f98e`。独立读取的对应 FBX SHA-256 `aa05a95ba33e9fef17977311c229befa78da6521aeb6b7a8779434a91f7f27cf`，Blender 4.3.2 验证同为一个 9,529 三角面的网格，无骨骼或动作。只用 GLB 作为确定性构建输入。关联 #445；不增引外部素材。 

在本版本包根目录（Python 3.12，NumPy 2.3.5 / Pillow 13.0.0）：

```sh
python -m pip install numpy Pillow
python source/build.py /path/to/boat_45_p2_4k_textured.glb /tmp/starter-sloop.glb
LS_RUNTIME_ROOT=/path/to/LonelySail CHROMIUM=/path/to/chromium \
  node source/verify.cjs /path/to/boat_45_p2_4k_textured.glb model.glb /tmp/sloop-frames
python source/compose.py /tmp/sloop-frames /tmp/sloop-previews
```

绘制验证基于 `b270e3a6c52b9add60f51040ef9847a43adde294` 的 `loadVoyageGLTF`、Three r187 及 Chromium 软件 WebGL2。使用仓库项目依赖，从真实 source 和最终 GLB 生成各方向 A/B、近景及双向受风图。14 帧没有页面/GL 错误；三处原本遮挡的贯通裂口从两个方向共六条正中射线都通过。支持 Blob 预取与提前取消。单实例上色或卸桶不影响另一艘同源船，解绑一个实例不释放共享贴图。本机对照不是正式游戏截图，没有实机帧率、真实下水模拟或发布结论。

使用 `loadVoyageGLTF` 保留多材质与形态键，再调用 `createStarterSloopLook(gltf)`，例如 `look.setPaint({sail:'#72594a'})`、`look.setCargoVisible(false)`、每帧 `look.setAcrossWind(localAcrossWindMps,dt)`。外界需先把相对风转换为船本地横向风速；游戏继续管理航行状态。浅拷贝共享纹理/几何，只在两个可涂材质上克隆。实例退场用其 `dispose()`；最后一个实例退出后统一释放模板。当前 `loadVoyageSolid` 路径不保留动画/贴图，不能代替这个接线。

原版程序化白鹭的受风面积和舵力仍由原有航行计划决定。破帆洞、缝线、补片及可卸配件都是本候选的表现层，不要将它们作为独立面积重复输入推进力或悄悄替换存档中的船型。
