# 独眼触须异形 / v2-gaze

《孤帆》素材工作室候选，非 Kraken 或克苏鲁。沿用 [v1](../v1/) 的蓝色外壳、触须和金灰色独眼，不改原有艺术设定。近景保留原版完整几何，只给实际网格中的凸面角膜增加凝视偏移；原模型没有眼睑或独立眼球，因此**不做眨眼**，不新增悬浮眼球。原始输入位于 `art/studio/one-eyed-aberration/v1/model.glb`，基准 commit `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `1f0e8dd1d5fef9252d7d69d04f47d8203bdc35c52ac08bae1c52af4c66065bbe`。

| 文件 | 三角面 | GLB 字节 | 内嵌贴图 |
|---|---:|---:|---|
| v1 比对原版 | 11,986 | 1,891,096 | 3 × 4096² |
| `model.glb` 近景 | 11,986 | 947,880 | 3 × 1024² |
| `lod-2.glb` 远景 | 4,800 | 359,220 | 3 × 512² |

近景保留原网格顶点、拓扑和 UV；远景以 QEM 减面，实际保留全部 106 个保护区原顶点，包括全部 53 个动画顶点。两版均为一个 PBR 网格/材质/primitive，Color、Normal 和打包金属度/粗糙度内嵌，不需要 Meshopt 或 Draco。坐标是米制、+Y 向上、+Z 向前，近景宽、高、深约 0.708m × 0.911m × 1.000m；原 v1 朝 +X。原点未对齐游戏水位，不把制作尺寸当遭遇体型。

## 动画与接入

`AberrationSkin` 具有两个带符号 morph：`CorneaYaw` 和 `CorneaPitch`，眼眶外侧、触须和整体轮廓不随动画移动。移动范围由真实角膜曲率和位置渐变决定；不会把贴图上原本的眼纹替成另一只眼。两个 LOD 均有 9 秒 `Survey` 自动巡扫循环，切换 LOD 可传同一相位。正值在模型局部坐标中分别朝 +X/+Y；正负权重限制到测过的单位圆盘。前方目标在 ±12° 范围内映射到凝视量，超出时限制，背后目标回中；这是视线控制范围，不是实际角膜转角。

```js
const template = await loadVoyageGLTF(approvedUrl, signal);
const actor = createAberrationGaze(template, {scale: 1, phaseSeconds: 2});
scene.add(actor.root);

// 可选：输入模型局部方向，+Z 在前。无追踪对象时回到原生巡扫。
actor.setLookLocal(localDirection.x, localDirection.y, localDirection.z);
actor.update(dtSeconds);
actor.clearLook();

// 多实例共享模板 GPU 资源。仅最后一个实例销毁后释放模板。
actor.dispose();
disposeVoyageObject(template.scene);
```

不引入自动 LOD 淡变、碰撞、水面、AI 事件或游戏世界引用。它们由单独接入 PR 决定。此候选已有可调用视线和原生动画，但未加入游戏场景。

## 复现

Blender 4.3.2，Python（NumPy、Pillow 13.0.0），Node 24 / Three r187 / esbuild 0.28.2 / playwright-core 1.65.2。从本候选目录执行；独立临时目录须可以解析上述本机 Node 依赖。以下 `GAME` 是包含指定 SHA 的仓库工作树，组件测试会核对真实游戏加载器内容。

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/one-eyed-aberration/v1/model.glb" > work/source.glb

build() {
  path=$1
  mkdir -p "$path"
  node source/unpack.mjs work/source.glb "$path/expanded.glb"
  python source/build.py "$path/expanded.glb" "$path/model.glb" --size 1024
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- "$path/expanded.glb" "$path/far-source.glb"
  python source/build.py "$path/far-source.glb" "$path/lod-2.glb" --size 512
}
build work/runA
build work/runB
cmp work/runA/model.glb work/runB/model.glb
cmp work/runA/lod-2.glb work/runB/lod-2.glb
cp work/runA/model.glb work/runA/lod-2.glb .

for n in model lod-2; do
  blender -t 2 -b --python-exit-code 1 --python source/audit_glb.py -- "$n.glb" "$n.geometry-qa.json"
done
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work/results "$GAME"
PYTHONDONTWRITEBYTECODE=1 python source/compose.py work/results . --rebuild work/runB
```

## 已核验

- `preview.webp` 是候选实际渲染。`preview-compare.webp` 对照原版/近/远三个真实模型，同机位同曝光。`preview-gaze.webp` 是四方向凝视的真实局部渲染。均不是游戏截图。
- 六个静息机位近景轮廓一致，远景最差轮廓交集比 98.34%。上、下方向及远景都确认有效；远景不替代眼部特写。
- 两个导出 GLB 各扫 355 组（163 帧原动画与 192 个手动姿势），没有发现活动区非相邻三角面新相交、面翻转或新增接缝位移。全幅左转/右转截图变化 2,954 像素，全在角膜附近。单侧最大几何位移约 9.39mm（横）/7.80mm（纵）。两份 GLB 按相同原件独立重建后逐字节相同。
- Chromium 软件 WebGL2 运行真实项目加载器：两实例独立、循环、暂停、重复销毁、加载开始前或请求中取消、模板纹理一次性释放均通过。完整记录见 `validation.json`。未验证实际游戏、真实 GPU 帧率、碰撞、水下光照或 LOD 切换时的画质跳变。
