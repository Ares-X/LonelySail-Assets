# 序章破木船 / v4-prologue-wreck（G4）

- 游戏用途：暴雨序章开篇小船（游戏 [#677](https://github.com/Ares-X/LonelySail/issues/677)，自由模式闸 [#742](https://github.com/Ares-X/LonelySail/issues/742)）。不是玩家后来能入手的低级船。基准游戏提交 `release/next@a5029c5d`。
- 制作方式：在 [v3 G3](../v3-prologue-wreck/) 使用的 G2 Blender 制作稿上，由 `source/build-g4.py` 脚本补齐部件（Claude，Blender 5.3.1）。G2 制作稿和许可沿用 v3 的记录，本版不引入外部素材。
- 状态：`publish:false`，待作者审阅；未接入游戏，未切默认。

## 交付文件

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `model.glb` | 1,044,452 | `e9d3cf2a837baf0c692647d28e589731455ec67749766fc783a8356e45796b5c` |
| `preview-sheet.webp` | 135,970 | `619479fd31b4e12cb9baab9b14d040ffe71dbe98ff15ce268fbbf5d217e021b0` |
| `preview-helm.webp` | 39,444 | `9d063534e58a758a2ce692aaebdcd091b69af38741417e877db7fbf1ea287d69` |
| `preview-deck-sandwich.webp` | 32,642 | `c7189400a019041bdf17897bbddb6e72c8a496d09540385951764fe2fc16071c` |
| `preview-counted-rib.webp` | 17,690 | `0c9c294b87f6bfdd9e74ef8a738f125ad8077cb39a5f8263649220d834b0d34c` |

输入：v3 登记的 G2 制作稿 `authoring-source.blend`（`0387f394…`，脚本开头校验哈希）。媒体都在私有 R2 `lonelysail-source`，按 `objects.json` 恢复。G4 的 .blend 可由脚本重建，不另存。

## 坐标、单位与节点

米制，+Y 向上，+Z 船首，原点与游戏船体局部坐标相同（水线参考 y=0.2）。船体外板直接按游戏 `src/vessels/hull-geometry.js` 的白鹭公式（长 7、宽 2.24、`sternTaper` .68）生成，所以绘制网格和物理用的船体数据同源。

three.js 的 GLTFLoader 会删掉节点名里的 `.`，所以 GLB 里用 `_` 作命名分隔（Blender 稿里仍是 `.`）。按混合方案八件分组：

| 部件 | GLB 节点 | 说明 |
| --- | --- | --- |
| 船壳 | `hull_shell`、`hull_transom`、`hull_inner`、`hull_gunwale`、`hull_endplates` | 外板 10 列搭接板，按公式重建；内衬、舷缘、端板沿用 G2 |
| 甲板 | `deck_walk` | G2 可走甲板，艏部开了夹层口 |
| 船舱 | `cabin` | 艉向小舱：舷窗、艉壁两窗、门板、九块拱顶板、扶手、滑轨，顶上留了舱口 |
| 雕刻与磨损 | `carving_frames`、`carving_counted-rib`、`carving_tally-cuts`、`wear_elm-floorboard` | 12 道船肋；左舷 z=−0.87 那道刻四组计数刻痕（5、5、5、1），在底板以上可见；舱底一块泡胀翘起的旧榆木板 |
| 舵与舵柄 | `helm_*`，可动根 `helm_rotor_Y-pivot` | 沿用 G3，舵轴 z=−3.562 与游戏 `stockZ` 一致 |
| 桅与横桁 | `rig_mast`、`rig_mast-partners`、`rig_boom`（根 `rig_boom_pivot`）、`rig_gaff`（根 `rig_gaff_pivot`）、`fittings_stem`、`fittings_chainplates` | 下桁与斜桁的根节点在鹅颈/桁叉，extras 带 `spar_direction_game` 与 `length_m`，由游戏按帆的姿态摆放 |
| 舱口 | `hatch_companion`（根 `hatch_companion_slide`）、`hatch_locker_lid`（根 `hatch_locker_hinge`）、`hatch_locker_coaming` | 滑盖沿游戏 +Z 平移，打开 0.42 m；夹层储物盖绕游戏 X 轴转，打开 +1.9 rad |
| 灯罩 | `lamp_stern_housing`、`lamp_stern_glass`，光点 `lamp_stern_light` | 灯光由游戏实时生成 |

挂点（空节点）：G3 的 13 个原样保留（重读后最大差 1.1e-7 m），新增 `anchor_rig_forestay`、`anchor_rig_masthead`、四个 `anchor_rig_shroud_*`、`anchor_story_counted-rib`、`anchor_story_deck-sandwich`、`anchor_story_elm-floorboard`、`lamp_stern_light`。

## 材质约定

不带贴图。材质名 `lsm<编号>.<名>` 对应游戏 `src/vessels/materials.js` 的船体材质编号（17 外板、18 艉板、15 橡木、2 铁、23 灯玻璃）；`COLOR_0` 是场景线性色调，取自 `sloop-geometry.js` 的调色；`TEXCOORD_0` 是木纹空间（u 沿木纹的米数，v 横跨板宽 0–1）。这是为“GLB 几何 + 游戏自带木纹着色器”路线准备的；需要烘焙贴图路线时可由同一稿重烘。

## 数据

- 23,754 三角（17 外板 12,518 / 15 橡木 8,560 / 18 艉板 1,132 / 2 铁 1,536 / 23 玻璃 8），39 个网格，48 个 primitive；按材质合并后 5 个绘制批次。
- 对照：游戏程序白鹭船体网格 32,648 三角（含舵手、渔网等），G3 为 3,032。
- `model.glb` 已 weld + quantize（KHR_mesh_quantization，three r187 原生支持）：1,044,452 B，gzip 约 302 KB，brotli 约 191 KB。

## 重建

```sh
node tools/asset-objects.cjs restore art/studio/starter-sloop/v3-prologue-wreck/authoring-source.blend
work="$(mktemp -d)"; src=art/studio/starter-sloop/v4-prologue-wreck/source
blender -b --python $src/build-g4.py -- art/studio/starter-sloop/v3-prologue-wreck/authoring-source.blend "$work"
blender -b "$work/G4-authoring.blend" --python $src/export-g4.py -- "$work"
npx -y @gltf-transform/cli@4.5.1 weld "$work/model.glb" "$work/w.glb"
npx -y @gltf-transform/cli@4.5.1 quantize "$work/w.glb" "$work/model.glb"
blender -b "$work/G4-authoring.blend" --python $src/render-g4.py -- "$work" preview   # 静止机位
blender -b "$work/G4-authoring.blend" --python $src/pose-g4.py -- "$work"             # 舱盖、舵、帆桁打开姿态
GAME=<LonelySail 检出目录> node $src/game-readback.mjs "$work/model.glb"            # 用游戏自己的 GLTF 解析器重读
```

两次独立重建的 GLB 只有 `hatch_companion` 的 UV 浮点相差不超过 3e-8，其余逐字节相同。

## 已验证

- `gltf-transform validate`：无错误、无警告。
- 游戏 `parseGLTF`（three r187）重读：节点、`COLOR_0`、`TEXCOORD_0` 完整，G3 挂点保留。
- Blender 渲染检查比例、开合姿态和刻痕可见性（见预览图；Blender EEVEE 灯光，不是游戏画面）。

## 未做与已知问题

- 未接入游戏、未上真机：雨夜灯塔同机位、主画面与倒影、帧时间、首帧与离线包都没测。
- 艉站脚点 `anchor_crew_previous_stern_feet` 仍比甲板高 161.7 mm（程序船同样悬空 168.3 mm），需要在挂点表里修正，不在模型里加假踏板。
- 帆、绳索、侧支索和舵手不在 GLB 里，仍由游戏生成；船名雕刻、渔网、缆卷、碰垫未做。
- 没有远景档（G3 的 `far.*` 灰盒已删除）；内衬、舷缘、甲板仍是 G2 的较粗网格。
- 刻痕只有 4 cm 宽，近看才清楚；夹层里没有号角模型。
