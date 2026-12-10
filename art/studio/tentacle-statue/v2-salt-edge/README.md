# 触须石碑 / v2-salt-edge

《孤帆》素材工作室候选。沿用 [触须石像 v1](../v1/) 的锥形石身、原有刻纹、隆起触须和两层圆形基座。它是固定建筑物，不是活体，也不替换 [达贡祭像 #457](https://github.com/Ares-X/LonelySail/pull/457)、克苏鲁翼像或游戏里程序化的深渊独石。可作为靠海遗迹或小型建筑旁的静态标记；不新增地点、故事或铭文。

原始输入仍在 `art/studio/tentacle-statue/v1/model.glb`，基准 `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `f2dfe32b4689632d763e9f879252e340a2a5af089f11c70ec9fdab0cb87dd3ee`。

| 文件 | 三角面 | GLB 字节 | 颜色 / 法线 / 金属粗糙贴图 |
|---|---:|---:|---|
| v1 比对原版 | 37,219 | 5,290,864 | 2048² / 2048² / 2048² |
| `model.glb` 近景 | 24,000 | 2,528,500 | 2048² / 1024² / 1024² |
| `lod-2.glb` 远景 | 9,200 | 1,065,080 | 1024² / 512² / 512² |

两档均为普通自包含 GLB，单网格、单材质、单图元，无 Decoder、远程贴图、动画、骨骼或发光。+Y 向上，浮雕正面朝 +X；原制作座标和原点保留，尺寸约宽 0.539m、高 1.000m、深 0.543m，底部约在本地 `Y=-0.50014`。摆放时用实际礁台接触面与模型缩放计算高度，不默认把原点落在地面。不提供碰撞体。

## 石材处理

从原网格的三维高度和圆周推导基座已有两层外缘的盐线：斑驳但集中在这些外露石边，保留原有亮绿苔。侧边的两道窄水迹只走沿原浮雕边缘，不重绘原有字形或头部。位置映射按原 UV 三角面光栅化，重叠 UV 的其他石块不承受无关染色。盐迹改变局部粗糙度；没有整张贴图的滤镜或噪声填充。

导出时保住实际支座边缘与雕刻伸出的 1,332 个原始坐标，并生成角度分割法线；v1 没有顶点法线。金属度/粗糙度的 PNG 在缩小后量化，单通道舍入最多 2/255。近景保留原分辨率的颜色图；远景不用于细看刻纹、射线交互或玩家物理。

## 复现

采用 Blender 4.3.2 / glTF I/O 4.3.47、Python（NumPy、Pillow 13.0.0）、Node 24 / Three r187 / esbuild 0.28.2 / playwright-core 1.65.2。从候选目录执行：

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
export PYTHONDONTWRITEBYTECODE=1
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/tentacle-statue/v1/model.glb" > work/source.glb
build() {
  d=$1
  mkdir -p "$d"
  python source/finish.py paint work/source.glb "$d/paint.npz"
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- work/source.glb "$d/near-base.glb" --triangles 24000
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- work/source.glb "$d/far-base.glb" --triangles 9200
  python source/finish.py finish work/source.glb "$d/paint.npz" "$d/near-base.glb" "$d/model.glb" --size 2048
  python source/finish.py finish work/source.glb "$d/paint.npz" "$d/far-base.glb" "$d/lod-2.glb" --size 1024
}
build work/A
build work/B
cmp work/A/model.glb work/B/model.glb
cmp work/A/lod-2.glb work/B/lod-2.glb
cp work/A/model.glb work/A/lod-2.glb .
python source/finish.py finish work/source.glb work/A/paint.npz work/A/near-base.glb work/neutral.glb --size 2048 --neutral
blender -t 2 -b --python-exit-code 1 --python source/audit.py -- work/source.glb model.glb lod-2.glb geometry-qa.json
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work/neutral.glb work/results "$GAME"
python source/compose.py work/results work/A/paint.json . --rebuild work/B
```

## 验收

- `preview.webp` 为独立实绘；`preview-compare.webp` 是原版/近景/远景同机位图；`preview-finish.webp` 用**同一近景网格**对照上色前后，不把减面或光照变化冒充材质效果。测试中的材质变化集中在两侧雨痕和基座边缘，主体刻纹与头冠在阈值内无变化。
- 两档 441 个基座射线全部保住，接触高度相对原件最大差约 0.0054mm。近景 1,146 个共同命中雕刻面探针的最大深度差约 0.30mm；远景 p95 约 0.76mm，另有一个狭窄遮挡点首命中深度差约 46mm，因而远景不作近距离检查或碰撞。
- 六同机位真实 WebGL2 软件渲染验证近/远最小轮廓重合约 99.99% / 99.87%。使用实际游戏加载器，双实例资源独立，加载中止和完整释放通过，两个 GLB 分别独立重建逐字节相同。见 `validation.json`。未验证游戏内摆放、真机帧率或全场景验收。
