# 深海鱼 / v2 · 可游动的候选资产

用于近看能见细节、深水偶遇的独立深海生物。它不是鳕鱼、金枪鱼等普通鱼群的替换资产。基准项目 `b270e3a6c52b9add60f51040ef9847a43adde294`。本包不修改游戏、场景或部署。

## 文件、尺寸与动作

- `model.glb` 近景 24,000 三角面、三张 1024² PBR 贴图；`lod-2.glb` 7,000 三角面、三张 512² 贴图。各一件有蒙皮网格、一个材质 primitive；均为自包含 GLB，无 Meshopt/Draco 等依赖。具体字节和 SHA-256 见 `metadata.json`。
- glTF 米制，+Y 向上、+Z 朝鱼头，头尾约 1 m，宽约 0.79 m、高约 0.284 m。原点位于头尾长度中点附近而非水线。游戏可用 `lengthMeters` 控制尺度。
- `Swim` 时长 2 秒，30 Hz 烘焙循环。头部由 `Body` 固定，尾部沿 `Tail_Base`、`Tail_Mid`、`Tail_Wrist`、`Caudal_Fin` 传递摆动，两侧 `Pectoral_Port`、`Pectoral_Starboard` 各有可编辑转轴。停在 bind pose 和循环起来是两回事；航线、姿态、水深、动画播放速率由调用方控制，不提供浮力或碰撞。
- 在 `source/animate.mjs` 调用 `createDeepSeaFish(gltf,{lengthMeters:1,phaseSeconds:0.4})`。把返回的 `root` 加到场景；每帧调用 `update(dt, swimRate)`（秒，rate=0 暂停），按场景的 heading 调整 root。一个模板可安全生成独立骨骼/相位的实例。单个实例移除用其 `dispose()`；材质、贴图和几何在克隆间共享，**不要**对克隆调用整棵 `disposeVoyageObject`。模板由游戏缓存统一持有，全部克隆都移除后统一释放。切换 LOD 时使用同一 `lengthMeters` 和旧实例的 `action.time`，不要同时画两个版本。
- 接线参照：用项目现有的 [`loadVoyageGLTF`](https://github.com/Ares-X/LonelySail/blob/b270e3a6c52b9add60f51040ef9847a43adde294/src/render/scene/asset-gltf.js) 异步加载，不走静态 `loadVoyageSolid`；动画生命周期可参照[生物模块](https://github.com/Ares-X/LonelySail/blob/b270e3a6c52b9add60f51040ef9847a43adde294/src/render/scene/sea-turtle.js)。鱼只提供 Swim，不是海龟的直接替换。不预加载给普通鱼群。

## 重建与验收

输入是仓库已存在的 `art/studio/deep-sea-fish/v1/model.glb`（SHA-256 `aeb919dab6b6f11b9906e28c01911bce93200b85393c1410cd6b848ffe9ac99f`）；旧版保留，不重复提交高模，也没有引入新第三方模型或参考图。材质保留原始造型和配色，纹理降采样，近/远均按原始网格等比例减面。单连续网格不能按三角岛拆出鱼鳍，因此使用共享网格连续权重加独立鳍骨。

从独立素材仓根目录执行。输入 GLB 在本仓 `objects.json` 登记的私有 R2，不在当前 Git 树；`b270e3a6…` 是游戏验收基线，不是素材下载地址。首次恢复需要本仓的 R2 读取权限；原件已在本地且哈希匹配时，恢复命令会复用它。需要 Blender 4.3.2、Three r187；Pillow 用于预览和打包，Chrome/Chromium 用于独立回归。

```sh
set -e
npm ci --ignore-scripts --no-audit --no-fund
node tools/asset-objects.cjs restore art/studio/deep-sea-fish/v1/model.glb
cd art/studio/deep-sea-fish/v2-swim
mkdir -p work
cp ../v1/model.glb work/source.glb
node --input-type=commonjs -e 'const fs=require("node:fs"), crypto=require("node:crypto"); const b=fs.readFileSync("work/source.glb"), m=JSON.parse(fs.readFileSync("metadata.json")).original_input; if(b.length!==m.bytes || crypto.createHash("sha256").update(b).digest("hex")!==m.sha256) throw Error("v1 model hash/size mismatch");'
node source/unpack.mjs work/source.glb work/source-expanded.glb
blender -t 3 -b --python-exit-code 1 --python source/build.py -- work/source-expanded.glb work/near.glb --triangles 24000 --texture-size 1024
blender -t 3 -b --python-exit-code 1 --python source/build.py -- work/source-expanded.glb work/far.glb --triangles 7000 --texture-size 512
# 当前登记版本使用 JPEG 重打包，以及默认 IOR、无显式 TANGENT 的 WebGPU 变体。
python source/compact.py work/near.glb work/near-compact.glb
python source/compact.py work/far.glb work/far-compact.glb
python source/prepare-webgpu.py work/near-compact.glb work/model.glb
python source/prepare-webgpu.py work/far-compact.glb work/lod-2.glb
# 对照实际生成的两个文件，不能用目录里旧的正式文件代替。
node --input-type=commonjs <<'NODE'
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const {models} = JSON.parse(fs.readFileSync('metadata.json', 'utf8'));
for (const {file, bytes, sha256} of [models.near, models.low]) {
  const path = 'work/' + file;
  const result = fs.readFileSync(path);
  const digest = createHash('sha256').update(result).digest('hex');
  console.log(path, result.length, digest);
  if (result.length !== bytes || digest !== sha256) {
    console.error(path + '：与登记版本不一致');
    process.exitCode = 1;
  }
}
NODE
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb work/model.glb work/lod-2.glb work
mkdir -p work/previews
python source/compose.py work work/previews
```

`preview.webp` 是优化后近景实际渲染，`preview-compare.webp` 是同相机原始与两档 LOD，`preview-swim.webp` 是真实蒙皮的四个时相。三图均不是游戏截图。验证包括三个视角轮廓、真实解码和浏览器渲染、41 个时相的头尾/鱼鳍/边伸缩/UV 缝、循环闭合以及两个实例独立播放/释放；详见 `validation.json`。未测正式关卡、离线整包、移动真机帧率或同屏数十实例。作为「待集成」候选提交，不自动发布。参照 [#445](https://github.com/Ares-X/LonelySail/issues/445)。

另用实际项目加载器对最终两档字节验证了本地 Blob 预加载、七关节、两秒 `Swim` 循环、两实例独立播放和释放、提前取消不请求。见 `source/game-loader-proof.json`；运行：`LS_RUNTIME_ROOT=/path/to/LonelySail CHROMIUM=/path/to/chromium node source/test-game-loader.cjs`。



### 原生 WebGPU 验证

在预发布源码 `b95a59b221695082165da88c89cc2ec8beec3401` 上，使用原生 `loadVoyageGLTF` → `prepareProps` → `drawProps` 的局部场景实测。旧版本含显式切线且解码成 MeshStandardMaterial，无法命中原生 prop 管线；新版本只删除 TANGENT 的绘制绑定，并以默认 IOR 标识 MeshPhysicalMaterial。GLB 的 BIN 块、纹理、骨骼、动画、顶点和索引均未重写；旧版 v1 完整保留。

实测见 `source/webgpu-lod-proof.json`：近档延迟等待时仍正常绘制，切远在 0.67 秒不跳游姿（七骨骼四元数分量差 ≤1.12e−16），回到近档结果一致。64/96 CSS 像素距离迟滞未重复切换，两个实例独立，所有五个租约都已释放。此验证不是水下关卡、离线体验或移动性能测量。

复跑（运行时 checkout 已安装项目依赖；默认桌面 Chrome，可设 `CHROMIUM=/path/to/chromium`）：

```sh
LS_RUNTIME_ROOT=/path/to/LonelySail node source/test-native-webgpu.cjs /tmp/deep-sea-fish-proof
```
