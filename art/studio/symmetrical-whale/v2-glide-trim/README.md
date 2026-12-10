# 对称巨鲸 / v2-glide-trim

《孤帆》素材工作室候选。原模型体型细长、腹部喉褶明显，和 [座头鲸 #454](https://github.com/Ares-X/LonelySail/pull/454) 的昂身上浮姿态不同。本版只做水下滑行时的尾鳍与双胸鳍配平，不再做一套周期推进或浮出水面的动画。原始输入是 [对称巨鲸 v1](../v1/) 的 `model.glb`，基准 commit `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `ac10ae45691a01a63305030a82cffd89244b827d28bfbaf6d58c23db2af24a9a`。

| 文件 | 三角面 | GLB 字节 | 内嵌颜色贴图 |
|---|---:|---:|---|
| v1 比对原版 | 112,170 | 1,623,716 | 4096² |
| `model.glb` 近景 | 20,000 | 1,218,348 | 1024² |
| `lod-2.glb` 远景 | 7,200 | 477,908 | 512² |

两档均为单网格、单材质、单 primitive 的自包含标准 GLB，不需 Meshopt、Draco 或外部图片。保留原图中的蓝色皮肤、背部斑纹和喉褶，不额外制造法线贴图。glTF +Y 向上、+Z 鼻朝前；制作比例约为宽 0.400m × 高 0.173m × 长 1.000m，不等于实际鲸体尺寸或游戏水线。

## 滑行配平

`SymmetricalWhaleSkin` 含三个各自作用在连续原网格上的 shape：
- `FlukePitch`：尾柄向尾端渐进变形；
- `PortTrim`、`StarboardTrim`：模型局部 −X / +X 胸鳍各自独立，同向用于俯仰，反向用于侧倾。名称只定义模型坐标，不假定玩法方向；
- 正值都指相应鳍端朝局部 +Y。控制是归一化美术姿势，不是实际航向、俯仰或流体力学转角。头和躯干核心不变形。

`GlideTrimDemo` 是 10 秒中性→双鳍配平→左右侧倾→中性的工作室演示。游戏无需播放这段演示；运行时从静息开始，按当前玩法输入平滑改变三组权重。两个 LOD 结构相同，未实现无跳变的自动换挡。

```js
const template = await loadVoyageGLTF(approvedUrl, signal);
const whale = createSymmetricalWhaleGlide(template, { scale: authoredToGame });
scene.add(whale.root);

// pitch 和 bank 为 [-1,1]。位移、整体转身、水深和海洋受力由游戏负责。
whale.setTrim(pitch, bank);
whale.update(dtSeconds);

// 可选的工作室演示；调用 setTrim 恢复手动，并保留取消瞬间姿势。
whale.setDemo(phaseSeconds);

// 实例共享模板资源；最后一个实例离场后才释放模板。
whale.dispose();
disposeVoyageObject(template.scene);
```

## 复现

工具：Blender 4.3.2 / glTF I/O 4.3.47、Python（NumPy、Pillow 13.0.0）、Node 24、Three r187、esbuild 0.28.2、playwright-core 1.65.2。以下命令从本版本目录执行；独立临时目录须可解析 Node 依赖。浏览器脚本会核对实际玩家加载器和资源生命周期文件的内容。

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/symmetrical-whale/v1/model.glb" > work/source.glb
build() {
  mkdir -p "$1"
  node source/unpack.mjs work/source.glb "$1/expanded.glb"
  for row in "model 1024 20000" "lod-2 512 7200"; do
    set -- "$1" $row
    d=$1; name=$2; px=$3; tris=$4
    python source/resize.py "$d/expanded.glb" "$d/$name-sized.glb" --size "$px"
    blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- "$d/$name-sized.glb" "$d/$name-static.blend" --triangles "$tris"
    python source/build.py "$d/$name-static.glb" "$d/$name.glb"
  done
}
build work/A
build work/B
cmp work/A/model.glb work/B/model.glb
cmp work/A/lod-2.glb work/B/lod-2.glb
cp work/A/model.glb work/A/lod-2.glb .

for n in model lod-2; do
  blender -t 2 -b --python-exit-code 1 --python source/audit_glb.py -- "$n.glb" "$n.geometry-qa.json"
done
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work/results "$GAME"
python source/compose.py work/results . --rebuild work/B
```

## 实际验收

- 实拍式独立渲染 `preview.webp`、同机位原版/近/远对比 `preview-compare.webp` 和配平局部实渲 `preview-trim.webp`，都不是游戏截图。六机位静息轮廓重叠最低近景约 99.79%，远景约 99.47%。
- 每个 LOD 从实际导出 GLB 检查 309 个姿势，无新增非相邻面相交、翻面、零面积面或 UV 接缝位移。近景有一对继承自静息几何的既存重叠，远景未测到既存重叠；没有把局部取样称为全局碰撞证明。
- 真实 Chromium 软件 WebGL2 验证双胸鳍正负方向、尾鳍偏移、30/60/120Hz 一致性、演示切回手动无跳变、两实例独立和取消/释放。各原生 shape 的最大位移在 1m 制作规格为 3.57/1.99/1.99cm；游戏接口限幅更小，并非推进力。两档按同一原件独立重建逐字节相同。细节和散列在 `validation.json`。
- 未验证真实海面、阴影随天气、真机 GPU 帧率、实际游戏场景与物理行为，不替换程序化鲸或已经进入验收的座头鲸。
