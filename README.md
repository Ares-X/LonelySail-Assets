# LonelySail Assets · 孤帆素材库

本仓维护《孤帆》的候选、评审、制作源码和正式素材发布包。用 [Asset Studio](https://assets.lonelysail.app/) 查看作者允许公开的模型和参考图。游戏代码及发布流程在 [LonelySail](https://github.com/Ares-X/LonelySail)。

- Git 保存 [制作与交付规范](docs/asset-production.md)、候选清单、评审、[正式素材索引](assets/catalog.json)和可读制作源码。
- 私有 R2 保存媒体，`objects.json` 记录逻辑路径、MIME、完整 SHA-256、字节数和对象键。工作站和 CI 按内容哈希缓存构建所需文件。
- Cloudflare Pages 提供公开预览及不可变的正式素材清单。游戏在构建时按锁定清单恢复基础素材，沿用网页与单文件离线版。

## 本地工作室

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run asset:prepare
npm run check:assets
npm run asset:studio
```

在 http://127.0.0.1:4174/ 打开工作室。缓存缺件时需要本仓 R2 读取凭据，通过环境变量 `R2_ACCOUNT_ID`、`R2_BUCKET`、`R2_ACCESS_KEY_ID` 和 `R2_SECRET_ACCESS_KEY` 注入。已核验的本地或缓存文件可直接构建。制作端上传需要单独的写入凭据。

候选登记、预览和评审操作见 [工作室说明](art/studio/README.md)。正式素材变化时运行 `npm run asset:release` 生成不可变清单，提交新增发布清单及元数据快照。构建会保留已提交版本的旧清单和引用媒体。素材站部署后，游戏集成 PR 才更新游戏锁文件。
