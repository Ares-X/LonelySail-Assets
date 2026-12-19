# 海图铜版刻绘 v1

用于《孤帆》海图，游戏基线 23ddddc7，关联 Ares-X/LonelySail#289。由项目使用 OpenAI 内置图像工具按文字生成，未上传或拼入影视截图。生成参数和提示词见 [prompts.json](source/prompts.json)。原稿按项目生成素材保存，仅将合成的游戏图版加入正式清单。原图未列入工作室公开展示。

在本仓根目录用 Node 24 或更新版本执行。打包依赖使用游戏仓已锁定的 @napi-rs/image 1.16.1。

```sh
node tools/asset-objects.cjs restore art/studio/chart-engraving/v1/original/coasts.png art/studio/chart-engraving/v1/original/seas.png
mkdir -p assets/ui
NODE_PATH=../LonelySail/node_modules node art/studio/chart-engraving/v1/source/pack.cjs
```

输出为 1152×1920 的 assets/ui/chart-landmarks.webp。每行三格。前三行依次为灯塔、石拱、三针礁、风剪松、港镇、神殿、帆船、鲸、山脉，每格 384×384。接着四行对应游戏十二海，每格 384×192。用正片叠底保留羊皮纸纹理。原有四格版由 891fdfb2 开头的清单固定。
