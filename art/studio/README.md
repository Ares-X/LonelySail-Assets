# Asset Studio

独立素材展示站。公开输出随本仓 main 更新，无需游戏发布。媒体按 content hash 存放在私有 R2。

制作 Agent 先读[素材生产、存放与交付规范](../../docs/asset-production.md)，按版本留存模型、源码、必要原件及交接说明。本文侧重工具和部署。

- `npm run asset:studio`：构建并在 http://127.0.0.1:4174/ 本地预览。
- `npm run build:assets`：构建 dist-assets；`npm run check:assets` 校验真实文件、hash、manifest 和独立入口。
- GitHub Actions 复用 Pages 项目 `lonelysail-assets` 和 `assets.lonelysail.app`，保持现有 Pages 生产标签 `release/next`。本仓从 `main` 独立构建，首次切换前用工作流的 preview 模式。在设置 `ASSET_STUDIO_DEPLOY_ENABLED=true` 前暂停旧仓发布。
- 正式模型继续在 assets/catalog.json 登记，自动进入工作室「正式」分类，代表当前开发版资产库而非 main 已发布版本；不复制第二份记录。候选在 art/studio/catalog.json 维护，状态可为参考阶段、效果图、建模中、待审核、待集成、源文件、已停用。
- 草稿记录使用稳定素材 id + 独立 version（小写字母、数字、连字符），另含 title/category/status/description，images 数组含 file/label，存在实际 GLB 时可加 model（art/studio/ 下的相对仓库路径）；可记录 author/license/source/issue。待集成必须有真实 GLB。同一正式 id 可有多个草稿版本，页面提供关联版本切换；版本 URL 如 ?asset=black-pearl--reference-01，原 ?asset=black-pearl 可解析当前匹配素材。正式版本由真实文件 SHA 标识。
- 只有显式 `"publish": true` 的草稿才会进入公开素材站；缺失或 false 均不发布，也不复制其媒体。参考图可以独立发布。草稿/正式是游戏集成状态，不是权限；未公开媒体仅在私有 R2 或作者手中。索引与其他 Git 文本可公开访问。
- 通过验收的候选先在本仓 assets/ 登记正式结果并发布锁定清单，再由游戏 PR 更新资产锁和接入代码，跑游戏回归；不以网页按钮直接改游戏状态。已采纳的候选版本可保留作对照，取消展示时设 publish:false。无需 Git submodule、后台写接口或持久素材分支。
- 候选图片路径须在 art/studio/（现有游戏截图例外为 assets/discover/）；仅清单引用且允许公开的图和 GLB 进入网站；版本目录另留可公开的必要制作源码和复现说明。图片、模型、.blend 和二进制制作输入使用私有对象索引。模型超过 Pages 单文件限制时单独评估。
- 黑珍珠号当前条目展示的是仓库现有游戏截图，不是新 GLB 或本次聊天生成的参考图。后者需要上传实际图片并登记 art/studio 路径，不能假称已上传。
- 预览用 Three.js WebGPU，复用 GLTF 解析/释放，非生产引擎。可见的 GLB 缩略图由浏览器按需真实渲染（单独一个顺序队列、每个 320×200、按内容 hash 缓存），有明确登记的缩略图时不重复渲染；无 WebGPU 仍可浏览登记图和信息。
- A/B 使用一台 WebGPU renderer、一个 canvas、同一相机和两块等宽 viewport，模型中心平移对齐而不缩放，最大包围盒决定共同机位。独立光照不模拟游戏海况；A 动画 clip 仅在 B 有同名 clip 时联动。可下载当前视角 PNG，检查节点/材质/贴图、显式 LOD（真实独立文件或实际内嵌 Three LOD 组；不存在时不伪造）、纹理 GPU 近似字节（RGBA8 与已知压缩 mip；未知格式单独列出）、去重几何 CPU buffer 和渲染计数。
- `art/studio/records.json` 为可选的版本级评审与证据补充，键为 assetId + version；正式 version 使用实际 GLB SHA-256 前 12 位。每个 record 可有 `publish:true` 及 `images:[{file,label,kind:"game"|"reference"|"preview",commit?:实际截图提交}]`、`thumbnail`（已实际渲染的图片路径）、`lods:[{level,file}]`（官方必须引用 assets/catalog 中真实文件，草稿使用 art/studio 中的文件）；`reviews` 是逐条显式 publish:true 的评审。未知截图提交明确显示未知，不伪造来源。
- 草稿 catalog 中也可直接登记 images.kind 和 lods；`model` 必须为自包含 GLB，嵌入 buffers 和 textures。已有 GLB 作为正式基线，尚无真正的黑珍珠新船或多个船模 LOD，不伪造它们。
- 页面评审表导出精确版本、当前提交、模型 hash 和意见的 JSON，不直接写入 Git。通过 `npm run asset:review -- /path/review.json --publish` 登记后提交 records.json；去掉 --publish 不进入站点。评审不自动改变游戏集成状态。
- 批量登记：将输入文件按 `incoming/<asset-id>/<version>/model.glb`、`lod-1.glb`、`concept-*.png`、`game-*.webp`、`preview-*.png` 等命名。运行 `npm run asset:import -- ./incoming --category vessels --dry-run` 预览计划，去掉 --dry-run 上传缺少的对象并登记，检查作者/许可后显式 --publish 或修改草稿 publish 字段。不会覆盖已有版本、不会写入正式 assets/。页面本地多 GLB 预览不上传。
