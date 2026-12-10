# 深海鱼 #451 · 可选 LOD 换档适配器

这是素材分支上 `v2-swim` 的可选控制器，不接入默认孤帆，也不修改任何原模型、原有档位资源、`animate.mjs`、打包或加载策略。只用于复用 `createDeepSeaFish` 且骨骼和 `Swim` 轨道已验证相同的 `model.glb` / `lod-2.glb` 组合。

## 宿主如何接

```js
import { createDeepSeaFishLOD } from './source/fish-lod.mjs';
// loadVoyageGLTF and disposeVoyageObject come from the pinned game loader.
const urls = { near: modelUrl, far: lod2Url };
const fish = createDeepSeaFishLOD(async (tier, { signal }) => {
  const gltf = await loadVoyageGLTF(urls[tier], signal);
  return { gltf, release: () => disposeVoyageObject(gltf.scene) };
}, { lengthMeters: 1, castShadow: true, receiveShadow: true });
scene.add(fish.root);
// At the host update: fish.update(realDt, swimRate);
// fish.setProjectedSize(projectedLengthCssPx, { pinNear: examining });
// At the host removal: fish.dispose();
```

- 必须用 `loadVoyageGLTF`，而不是 `loadVoyageSolid`。后者把场景压成静态 position/normal/color/indices，海鱼骨骼、动画及原纹理材质不会保留。
- 远/近默认条件是宿主估算的 CSS 像素鱼身长度 ≤64 切远、≥96 切近，中间沿用当前意向。调用 `setProjectedSize` 才启用自动选择；首次加载完成前也可直接选择远档，这时没有旧鱼可显示。近看、检查、拍图时给 `pinNear: true`，并在检查持续期间每次调用都传。已显示远档的情况下，近档如果还没准备好，会继续显示旧远档，不会短暂消失；靠近时未提交的远档不得再提交。64/96 只是可替换的宿主试验起点，不是实际游戏水下画面验收标准。
- 切档在 GLB 可用后取正在播放的实时相位，而非记录发请求时的相位。`fish.root` 的位置、旋转、比例和父节点保持同一个对象；根部局部变换由宿主控制。固定 `castShadow`、`receiveShadow` 和 `layersMask` 会用于每次新实例。LOD0/LOD2 本来有不同贴图/材质像素和几何精度，**不跨淡、不保证像素不跳或画面完全一样**。不要直接改借用的材质，否则会影响共同使用者。没有在根外保留隐式参考、自动预载或增加画质档数。
- 加载函数每次成功返回一个独立租约 `{ gltf, release() }`；若使用缓存，每份租约只减自己的引用，缓存拥有者最后才销毁共享材质、贴图和几何。鱼实例只销毁自身的动画混合器/骨骼，调用者仍负责在退出时释放缓存。请求失败保留旧鱼，不会每帧重试；可显式 `retry()`，或下一次跨过另一个档位重新尝试。切换瞬间可能同时持有两套模型，不能宣称降低峰值内存、带宽或真实水下 FPS。

## 隔离验证

使用 #451 头 `a5e711edb0bd15c245d72aa5f2619f88057af7ae` 的原 GLB 和原 `animate.mjs`，以及 `b270e3a6c52b9add60f51040ef9847a43adde294` 的游戏 Loader。浏览器脚本核对三个 Loader 源文件的 Git blob，以及两个 GLB/动画脚本的 SHA-256 和 Git blob，不需要 Mac 私有模型。Chromium 158.0.8127.0、Three 0.187.0、esbuild 0.28.2、playwright-core 1.65.2，软件 WebGL2。这是公开草稿资源的隔离局部验证，不是性能、实体 GPU 或游戏实装证明。

- 延迟请求、拒绝后旧鱼持续可见；离开远视距的旧请求即使不理取消，旧解码晚于新请求成功也不能提交，租约仅回收一次。非法 Swim 时长拒绝，仍可显式重试；销毁时取消悬挂请求，其迟到实例会释放。
- 实际旧鱼相位从请求时 0.9020 s 到提交时 1.4964 s；同相位的两层 24,000→7,000 三角面，实际回来仍是 24,000，循环后相位 0.3874 s。最大关节世界位置差约 2.8e−17 资产单位、世界矩阵最大元素差约 3.3e−16。两个独立实例共享源几何时，先释放一个不销毁另一个的几何或贴图。
- `preview-lod-handoff.webp` 是同一正交相机/距离、同一实时相位切档前后的**实际**画面，原鱼身范围 41 像素，前后都按同一倍率放大。没有重复宣称此前的静态轮廓或品质比较。

在隔离目录准备 `assets/model.glb`、`assets/lod-2.glb` 和原 `animate.mjs`；将以 `source/` 开头的适配器/测试复制到隔离目录，`pinned/src` 指向 b270 的源码，`node_modules` 为上面的开发依赖。所有输入公开已知，只读。示例运行：

```sh
node --check fish-lod.mjs
node --check verify-lod-browser.mjs
node --check verify-lod-runtime.mjs
CHROMIUM_PATH=/path/to/chromium node verify-lod-runtime.mjs
# 可选重画 QA 图片，Pillow 13.0。
python compose-lod-proof.py
```
