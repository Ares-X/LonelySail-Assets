# 序章破木船 G3

只供《孤帆》暴雨序章接入验收；不是玩家可以获得的低级船。本版本待审核，`publish:false`，不公开到 Studio，不改游戏正式素材锁或默认船。

## 成品与制作源

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `model.glb` | 375748 | `e3350d5e7b65cf5ae7e330de6a9923ba59fb046b327415fc9365e9f9d61e9b00` |
| `authoring-source.blend` | 3310128 | `0387f394027ef1e5c582a88942877faa26c0555873db7c9b0f85367db53134b9` |

两个媒体对象都在私有 R2，按 `objects.json` 的内容哈希键恢复。Blender 文件是 G3 实际使用的 G2 可编辑制作底稿，配合同目录的 `author-g3.py` 重建 G3，不是把 GLB 倒导成的最终 Blender 工程。使用项目内传入的原素材与二次修改。R2 归档不等于公开展示授权。

## 复现与接入

在有素材桶读取权限的环境，从仓库根目录执行：

```sh
node tools/asset-objects.cjs restore \
  art/studio/starter-sloop/v3-prologue-wreck/model.glb \
  art/studio/starter-sloop/v3-prologue-wreck/authoring-source.blend
asset_dir="$PWD/art/studio/starter-sloop/v3-prologue-wreck"
work="$(mktemp -d)"
mkdir -p "$work/g3"
cp "$asset_dir/authoring-source.blend" "$work/G2-woodline-appearance-private.blend"
blender -b --python "$asset_dir/author-g3.py" -- "$work/g3"
```

制作验证使用 Blender 4.3.2。脚本在临时目录输出 GLB、渲染和校验 JSON。作游戏验收时优先使用已按哈希锁定的 `model.glb`，不要以局部预览替换锁定字节。Y 向上、+Z 船首，3,032 三角、22 网格、13 挂点；舵轴节点为 `helm.rotor.Y-pivot`。未烘焙成品动画；船只姿态、风帆、物理和输入由游戏负责。

## 验证

- 本轮私有桶从空缓存实际 GET 两个对象，总计 3,685,876 B；两份均与原件逐字节相同。
- 原资产记录：标准 GLB 自带一张贴图；记录中导出前后挂点差 0 m，按渲染三角比较的几何不变。软件 WebGL2 游戏验证：普通入口零新增 G3 请求，序章首个可控帧绘制 G3，实际按键航行 484.026 m 抵港。详见 [游戏 #677](https://github.com/Ares-X/LonelySail/issues/677#issuecomment-7652890748)。
- 未验真机 WebGPU 高／低档、触控及实际发布网络。本稿只登记，不改渲染、游戏触发或发布设置。
