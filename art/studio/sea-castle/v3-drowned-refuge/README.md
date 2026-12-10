# 海堡 · 沉潮遗所候选

近岸夜航时，从雾中望见一座废弃的海上遗所：折断的最高塔、冷灰绿片岩、浪湿近黑的基岩、带盐壳的旧砌墙；临海一侧留下半淹的石门。没有眼睛、符文、色光或附会的剧情。源方向来自《孤帆》`src/world/landmarks.js` 的 `buildReefRemains` / `buildDagonTablet`、`src/shaders/vessels.js` 的 `drownedStone`、`src/world/sky.js` 海雾逻辑与 `src/voyage/catalog.js` 的「拉莱耶 · 雾后的灰影」/「达贡碑礁 · 雨里的背脊」。并非把已有海堡直接调暗，也不把该候选当成正式拉莱耶场景。

- 输入：仓库已保留的 `art/studio/sea-castle/v1/model.glb`，提交 `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `58fa76f71cb5e2a8144052337659b0762d13a8276f8dbdcb506ea8c57da25b23`。
- 输出：`model.glb`，1,377,880 字节、43,582 三角面、30,963 顶点、1 网格 / 1 材质 / 1 绘制图元。无解码扩展、骨骼或自发光。镜头下方的临潮石门为实体，不是黑贴图；后面仍是岩体，不是可走通的入口。最高塔沿 65 点边环真实切开并盖上折断面。
- Y-up，中心原点，原横向/纵深与底点不变。新顶部 Y = 0.30708，原 0.49683；这一变化是有意压低的轮廓。建模 X 约 1.00、Z 约 0.784，归一化场景单位，不能当成最终岛屿的米数。底面 Y = −0.496826171875；按目标宽度缩放后再按海岸地形安放。
- `loadVoyageGLTF` 读取单个内嵌 512² 灰度石材图、两张 2² 中性兼容贴图及原有线性 RGB 顶点色。沿用 `loadVoyageSolid` 时保留岩、墙、塔顶的顶点颜色，但不显示贴图。可用作中远景视觉；没有创作专用碰撞或 LOD，不作可探索建筑。没有改正式地图、启动布置、近景表演或生产。

## 复建与实测

初始灰石样本只留于 [原试验提交](https://github.com/Ares-X/LonelySail/commit/94fcc1d95dc2d9d945346be70f34ced9c3045f5a)，未加入此版本。比较用样本可从该提交取出。


```sh
python3 -m pip install numpy Pillow
python3 source/build.py /abs/path/to/art/studio/sea-castle/v1/model.glb pre-webgpu.glb
python3 source/prepare-native-castle.py pre-webgpu.glb model.glb
LS_RUNTIME_ROOT=/abs/path/to/LonelySail CHROMIUM=/abs/path/to/chromium \
  node source/render.cjs /abs/path/to/previous-ashlar.glb model.glb
LS_CASTLE_V1=/abs/path/to/raw-v1.glb LS_RUNTIME_ROOT=/abs/path/to/LonelySail \
  LS_ASSET_TEST_REPO=/abs/path/to/LonelySail CHROMIUM=/abs/path/to/chromium \
  node source/test-game-loader.cjs
```

`render.cjs` 固定相机与光照，在同一 Chromium 软件 WebGL2 和 Three r187 上比较上轮海堡材质和本轮模型。雾海是独立的本地验证场景，用局部低机位、海面和雾检查可读性，不是游戏截图。独立模型一 draw，雾海场景加一 draw 海面；镜头无已观测 WebGL 或页面错误，不等于真机性能验证。加载检查用上述固定提交的实际 loader 源码并用本地 Blob 替代启动页缓存接口：原版/新版均能加载，新版颜色归一化，重复实例与纹理销毁独立，预取消无请求；定向射线验证门心 0.084 单位深度无遮挡，继续才遇后岩，左右柱和横梁都命中。


### 原生 WebGPU 兼容（b3c38a8）

原材质在原生道具渲染器没有对应变体。保留全部原 GLB BIN 数据与两面渲染，从原先始终不透明的 RGBA 读取原 RGB，补上 2×2 白色 AO、强度为 0 的平法线，及默认 IOR 1.5，匹配现有材质变体。几何、纹理、比例都未重写。

本地实际游戏道具管线的两档雾实绘通过；Three/WebGL2 同条件三视角复核：轮廓 IoU 全为 1.0，两视角完全相同，另一视角仅 2 像素差 1/255。未验正式关卡、可步入性或目标真机性能。见 `source/native-webgpu-proof.json` 和 `source/material-parity-proof.json`。

```sh
LS_RUNTIME_ROOT=/path/to/LonelySail node source/test-native-webgpu.cjs /tmp/sea-castle-proof
```
使用已安装项目依赖的运行时 checkout；默认桌面 Chrome，可用 `CHROMIUM` 指定本机可执行文件。成品 SHA-256：`e69bfb2122a4af6f2fafee3566c1fb34a6d5735bed2cce083f0723be6f376ab4`。
