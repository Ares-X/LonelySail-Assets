# 《孤帆》素材生产、存放与交付规范

适用于 Dots、GPT、Claude、Codex 和人工制作的模型、贴图、参考图与验收证据。目标：其他 Agent 能直接预览、重建、修改和集成素材，不重复消耗 Token。普通道具从简；复杂船只、生物等核心素材不能只交一个 GLB 而丢失源码及不可替代的原始输入。

选材、授权与正式接入案例见[素材指南](asset-library.md)；工作室工具、清单字段和部署见 [Asset Studio README](../art/studio/README.md)；分支与发布遵循 [AGENTS.md](../AGENTS.md)。素材生产和评审使用独立素材仓，游戏集成使用 [LonelySail](https://github.com/Ares-X/LonelySail)。

## 1. 存放位置

| 路径 | 用途 |
| --- | --- |
| `art/studio/<asset-id>/<version>/` | 候选模型、参考图、必要制作源码、复现说明 |
| `art/studio/catalog.json` | 候选素材清单、状态与展示开关 |
| `art/studio/records.json` | 版本评审与验收证据、额外图片/LOD |
| `assets/<用途>/` | 正式资产的逻辑路径，媒体从 R2 恢复 |
| `objects.json` | 媒体路径、对象键、SHA-256、字节数与 MIME |
| `releases/` | 已批准正式素材的不可变清单和文本快照 |
| `assets/catalog.json` | 正式 GLB 来源、许可、哈希、面数等 |
| `tools/blender/` | 正式 Blender 可复现生成脚本 |
| [游戏仓源码](https://github.com/Ares-X/LonelySail/tree/release/next/src) | 游戏加载、动画、物理、资源生命周期 |

候选不进入游戏构建；`assets/` 下的 GLB 必须符合正式 catalog 及网页/离线构建检查。Studio 只打包清单明确引用的展示媒体到独立 `dist-assets/`，不打包源码、制作原件或 README。二进制存私有 R2，Git 跟踪源码、索引、清单和元数据。生成的 dist-assets、恢复文件和本地缓存无需提交。

## 2. 版本包结构

使用稳定素材 ID（例如 cthulhu、black-pearl）及独立版本 ID（v1、v2-1-fog、reference-01）。只用小写字母、数字、连字符。已经交付、评审过的版本内容不覆盖；新模型或不可兼容变化新增版本。

示例（文件名以真实交付为准，不表示已存在）：

```text
art/studio/
  catalog.json
  records.json
  cthulhu/
    v1/
    v2/
      model.glb
      lod-1.glb              # 可选：实际细节/成本等级
      lod-2.glb              # 可选
      concept-front.webp     # 原设计图
      concept-side.webp      # 可选
      preview-fog.webp       # 真实独立预览
      game-encounter.webp    # 可选：真实游戏截图
      README.md              # 每个交付版本的复现及使用说明
      metadata.json          # 复杂素材按需使用
      source/
        build.py             # Blender 或 Three.js build.mjs
        animate.mjs          # 实际形变/骨骼/动画逻辑
        optimize.mjs         # 如有实际优化与导出逻辑
      textures/              # 复现需要且可再分发的源贴图
      original/              # 可合法公开、体积合理的不可替代原件
```

上面是逻辑路径，模型、贴图、图片及原始二进制须登记到 R2。按实际情况精简，不创建虚假占位文件。只有效果图时提交真实图片、清单和简短说明；纯程序化模型可先交付源码与实际渲染图，有真实 GLB 后再启用 3D 预览。批量导入收集版本顶层的 GLB/图片，按哈希上传缺失对象。README、source 另行提交，原件登记到 R2。

## 3. 原始数据、参考代码和许可

| 内容 | 保留要求 |
| --- | --- |
| GLB 成品 | 有模型时必须；自包含 buffer/image，不能依赖外部 CDN |
| 原始设计图 | 有则留存，注明来源；与实际渲染、游戏截图区分 |
| 建模源代码 | 实际采用的 Three.js / Blender 脚本、完整入口、工具版本、依赖、种子和执行命令 |
| 动画与优化代码 | 实际形变、蒙皮、骨骼、节点、材质、烘焙、减面、导出逻辑；共享代码可给固定 commit 永久链接，不复制整套引擎 |
| 原始输入 | AI 未优化 GLB、高模、不可重建人工工程、必要高精度纹理：有后续修改价值且有权留存时保留一份 |
| 来源、许可 | 作者、原链接、真实许可及商用/修改/再分发依据和必要署名；AI 生成工具、模型版本、prompt、参数、输入来源，有多少记录多少 |
| 验收证据 | 代表性截图、实际测量数据、环境及未验证项 |

正式 Blender 自制资产沿用素材指南的 CLI 脚本流程：从空场景可重建，脚本和成品一起提交，默认不提交 .blend。无法用脚本重建的原始 AI 网格或人工编辑工程应按需归档，不假设生成服务可精确复现。不可公开的原件存入私有 R2 后记录对象键、SHA-256、大小、恢复方式及许可。Git 是公开的，避免提交敏感文字、凭据、临时文件与缓存。

## 4. 每个版本的 README 最小模板

复制以下标题并填写实际内容，简单物件无需长文；复杂资产附可运行的最小代码与测试入口，不只写描述。

```markdown
# <素材名> / <version>
- 游戏用途、关联 Issue、基准游戏 commit：
- 制作方式、作者、来源、许可：
- 交付文件、原始输入及必要 SHA-256：
- 单位、XYZ 尺寸、原点、前向轴、游戏缩放比例：
- 可动节点/骨骼/clip，pivot、局部轴、参数单位与调用示例：
- PBR 材质、纹理、LOD、必要水线/碰撞代理/挂点：
- 可运行的重建、预览、优化、导出命令及工具版本：
- 实际游戏接入入口、可用代码或源码永久链接：
- 真实面数、材质 primitive、字节大小、贴图尺寸：
- 验收截图、测试设备、已完成检查、已知问题与未测试项：
```

导出 glTF 用米制、+Y 向上。静态道具通常以底部中心为原点；船只、巨大生物遵循实际游戏局部坐标与水线/锚点，不强行改变物理。稳定命名真实可动节点和局部 pivot，记录动画参数与单位。克苏鲁重点交付头部、触须、眼睛及实际形变/发光控制；黑珍珠重点交付船壳、帆、桁、舵、索具的活动接口及甲板、舵位、灯位挂点。节点名和参数以实际实现为准，不伪造。游戏拥有浮力、碰撞、天气等状态；独立 Three.js 制作/预览工具不引入第二套游戏生产 renderer，遵循 [#152](https://github.com/Ares-X/LonelySail/issues/152) 的 WebGPU/WGSL 迁移方向。

## 5. 素材登记、预览和评审

`art/studio/catalog.json` 为 JSON 数组，每个版本一条。下面只是格式示例，实际提交时保证路径存在、权限已确认：

```json
{
  "id": "cthulhu",
  "version": "v2",
  "title": "克苏鲁",
  "category": "creatures",
  "status": "待审核",
  "publish": false,
  "description": "远海迷雾中的巨型古神",
  "model": "art/studio/cthulhu/v2/model.glb",
  "images": [
    {
      "file": "art/studio/cthulhu/v2/concept-front.webp",
      "label": "原始设计图",
      "kind": "reference"
    },
    {
      "file": "art/studio/cthulhu/v2/preview-fog.webp",
      "label": "独立预览",
      "kind": "preview"
    }
  ],
  "lods": [
    {"level": "low", "file": "art/studio/cthulhu/v2/lod-2.glb"}
  ]
}
```

- 可补充真实 author、license、source、issue。状态为「参考阶段」「效果图」「建模中」「待审核」「待集成」「源文件」「已停用」；待集成须有真实模型。「源文件」是只作重新处理来源的原件，「已停用」是按定死素材路线或因重复而停止开发的版本，二者都设 publish:false，并在描述开头写明原因；存储中的媒体不删除。图片 kind 为 reference/game/preview；实际游戏截图可补 commit。路径相对于仓库根目录。LOD 必须是真实可切换文件，注明实际差异（同拓扑但贴图/形变预算不同不宣称减面）。
- `publish: true` 才发布到工作室；默认 false，先核实展示许可。网页仅恢复并打包已公开的草稿媒体。索引、描述、源码和其他 Git 元数据均可公开浏览。
- `records.json` 按 assetId + version 记录版本证据和 reviews。正式 version 为实际 GLB SHA-256 前 12 位；公开评审逐条设 publish:true，公开媒体记录也需 publish:true。不能把旧版验收写成新版实测。

从包含 Studio 实现的仓库根目录执行：

```bash
npm ci --ignore-scripts --no-audit --no-fund
npm run asset:import -- ./incoming --category creatures --dry-run
npm run asset:import -- ./incoming --category creatures
npm run check:assets
npm run asset:studio
```

输入目录为 incoming/<asset-id>/<version>/，模型命名 model.glb、lod-*.glb，图片名 concept-*.webp、preview-*.webp、game-*.webp 等。默认不公开、不覆盖已有版本；补齐源码和说明、核实许可后设置 publish:true，再构建检查。正式成品、音频、源贴图等可用 `node tools/asset-objects.cjs put <仓库相对路径>` 登记。单个发布媒体受当前构建器 25 MiB 限制。打开 http://127.0.0.1:4174/ 验收；线上站点已部署时可用 ?asset=cthulhu--v2 访问精确版本。

在 Studio 导出评审 JSON 后执行 `npm run asset:review -- /path/review.json --publish`，提交 records.json；不加 --publish 的意见不公开。CLI 不自动提交 Git、不自动批准素材或写入正式游戏。未合并或未实际部署时不得声称已上线。

## 6. 验收与正式晋级

1. 制作：先查已有素材与 Issue，按实际需求确定镜头、比例、动作和预算。逐个检查 GLB，例如 `npx -y @gltf-transform/cli@4.5.1 validate <实际GLB路径>` 和 inspect；即使未公开的草稿也要检查，不只依赖 Studio 构建。
2. 审核：同米制比例、同光照和相机做 A/B，检查外观、节点、动画、纹理和真实 LOD，保留代表性结果。软件 WebGPU 只证明渲染链路，不证明实际 GPU 性能；独立预览不等于游戏实景。
3. 晋级：作者确认后，将优化成品登记到素材仓 assets/<用途>/，填写 assets/catalog.json 的 usage、source、author、license、licenseURL、changes、SHA-256、bytes、triangles、materialPrimitives，运行 npm run asset:release。素材站上线后由游戏集成 PR 更新素材锁，并接入实际加载、动画和释放调用链。Blender 源脚本按正式指南保存到 tools/blender，Three.js 复现代码留有确定路径。不要用网页状态假装已完成游戏集成。
4. 游戏验收：跑 npm run check、npm run smoke:changed，并在网页与断网离线版实际检查目标场景的比例、日夜、遮挡、动画、物理/碰撞、按需加载和释放。记录真实设备、帧时间与未验收项。保留有价值的旧版本作对照，不重复复制大原件。

## 7. 分支及 Agent 协作

- 素材从本仓最新 main 开短期 asset/<id>-<version> 分支，PR 目标本仓 main。游戏集成在游戏仓的 release/next 进行。
- 每次只提交素材包源码与增量 catalog、records 和 objects.json。多人协作时先核对目标分支最新提交，避免覆盖他人的记录；不夹带游戏引擎与无关功能修改。
- 交接提供版本、永久提交链接、目录、可运行命令、模型/动画使用方式、许可及真实验证结果；保留必要源码，使下一个 Agent 可直接继续做，而非重新研究或从零写。
- 正常合并并完成 Cloudflare 配置后，公开素材随独立素材站自动更新，无需等待 main 游戏发布。正式游戏仍走本仓库自身验收、发布流程。

## 8. 像素与二维插画

美术分工按内容的身份决定（作者 2026-12-10，[游戏仓 Epic #285](https://github.com/Ares-X/LonelySail/issues/285)）：
- 世界里的东西用写实 3D：海、天、船、从海上看的海岸、露营。
- 船长手里的记录与记忆用像素：登岸后的港镇、立绘、头像、商品、鱼类图鉴、零件钓具、信件、回忆、克苏鲁异闻。
- 仪器用矢量线：HUD、罗盘、系统图标。
- 海图保持手绘羊皮纸。

本节只管像素一类。

**基准风格**：墨青与赭褐两色调的夜港铜版画，参照游戏 `assets/ui/port-office.webp`。

**调色板**：约 16 色，所有像素素材共用，随包提交 `palette.gpl` 或 `palette.png`。
- 约 7 级墨青，用于阴影、水、夜空。
- 约 6 级赭褐和米白，用于灯光、木石、纸面。
- 三种强调色，各有固定含义，不挪作装饰：
  - 灯笼琥珀：只标可交互的人、物、门。
  - 锈红：危险。
  - 病绿：只用于克苏鲁异闻。
- 白天是同一套提亮，异闻是同一套偏冷、偏暗，都不另起调色板。

**画法**
- 排线用规则的有序抖动，不用柔和渐变或抗锯齿边。
- 轮廓用深墨青，不用纯黑。
- 人物用写实比例，肤色可比场景略暖。同一角色的像素立绘与岸上 3D 形象要对得上：服装主色、剪影、标志性物件一致。

**尺寸**（按原生像素交付，不交放大后的图）
- 场景 640×360。在游戏里按整数倍放大到 1280、1920、2560，一律最近邻缩放。
- 大幅插画（立绘、回忆、异闻）按 640×360 的整数分割取尺寸，例如 160×240、320×180。
- 小幅物件（商品、零件、钓具、鱼）用 48×48 网格，同一图集内统一。

**交付与验收**
- AI 或绘画草图只用来定氛围，放在 `concept-*`。成品 `game-*.png` 必须在原生尺寸逐像素绘制或清理。
- 验收时核对：成品没有超出调色板的颜色；没有半透明边；放大 3 倍后没有模糊或非整数像素。
- 在游戏里按 1×、2×、3× 截图检查，并附 README 的“验证”一栏。
