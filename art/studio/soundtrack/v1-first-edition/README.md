# 《孤帆》固定原声集 · 第一辑

制作人挑选的 14 首原始 MP3。按正式曲序和名称登记，不转码、不调响度；原文件名、双语曲名、场景、分类、母题、封面关联、解码参数、字节数与 SHA-256 见 `tracks.json`。人声《孤帆远航》和《孤帆远航·器乐版》共享同一母题和封面，不重复制作或上传图片。已有歌词照原文展示，未提供歌词的曲目不补写。

## 对象与公开播放

音频在私有 R2 以 `sha256/<hash>.mp3` 保存，不随 Git 提交。`objects.json` 记录素材逻辑路径。旧对象不因重命名、重复构建或差异发布而重新上传。必要时在配置了读取权限的工作站恢复：

```sh
node tools/asset-objects.cjs restore art/studio/soundtrack/v1-first-edition/audio/Sail_On_Lone_Sail_Instrumental.mp3
```

现有 Asset Studio CI 将明确纳入公开播放的音频复制到同一 CDN 的 `/ost/audio/v1/<hash>.mp3`，封面继续使用 `/ost/covers/v1/<hash>.webp`。现有 Pages 项目只在 OST MP3 路径处理单段 Range；模型、封面及其他路径继续走静态分发。发布前验证完整响应哈希、Range 206 和 Wiki 实际播放；不是另建存储或分发服务。不会复制音频进游戏仓库、正式游戏素材清单、游戏首屏或离线包。旧游戏仓 [#515](https://github.com/Ares-X/LonelySail/pull/515) 仅用于定位已有版本，不覆盖历史。

14 首是剧情与少数特殊场景用的固定 OST；日常配乐仍由 JavaScript 和 Web Audio API 生成。这里不修改剧情和触发逻辑，也不宣称做过游戏实景混音验收。
