# 海怪 Kraken / v2-drift

《孤帆》素材工作室候选。沿用现有 [Kraken v1](../v1/) 的蓝黑皮肤、吸盘、眼睛和齿列，缩减几何和贴图，并给原模型的两个卷须末端加上缓慢错相的漂动。它不是克苏鲁，没有新增游戏遭遇或改动现有资产引用。原始输入留在 v1：`model.glb`，版本 `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `80d6cb9ed83901f474e1e3c62cdc85a857bc4a581701d47cf71cf84d4bf56448`。

| 文件 | 三角面 | GLB 字节 | 内嵌贴图 |
| --- | ---: | ---: | --- |
| v1 比对原版 | 1,000,044 | 6,473,800 | 3 × 2048² |
| `model.glb` 近景 | 35,988 | 2,895,264 | 3 × 1024² |
| `lod-2.glb` 远景 | 10,978 | 1,110,408 | 3 × 512² |

两版均为一个带切线的 PBR 网格、一个材质和一个绘制项；Color、Normal、金属度/粗糙度纹理完整内嵌，不需要 Meshopt、Draco 或外部纹理。坐标为米制 +Y 向上、+Z 向前，近景包围盒约宽 1.000m、高 0.938m、深 0.768m，原点在几何中心附近。这是**制作尺寸**，并非商定的游戏体型或水线。注意源 GLB 朝 +X，v2 已转正，不需复用 v1 的旋转。远景压低了皮纹、吸盘和齿缘细节，不用于面部特写。

## 动画接入

`KrakenSkin` 保留连续表面，不切成独立触须。两组可编辑、互不重叠的形态键 `UpperCurl`、`LowerHook` 依据原始网格的连接关系渐变，脸、眼、其余触须和背壳不跟着扭动。两版各带一个 8 秒无缝循环 `Drift`；默认 GLB 权重为第 0 秒动作，为比对静息轮廓才手动设为 0。没有新增骨骼、碰撞体、水动力、物理水线，亦未开关游戏阴影。海浪、玩家距离和世界变换由接入方控制。

```js
// 游戏用现有 loadVoyageGLTF + disposeVoyageObject。
// 直接保留或引入 source/runtime.mjs；不要在生产代码引用 art/studio 文件路径。
const template = await loadVoyageGLTF(approvedModelUrl, signal);
const a = makeKrakenDrift(template, {scale: authoredToGame, phaseSeconds: 0.7});
const b = makeKrakenDrift(template, {scale: authoredToGame, phaseSeconds: 4.3});
scene.add(a.root, b.root);
const update = dtSeconds => { a.update(dtSeconds); b.update(dtSeconds); };
const teardown = () => { a.dispose(); b.dispose(); disposeVoyageObject(template.scene); };
```

实例独立运行计时和权重，共享模板网格、材质及纹理，最后一个实例离场后才释放模板。两个 LOD 的 `Drift` 相位一致，可在切换时向新实例传同一相位；这里不包含自动换挡、无跳变交叉淡入或水下折射。优先在有实际场景尺度、遮挡和渲染预算时接入。

## 复现和验收

工具：Blender 4.3.2 / glTF I/O 4.3.47，Pillow 13.0.0，Node 24、Three r187、esbuild 0.28.2、playwright-core 1.65.2。下列命令从该版本目录执行。验证使用拥有指定游戏文件的已检出工作树；验证脚本核对真实游戏加载器文件内容 SHA。独立临时目录须可解析上述 Node 依赖。

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/kraken/v1/model.glb" > work/source.glb
node source/unpack.mjs work/source.glb work/source-expanded.glb

build() {
  name=$1 size=$2 triangles=$3
  python source/resize.py work/source-expanded.glb "work/$name-source.glb" --size "$size"
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- "work/$name-source.glb" "work/$name-static.blend" --triangles "$triangles"
  blender -t 2 -b --python-exit-code 1 --python source/deform.py -- "work/$name-static.blend" "$name.glb" --save-scene "work/$name-editable.blend"
  blender -t 2 -b --python-exit-code 1 --python source/audit_glb.py -- "$name.glb" "$name.export-audit.json"
}
build model 1024 36000
build lod-2 512 11000

CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work/results "$GAME"
python source/compose.py work/results .
```

- `preview.webp` 为候选独立渲染。 `preview-compare.webp` 是原版、近景、远景同机位对比，`preview-motion.webp` 是实际动作截图和同机位局部放大；均非游戏截图。
- 五机位静息最小轮廓交集比近景约 **99.54%**、远景 **98.54%**；512² 远景的细微皮纹对比变弱，近距离使用近景。
- 两版各核验导出 GLB 的 241 个实际关键帧 + 9 组手动权重组合，活动区没有发现不相邻三角面相交，也没有 UV 接缝位移；近景测得局部边长比 0.872–1.174，远景 0.901–1.128。样本不是任意物理载荷或全局碰撞证明。
- Chromium + SwiftShader WebGL2 实测使用项目加载器。同一模板两个实例可独立播放，循环/暂停/重复销毁、加载前及请求中取消、最终释放都通过。近景上、下卷须端在 1m 制作规格下实测约 **4.66cm / 5.51cm**；测量脸、左侧和背壳静止。完整可复跑证据见 `validation.json`。
- 未经过实际游戏水面、设备 GPU 帧率、WebGPU、多个实体同时出现或正式场景体型验收。本包只进入 Studio 候选，需另提接入 PR，不能据此视为已上线。
