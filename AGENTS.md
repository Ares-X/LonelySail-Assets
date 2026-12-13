# 《孤帆》独立素材仓

- 从本仓最新 `main` 开短期分支，按版本提交增量，PR 目标本仓 `main`。游戏加载、仿真、玩法、构建和发布变更走 [游戏仓库](https://github.com/Ares-X/LonelySail)。
- 制作、授权、文件命名与版本交接遵循[素材生产与交付规范](docs/asset-production.md)。复用已有索引、模型和制作源码，公开展示使用显式批准的版本记录。已经交付的模型修订使用新版本 ID。
- Git 可跟踪制作源码、索引和正式清单。二进制媒体存私有 R2，先验证内容哈希与字节数，再提交引用。避免提交恢复文件、缓存、凭据和无授权公开的原始数据。已有发布版本的对象不能随索引条目删除。
- 合并前运行 `npm run check:assets`，涉及预览时用浏览器开启实际 WebGPU 模型验证。分支合入本仓 `main` 后，只有公开产物变化才部署正式工作室。先验证候选部署，再进行站点切换或覆盖生产发布。使用 `cf` 管理 Cloudflare，沿用 Wrangler Pages 部署。

## Agent 来源与派单

- 新建 PR 必须在标题开头写 `[agent]`，正文记录 `Agent`、`Model`、`Mode`、`Effort`、`Issue`、`Task type`、`Contributors`。来源使用 `claude-code`、`codex`、`dots`、`chatgpt-chat`、`antigravity`、`grok-chat`、`grok-build`；人工主作使用 `human`，纯自动化使用 `automation`，新增平台用稳定的小写连字符 ID。标题与 Agent 一致，记录实际主要执行者而不是 GitHub 账号或代提交者。Dots 的 Astra 子线程用 `dots` + `subthread` + 实际模型；若委托 Codex 实现，写 `codex`，并注明 Dots 的贡献。
- 实际模型与平台分别记录，具体版本、推理强度或模式不能确认时写 `unknown`，没有关联 Issue 或其他实质贡献写 `none`。分别注明设计图、建模、材质、动画、优化、登记、游戏接入和实质验证的贡献来源；代提交者另记 `Submitted-by`。跨仓用 `owner/repo#编号` 关联源 Issue/PR。来源缺失或不符的新 PR 评审时先补正再合入；历史 PR 不强制补录。此规则不替代素材的作者、生成工具、许可、原始输入、版本与哈希记录。
- 主控遵循[游戏仓的 Agent 任务路由与质量反馈](https://github.com/Ares-X/LonelySail/blob/release/next/docs/agent-development-workflow.md#agent-任务路由与质量反馈)，按真实交付能力、工具、可用额度及返工成本派单。优先尝试 Fable 做高难度建模、动画和图形攻坚，Dots 做大量研究、素材实验与候选生产，Codex 做有明确验收的优化和工具/游戏接入，Antigravity 做视觉与交互打磨；这些是初始假设，不是固定限制。机械、重复工作用低消耗模型或子 Agent；不假设任何平台有无限 Token。
- 评审用实际模型、渲染、尺寸、面数、材质、动画、LOD、性能和接入证据判断成果；不要把生成参考图当实际模型，不将游戏接入错误归给无关的素材制作者。记录有价值的评审与返工结论用于下次派单。来源标记不改变制作、提交、发布、素材许可及验收权限。
