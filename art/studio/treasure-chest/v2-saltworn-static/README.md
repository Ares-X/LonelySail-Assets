# 盐蚀船用宝箱 / v2（静态候选）

从仓库已有宝箱保留拱盖、铁箍、铆钉、把手和红棕木纹，减少媒体负担，并在底座、接缝和迎浪拱顶做局部海盐磨蚀。没有塞进游戏或替换任何现有物件；这是闭合、可摆放的海堡、舱室、打捞陈设候选，不是可互动开箱。

## 从项目接手

- glTF 米制，+Y 朝上，+Z 是带锁扣的一侧。原点在底座平面，近景约 **0.996 × 0.635 × 0.646 m**（XYZ），保留原始比例，不需在引擎里为这份资产单独转向。
- `model.glb` 近景；`lod-2.glb` 远景。两个文件都只有一个材质 primitive、三张内嵌 PBR 图，不需要额外解码器。准确的面数、字节、SHA-256、贴图尺寸见 `metadata.json`。
- 如正式接入，采用基准 [`loadVoyageGLTF`](https://github.com/Ares-X/LonelySail/blob/b270e3a6c52b9add60f51040ef9847a43adde294/src/render/scene/asset-gltf.js) 保留颜色、法线及粗糙度；`loadVoyageSolid` 是扁平静态合批接口，不应据此声称 PBR 原样保留。用场景自己的位置、LOD、碰撞、阴影和释放策略。
- **不可开合**：V1 焊点连通主片有 93,701/98,762 面，把拱盖、底箱、锁扣和背后铰链连在一起。拟合接缝截面 Y=0.061 m 时切过 107 段后铰链接口和 46 段前锁扣接口；直接切盖会留下断开的金属件和没有内衬的切面。如要互动，下一版应独立重建暗木内腔、盖内面、后铰轴/连接件、活动锁扣。不能把目前的固定缝隙当作独立盖、锁舌或碰撞数据。

## 重建

原始输入为 `art/studio/treasure-chest/v1/model.glb`，SHA-256 `7b245f2896d61262487ce9bb23b07c0dfad89057384fe25694ad2e631f485b2b`，基准分支快照 `b270e3a6c52b9add60f51040ef9847a43adde294`。没有引入其它原件，也不重复提交已有大模型。烘焙用每个有效 UV 像素的原三角形位置和法线，而不是一张均匀白漆贴图。Blender 4.3.2、Python 3、NumPy、SciPy、Pillow、Three r187 与 Chromium/Playwright。

```sh
# 在 repo 根目录 npm ci --ignore-scripts --no-audit --no-fund 后，从本候选目录运行：
mkdir -p work
git show b270e3a6c52b9add60f51040ef9847a43adde294:art/studio/treasure-chest/v1/model.glb > work/source.glb
python source/bake.py work/source.glb work/near-input.glb --lod near
python source/bake.py work/source.glb work/far-input.glb --lod far
blender -t 2 -b --python-exit-code 1 --python source/build.py -- work/near-input.glb work/model.glb --triangles 28000
blender -t 2 -b --python-exit-code 1 --python source/build.py -- work/far-input.glb work/lod-2.glb --triangles 8000
# PINNED_GAME 指向上述 b270e3a6 游戏源代码；校验脚本会比对实际加载模块的 Git blob SHA。
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work "$PINNED_GAME"
python source/compose.py work .
python source/metadata.py . work/verify.json
```

`preview-compare.webp` 为等尺度同灯、同相机原版和两档模型；`preview.webp` 为独立场景中箱底接地和材质效果。验收数据在 `validation.json`（固定前、后、端、斜上和顶视角；普通加载、真实渲染、材质/贴图清理）。不把软件渲染当真机帧率，也没有验证正式关卡、整包离线、开箱动作、舱内碰撞或实物水线。

