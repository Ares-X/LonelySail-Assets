# 头骨遗物 / v2-browser-lod

这是《孤帆》素材工作室的静态环境道具候选。保留 [原版头骨](../v1/) 的颜色、裂纹、斑迹和反光，不重新上色，也不补做下颌、封闭眼眶或加入动画。与游戏里的程序化浮雕、幻影头部和海盗旗图案分别独立，未替换任何正式资源。

原版 `art/studio/skull/v1/model.glb`，基准 commit `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `b54aafd9915c72cfb4aeafabaddecb1b5a58ffff61f32d7a7c6cbe5ce4bd100e`。

| 文件 | 三角面 | GLB 字节 | 颜色 / 法线 / 金属粗糙贴图 |
|---|---:|---:|---|
| v1 对照 | 1,001,262 | 7,599,088 | 4096² / 4096² / 4096² |
| `model.glb` 近景 | 70,000 | 3,979,848 | 2048² / 1024² / 1024² |
| `lod-2.glb` 远景 | 48,000 | 2,382,888 | 1024² / 512² / 512² |

两档均为一个材质、一个绘制图元的自包含标准 GLB，不需要 Meshopt、Draco 或外部纹理。没有骨骼、跟随动画或发光。保留原 +Y 朝上、+X 面朝前和模型原点，制作尺寸约宽 1m、高 0.76m、深 0.656m，不代表游戏里应按实人尺度放置。地面高度、碰撞和离线资产清单另行接入，远景不作碰撞或细查。

## 面数与原开口

先在源网格上做有尺寸界限的顶点归组，同时对 UV 图块保持独立。未做体素重建、挤厚或填洞。精简前，通过原件三个角度的深度突变找到眼眶、鼻腔和颧弓的实际投影边沿，再把这些窄边附近及鼻腔隔壁的连续面保住。两阶段 Blender 减面都锁定它们；一个只能在画面里看不出的首命中遮挡变化也会触发几何检查。直接把原件百万面交给 Blender 的首次尝试在本环境超出资源，改为先做有界归组后才进入 Blender。

原贴图只做尺寸缩减和重压，色彩、法线、金属粗糙图没有绘制改动。近远静息姿势和光照一致；保留原版已经存在的遮挡，不把眼窝、鼻腔和颊部可见的内凹空腔误写成贯穿整件骨面的孔。

## 复现

Blender 4.3.2 / glTF I/O 4.3.47、Python（NumPy、SciPy、Pillow 13.0.0）、Node 24 / Three r187 / esbuild 0.28.2 / playwright-core 1.65.2。以下从该版本目录执行，独立临时目录应能够解析本机 Node 依赖。验收脚本核对该基准版实际游戏加载器文件。

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
export PYTHONDONTWRITEBYTECODE=1
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/skull/v1/model.glb" > work/source.glb
build() {
  d=$1
  mkdir -p "$d"
  node source/unpack.mjs work/source.glb "$d/expanded.glb"
  python source/precluster.py "$d/expanded.glb" "$d/clustered.glb"
  blender -t 2 -b --python-exit-code 1 --python source/protect_rims.py -- "$d/expanded.glb" "$d/rims.npy"
  python source/resize.py "$d/clustered.glb" "$d/near-sized.glb" --size 2048
  python source/resize.py "$d/clustered.glb" "$d/far-sized.glb" --size 1024
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- "$d/near-sized.glb" "$d/model.glb" --triangles 70000 --rims "$d/rims.npy"
  blender -t 2 -b --python-exit-code 1 --python source/simplify.py -- "$d/far-sized.glb" "$d/lod-2.glb" --triangles 48000 --rims "$d/rims.npy"
}
build work/A
build work/B
cmp work/A/model.glb work/B/model.glb
cmp work/A/lod-2.glb work/B/lod-2.glb
cp work/A/model.glb work/A/lod-2.glb .
blender -t 2 -b --python-exit-code 1 --python source/audit.py -- work/A/expanded.glb model.glb lod-2.glb geometry-qa.json
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work/results "$GAME"
python source/compose.py work/results . --rebuild work/B
```

## 验收

- `preview.webp` 为候选独立实渲；`preview-compare.webp` 是原版/双 LOD 同机位对比；`preview-apertures.webp` 以完全相同的裁切展示原眼、鼻和颊侧凹陷。不是游戏内画面。
- 两版各检查 5,061 条原件空腔/斜视射线，保留 15,933 个减面前的锁定位置；原深腔没有新增早于基准超过 27mm 的遮挡。近/远最高分类 p95 深度差约 0.85mm / 3.07mm。原先全程无命中的 1,005 条投影间隙射线分别保住 1,004 / 1,002 条；未声称像素或物理碰撞完全一致。
- 六机位真实 Chromium WebGL2 软件渲染近/远轮廓最小交集比 99.91% / 99.63%。锁定鼻腔的原因是较激进的减面会改变少数深腔首命中，旧方案没有作为素材交付。
- 原版用实际游戏加载器读取时会明确报缺少 Meshopt 解码器，最终两档通过该加载器，无需改项目依赖。两个实例资源独立，加载前与请求期间取消、清理释放通过。两档由原输入独立重建后逐字节一致。详细验证和散列见 `validation.json`。没有真机帧率、场景落地、物理和发版证明。
