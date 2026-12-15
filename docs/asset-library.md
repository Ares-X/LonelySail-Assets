# 《孤帆》素材指南

素材存放、版本包、源码留存、工作室登记、审核及正式晋级见[素材生产与交付规范](asset-production.md)；本文侧重选材、授权和接入案例。

[项目索引](../assets/catalog.json)记录已核实来源的第三方 3D 素材。游戏自有的船体、海浪和岛屿仍分别在船只、海况与地形模块维护。取材从具体用途出发，先确定最近观察距离、真实比例、动作和碰撞需求，再检查本地已有资源。

船只、港口和道具以加勒比帆船时代为准。选材先核对轮廓、造船结构和可见材质，优先采用木船板、帆布、麻绳和锻铁等符合场景的材料。现代游艇、玻璃钢艇和现代船具不进入这一背景。

## 去哪里找

- 写实扫描模型、岩岸和木材优先查 Poly Haven，附带的材质贴图遵循其素材许可。[模型库](https://polyhaven.com/models) · [许可](https://polyhaven.com/license)
- 动物或轻量道具可查 Quaternius 与 Kenney。Tevy 和 Sketchfab 可补充船只、帐篷、单件道具等。使用前核对具体资产的作者、下载方式和授权条款。[Quaternius](https://quaternius.com/) · [Kenney](https://kenney.nl/assets) · [Tevy](https://tevy.dev/models) · [Sketchfab](https://sketchfab.com/)
- 对可修改、商用与再分发的授权保留出处。CC BY 依该资产条款署名；来源不清、仅限编辑用途、NC 或 ND 的模型跳过。

## 如何接入一个道具

1. 核对资产、纹理和动画的授权及贡献者。在索引里记录使用位置、来源和必要署名。下载和加工可在忽略提交的临时目录进行。
2. 检查尺寸、朝向、原点和网格，按真实镜头裁切贴图和几何。优先使用能由 Three 直接读取的自包含 GLB。保留材质意图、必要的交互节点与 UV。按实际瓶颈选择压缩和 LOD。
3. 在本仓 `assets/<用途>/` 登记成品并发布正式清单，由游戏集成 PR 更新游戏素材锁。在相应场景模块使用字面量相对路径，构建器会改写成同源哈希 URL 或单文件内的数据。只在进入可见区域时读取；离开后释放实例持有的几何、材质、纹理及位图。
4. 在网页及断网离线版使用真实玩家镜头核对尺寸、日夜照明、天气和遮挡，并检查缺件、进出后的资源释放与绘制成本。把可复用的来源和成品指标写回索引。

## 自制模型（Blender）

找不到合适的现成模型时，用 Blender 脚本自制。Claude 和 Codex 走同一条命令行流程，不依赖 Blender 界面或 MCP。

- 建模脚本是源文件，放在 `tools/blender/<素材名>.py`，和导出的 GLB 对象索引一起提交。脚本开头调用 `bpy.ops.wm.read_factory_settings(use_empty=True)`，由脚本从空场景生成全部几何、UV、材质和烘焙；不保存 `.blend`。
- 运行：`blender -b --factory-startup --python tools/blender/<素材名>.py`。macOS 上 `blender` 要包成 `exec /Applications/Blender.app/Contents/MacOS/Blender "$@"` 的脚本放进 PATH；软链接会让 Blender 找不到自带的 Python 模块。
- 导出：`bpy.ops.export_scene.gltf(export_format='GLB')`，输出到 `assets/<用途>/`。原点放在底部中心，+Y 向上，单位为米。
- 预览：同一脚本加相机和光源，用 Eevee 渲一张 PNG 到临时目录，先看比例和材质，再进游戏验收。
- 校验与体积：`npx -y @gltf-transform/cli@4.5.1 validate <文件>.glb` 不能有错误；`inspect` 看三角面数、贴图尺寸和字节数，按最近观察距离裁剪。
- 和现成素材一样在索引登记：作者写本项目，许可与游戏一致，`changes` 写生成脚本路径。

## 风剪松岛火塘

Sebastian Platen 的 Stone Fire Pit 以近乎原始尺度放在营地火位。作者提供的扫描保留了不规则石块、烟灰和菌斑，单个不透明材质即可绘制。加工时仅将网格原点移到底部中心，把原 ARM 纹理的红通道也接入环境遮蔽，并缩小三张贴图、预计算 MikkTSpace 法线切线。原始 1K glTF 的网格与贴图总计 2,535,945 字节，本地 GLB 为 386,172 字节。固定站点只加载近景版本，航海远处使用现有岛岸。火焰、余烬和声音继续消费游戏自己的燃烧状态。[原始模型](https://polyhaven.com/a/stone_fire_pit) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) · [加载与释放](https://github.com/Ares-X/LonelySail/blob/649e7c69d4f0ce52ae63217d214a2217cfeed317/src/render/scene/camp-assets.js)

同一机位对比 1K 原图和交付版，在模型覆盖的 35,847 个像素中，RGB 通道平均绝对差为 0.95 / 255。两版均为 3,887 个三角形、一个材质、一次绘制。网页与离线版在此机位逐像素一致。

营地需要可以走入、坐下避雨的低矮开敞天幕。Tevy 的 Dome Tent 是高 1.1 米的双人圆顶帐，另一项 Orange Tarp Street Tent 是高 2.7 米的钢管街头摊位。本场景沿用游戏内天幕的顶点和遮雨边界，木凳和帆布保持同一套可通行尺寸。[Dome Tent](https://tevy.dev/models/camping-tent) · [Orange Tarp Street Tent](https://tevy.dev/models/orange-tarp-street-tent)

在风剪松岛的正式锚地抛锚登岸，玩家走到离火塘 2.36 米处。在 1280 × 720 午后及中雨暮色、390 × 844 模拟触屏午后的相同机位，各比较一次成功加载与 HTTP 404。三个机位中，扫描火塘和缺件石圈各占一次实际绘制；扫描使用三张贴图，保留石缘破口与灰烬纹理，缺件石圈使用 960 个三角形和顶点色。两种状态都可以返船并释放场景。

## 港口货具、绿海龟与断桅

起航港运货驳的船板用焦油与橡木色处理，后甲板搁着木桨。浮驳的纵摇、横摇和灯光与货具同步。木箱保留原版拆分的箱盖和锁扣，抄网采用弯木框和麻网，绳盘也按天然麻绳处理。货具组进入距镜头 115 米内的港口视野时加载，远离后释放。七件货具的文件合计约 1.13 MB。铁箍打水桶和绳柄船箱放在驳船左舷靠前。细化了阴影下的木纹和金属光泽，桶和箱共用一次柔和的接触阴影绘制。[来源与网格数据](../assets/catalog.json)

在海图选择「浮翠环礁 · 海龟浅沟」，也可以直接打开 `?scene=turtle-reef`。绿海龟在浅沟周期换气，靠近和恶劣海况会让它多待在水下。用望远镜观察时，只有真正露出水面的海龟才会记入手记。[海龟模型](https://tevy.dev/models/sea-turtle)

「云镜海南口 · 断桅」使用 Kenney 船骸保留的船壳轮廓，重新切成两段并配合礁面重绘盐渍和浸水木材。近处载入船壳，远处先显示原船骨和断桅，读取失败时也可照常辨认瓷印和继续调查。[原始素材](https://kenney.nl/assets/pirate-kit)

## 丹霞舱桌

从「航具 → 船上休息」进入丹霞后舱。点「喝茶」可以面对茶桌，望远镜摆在木托架上。两件 Grab3D 成品沿用原有造型，黄铜压成暗哑铜色，镜筒保留黑皮握把和蓝灰镜片。船灯保留提环、护栏和蜡烛。点「烛灯」可开关烛火，照明始终对准灯芯。舱桌边缘收成小倒角，灯和镜座下保留接触暗部。竹篷遮住从甲板灯直射进舱的一部分光，烛光主要照亮茶桌和旁边的木板。两份模型合计约 402 KB，首次进入丹霞后舱时载入，网格使用船只相同的光照、阴影和倒影。模型索引记录了来源和加工数据。[船灯](https://grab3d.com/models/props/ship-lantern/) · [望远镜](https://grab3d.com/models/props/spyglass/)

## 帆船时代可复用素材

以下候选已核对下载文件和许可。面数和体积对应核对过的原件。接入时以该道具的实际镜头和交互需求选择网格档位。

| 候选 | 放置与接法 | 素材 |
| --- | --- | --- |
| 值更砂漏 | 舱内计时或轮值陈设。两组材质，约 7,544 面，有独立玻璃，适合近景。 | [Grab3D Hourglass · CC0](https://grab3d.com/models/props/hourglass/) |
| 梁秤 | 钱庄柜台上的银币秤。932 面、111 KB，已拆出横梁、抽屉和两侧秤盘上的砝码。采用 GLB 时记录作者和署名。 | [Polyfork Gold Balance Scale · CC BY 4.0](https://polyfork.dev/asset/gold-balance-scale-66497b) |

## 港镇木构与栈桥

[Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) · Poly Haven · CC0。摄影 Dimitrios Savva，处理 Rico Cilliers。沿用 V6 的 1K JPEG 原件，未转码。漫反射按 sRGB 解码，OpenGL 切线法线和粗糙度按线性数据读取。

- [assets/harbour/wood-diff.jpg](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/weathered_brown_planks/weathered_brown_planks_diff_1k.jpg) · SHA-256 `94833feda44e025a9139f7b5723ea84e4f0258d3b54939a79e1013c133085e29`
- [assets/harbour/wood-nor_gl.jpg](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/weathered_brown_planks/weathered_brown_planks_nor_gl_1k.jpg) · SHA-256 `8d38f02f121c0e58eaedc19cd668faea21381ae3ff4d5332cd90de75e6683393`
- [assets/harbour/wood-rough.jpg](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/weathered_brown_planks/weathered_brown_planks_rough_1k.jpg) · SHA-256 `b80c45969d8299ca5f21de969f0269138a5e3e78e51fc911af809683d99c5bc9`
