# 鸬鹚灯岬气氛参考 · 开局破帆小船

独立静帧，使用最终交付的可上车 GLB 本体（字节未改）。按 7 m 船长等比缩放，眼高 1.72 m，水线与船体姿态只为静帧定位。海、灯塔、礁岸、云与雨均为预览现场程序生成，不是《孤帆》运行截图，不是渲染改造，也未校准进游戏的水线、碰撞或受力。此图只补充展示雨雾里船的识别度，原船同机位 A/B、近景和实际资产测试仍见正式交付。

复现（仓库依赖已安装；Node 和 Pillow）：

```sh
LS_RUNTIME_ROOT=/path/to/LonelySail CHROMIUM=/path/to/chromium \
node source/rain-preview/render.cjs model.glb /tmp/sloop-rain
python -c 'from PIL import Image; Image.open("/tmp/sloop-rain/preview-rain.png").convert("RGB").save("/tmp/sloop-rain/preview-rain.webp",quality=91,method=6)'
```
