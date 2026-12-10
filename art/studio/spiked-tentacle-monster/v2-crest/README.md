# 尖刺触须海怪 / v2-crest

《孤帆》素材工作室候选，和 Kraken、独眼异形、克苏鲁分别是不同素材。本版不新增物种设定；保留 [v1](../v1/) 的深青色外壳、红棕触须和尖刺轮廓。只有原模型上扬的那根尖刺触须会抬起、短暂停住再回落，头部、躯干和其他触须保持原姿势。原件保留于 `art/studio/spiked-tentacle-monster/v1/model.glb`，基准 `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `c0760b50e40fa4ef802c3ab3b83cd5f22c222450d68aef7230a87a5a71d8fdde`。

| 文件 | 三角面 | GLB 字节 | 内嵌贴图 |
|---|---:|---:|---|
| v1 比对原版 | 804,218 | 5,969,496 | 3 × 4096² |
| `model.glb` 近景 | 35,667 | 2,451,688 | 3 × 1024² |
| `lod-2.glb` 远景 | 11,667 | 932,600 | 3 × 512² |

两版均为一个 PBR 网格、一材质、一 primitive，自包含颜色、法线和金属度/粗糙度贴图。不需 Meshopt/Draco 或外部纹理。原件朝 +X；v2 已转到 +Z 朝前、+Y 朝上、单位为米，制作尺寸约为宽 1.0m × 高 0.441m × 深 0.866m。没有指定正式水线、碰撞和场景比例。512² 版本适合远看，近看尖刺和甲壳细纹则用近景。

## 动作

`SpikedTentacleSkin` 为原连通表面，唯一 morph 为 `SpineCrest`。按原网格连接关系固定根部，位移随拓扑距离渐进，尽量让远端尖刺作为同一截面运动；未把尖刺切成悬空组件。内嵌动画 `Crest` 长 7 秒，首尾均是静息，以便只播放一次或循环。两版试出同一保守形变量；约 5.35cm 角尖位移、2.76cm 向上行程为 1m 制作尺度下的实际浏览器测量。

```js
const template = await loadVoyageGLTF(approvedUrl, signal);
const actor = createSpikedCrest(template, { scale: authoredToGame });
scene.add(actor.root);

// 只在所需时播放一次，播完回静息；或者用 setAmbient(phaseSeconds) 循环。
actor.start();
actor.update(dtSeconds);

// 实例只销毁自身的动画和节点。最后一个实例离开后才释放共享模板。
actor.dispose();
disposeVoyageObject(template.scene);
```

`stop()` 立即清回静息，`update(dtSeconds,0)` 暂停。不包含自动 LOD 淡换或世界尺度调节。还没有游戏内水面、受力或遭遇接入，不应即刻替换上线资产。

## 复现

Blender 4.3.2 / glTF I/O 4.3.47，Python（NumPy、Pillow 13.0.0），Node 24 / Three r187 / esbuild 0.28.2 / playwright-core 1.65.2。从候选目录执行，确保本机能解析 Node 依赖。以下测试使用实际游戏加载器，并核对该版相关游戏文件内容。

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/spiked-tentacle-monster/v1/model.glb" > work/source.glb
node source/unpack.mjs work/source.glb work/expanded.glb
build() {
  name=$1 size=$2 triangles=$3 output=$4
  mkdir -p "$output"
  python source/resize.py work/expanded.glb "$output/$name-sized.glb" --size "$size"
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- "$output/$name-sized.glb" "$output/$name-static.blend" --triangles "$triangles"
  blender -t 2 -b --python-exit-code 1 --python source/deform.py -- "$output/$name-static.blend" "$output/$name.glb" --save-scene "$output/$name-editable.blend"
}
build model 1024 36000 work/A
build lod-2 512 12000 work/A
build model 1024 36000 work/B
build lod-2 512 12000 work/B
cmp work/A/model.glb work/B/model.glb
cmp work/A/lod-2.glb work/B/lod-2.glb
cp work/A/model.glb work/A/lod-2.glb work/A/*.geometry-preflight.json .

for name in model lod-2; do
  blender -t 2 -b --python-exit-code 1 --python source/audit_glb.py -- "$name.glb" "$name.geometry-qa.json"
done
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work/results "$GAME"
python source/compose.py work/results . --rebuild work/B
```

## 实际验收

- `preview.webp` 是实际候选渲染，`preview-compare.webp` 为原版、近景、远景同机位同曝光对比，`preview-crest.webp` 为真实四个动作时刻和局部放大。均为独立样例，不是游戏画面。
- 真实 Chromium WebGL2 测五个静息机位及完整动作，实际项目加载器、单次播完、暂停、循环、两实例独立、请求取消、重复释放均通过。原版同机位轮廓重合近景超过 99%，远景超过 98%；原贴图亮暗有所保留，远景微小尖刺稍粗。
- 两个 GLB 均检查 292 个姿态（211 个真实导出关键帧及 81 个手动取样），无新增活动表面交叉、无翻面、无接缝位移。远景静息已存在一对非邻接面重叠，本版没有新增重叠；未把这个局部检查当成全局物理证明。清理原版留下的零面积面后，交付文件无零面积面。
- 尖刺远端采样边长在休息长度的约 99.1%–100.9% 间，躯干检测区域运动为零。具体验证和 SHA 见 `validation.json`。没有实测实际海面、水下光照、真机帧率、物理碰撞或生产场景。
