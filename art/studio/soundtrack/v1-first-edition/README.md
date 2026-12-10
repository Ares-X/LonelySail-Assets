# 《孤帆》第一批配乐 / v1-first-edition

这是游戏制作人从配乐对话提供的 13 首 MP3 原文件。只按曲名重命名，不转码、不改响度、不附歌词或未定稿封面；`tracks.json` 记录原文件名、技术参数和 SHA-256。两份以 preview 命名的原文件是已选主题曲，而不是重复片段。

此包只用于素材审核。现有 Asset Studio 是图片/GLB 展示，不在其目录中伪造模型条目，也不将音频加进站点/游戏/离线构建。当前上传许可不代表向第三方授予再分发许可；正式发布前确认曲目权利、署名和游戏混音。本包不含提及的商业参考曲，也未核实独立作曲工程或供应商条款。

## 私有对象恢复

原始 MP3 不进 Git。每首以完整 SHA-256 登记在根目录的 `objects.json`，存于素材仓配置的私有 R2。仓库内已配置读取权限的工作站可按需要恢复一首，或按 `tracks.json` 恢复全部：

```sh
node tools/asset-objects.cjs restore art/studio/soundtrack/v1-first-edition/audio/sail-on-lone-sail.mp3
```

曲目表中的相对路径需恢复后在本地打开。旧游戏仓 [#515](https://github.com/Ares-X/LonelySail/pull/515) 是本版本的数据来源；此处不复制、发布或删除其历史 Git 对象。暂无封面，也未晋级为正式游戏素材。

## 曲目与候选触发

| 曲目 | 使用场景 |
| --- | --- |
| [Sail On, Lone Sail](audio/sail-on-lone-sail.mp3) | 主题曲；仅重要叙事节点，不进随机日常曲库 |
| [The Restless Main](audio/the-restless-main.mp3) | 航海者情感主题；重要剧情、离岸或重启航程 |
| [Tides of the Nameless](audio/tides-of-the-nameless.mp3) | 克苏鲁剧情主题；首次接触未知与重大揭示 |
| [Salt and the Setting Sun](audio/salt-and-the-setting-sun.mp3) | 少数黄昏航行段落 |
| [The Candlelit Cabin](audio/the-candlelit-cabin.mp3) | 船舱、露营与休憩 |
| [Stars Below the Surface](audio/stars-below-the-surface.mp3) | 星空、极光与夜间奇观 |
| [The Bronze Beneath the Tide](audio/the-bronze-beneath-the-tide.mp3) | 远古遗迹与失落文明 |
| [Salt and Splintered Wood](audio/salt-and-splintered-wood.mp3) | 重大极端风暴，不作为所有下雨场景的背景乐 |
| [Sails Against the Horizon](audio/sails-against-the-horizon.mp3) | 远洋探索里程碑 |
| [Rite of the Sunless Sea](audio/rite-of-the-sunless-sea.mp3) | 古神登场或重大祭仪，不与普通遗迹共用 |
| [The Harbor Lantern](audio/the-harbor-lantern.mp3) | 重要归港、重逢或章节落幕 |
| [Anchor at Daybreak](audio/anchor-at-daybreak.mp3) | 黎明起锚、雨过天晴 |
| [The Quiet Latitude](audio/the-quiet-latitude.mp3) | 自由远航中偶尔触发，不进日常随机曲库 |

## 下一步

固定 OST 只按重要剧情或少数场景按需加载。普通日常配乐仍走程序化音乐，不把这批 MP3 加进日常循环或首屏预取。封面确认后独立整理；走正式接入前在实际场景试听与对白、风浪的混音、切换和静音。

本次逐首执行 `ffmpeg -v error -xerror -i <file> -f null -` 完整解码，并比对原文件 SHA-256；未做游戏实景混音或浏览器听感验收。
