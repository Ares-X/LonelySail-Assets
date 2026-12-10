# 丹霞·可拾取的单筒望远镜

独立素材工作室候选，不替换 `assets/vessels/cabin-spyglass.glb`，不接玩家操作或发布。原件从项目正式素材目录取；作者、项目许可与原制作记录见 `assets/catalog.json`。原件 SHA-256 为 `a4a91a47ca31f0a02dd072da1aada99b0a7f1f4ad58ddf7d94acb88e69241b49`。最终为 `734ef65afb3cfa6c010daf2195e45eb9b9977c9dd0e2aa3cf5bee864c4b3eec1`。

- 保留原光学总成的顶点与材质；玻璃、黄铜、皮包、铁件仍按原材质。木托拆开，在背面的贴合处留让位，增加两块顺着实际筒身形状采样的皮衬。
- 模型米制，+Y 向上，原镜筒轴 +X，原长度约 0.32 m，底面和包围盒不变。游戏表面坐标 `[-0.5,1.242,-2.72]`、绕 Y 旋转 π/2。
- 用实际 `loadVoyageSolid` 和原材质映射验证原 6,964 面、新 8,018 面，位置与尺度一致。现有加载器会把两组节点铺平成一个静态 draw；真做拾取时需要将镜筒与托架保留为两组，或为镜筒单独生成可动 draw，再接玩家动作。Studio 的原生 glTF 实例可直接按 `Spyglass_Telescope` 调起放，不影响托架。示例控制器的 0–0.08 m 上移仅用来验取出，不模拟握取。
- 精确 GLB 重新导入后，多组采样最近落座间隙约 0.54 mm，0–80 mm 共 161 个竖直抬升姿态无交叉。Chromium 局部灯光、两个实例互不影响，抬升和复位通过。真实舱内行走、玩家操作和低端帧时间未验证；保留原默认资产。

## 重建（Python 3，Blender 4.3.2）

从仓库根目录运行。使用临时目录可保留原件不变：

```sh
w=$(mktemp -d)
cp assets/vessels/cabin-spyglass.glb "$w/stock.glb"
cp art/studio/cabin-spyglass/v2-liftable-lens/source/*.py "$w/"
cd "$w"
export SPYGLASS_OUT="$w"
python3 partition-spyglass.py
blender -b --python-exit-code 2 --python seat-relief.py
python3 graft-seat.py
blender -b --python-exit-code 2 --python seat-fitted-liners.py
python3 graft-liners.py
```

用 `spyglass-seat-fitted.glb`，不要用 Blender 中间导出覆盖原镜筒。
