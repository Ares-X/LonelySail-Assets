# 座头鲸 / v2 · 浮出与摆尾候选

保留 V1 的蓝灰皮肤、白色鳍缘、咽褶和上扬尾柄，补真实骨骼与远景档。它适合近距离浮鲸、尾鳍下潜或跃水镜头，不是现有程序化鲸的静默替换。此包不改游戏、正式素材索引或部署。

## 模型与接口

- `model.glb`：18,960 三角面、保留近景轮廓、4,159,360 B。颜色 1536² JPEG，法线 1024² JPEG，ORM 1024² PNG。
- `lod-2.glb`：4,999 三角面、1,328,560 B。颜色 768² JPEG，法线 512² JPEG，ORM 512² PNG。两档均是 1 个材质 primitive、7 个真实关节、自包含普通 GLB；游戏加载器不需要额外解码器。两档实际哈希在 `metadata.json`。
- 米制，+Y 向上，+Z 为头向；近景宽 10.066、高 7.092、长 16.700 m，静止头尾的位置 +7.4 m/−9.3 m 对齐基准项目程序化模型的名义纵向范围。原始曲线的背和尾柄上扬保留，不把包围盒的底或中心当作实际水线。
- `Swim` 5.7 秒、30 Hz 采样、可闭环。Body 稳定；Tail_Base、Tail_Mid、Peduncle、Fluke 形成垂直尾波，双胸鳍独立受控。留给调用方：位置、方向、俯仰、翻滚、深度、相位、按需加载、LOD、浪花、鲸息和水面阴影。没有流体仿真、物理碰撞或鲸路逻辑。
- 结合基准游戏的 `loadVoyageGLTF`/ `disposeVoyageObject`，通过 `source/runtime.mjs` 中 `loadHumpback(url,{loadVoyageGLTF,disposeVoyageObject,signal,lengthMeters:16.7,phaseSeconds:0,castShadow:true})` 加载并得到 `{root,update,dispose}`。把 root 加入场景；每帧 `update(dt,{rate:1,port:0,starboard:0})`。dt 单位秒，胸鳍偏角弧度，各限 ±0.06，rate=0 可停在当前相位。实例 `dispose()` 释放自己的资源。共享缓存时直接使用 `createHumpback(gltf,…)`；释放全部克隆后再用游戏 loader 的释放函数处理模板，**不要**通过游戏释放函数单独清除一个共享克隆。
- 参照基准 [鲸行为](https://github.com/Ares-X/LonelySail/blob/b270e3a6c52b9add60f51040ef9847a43adde294/src/wildlife/whales.js) 和 [普通 GLB 加载器](https://github.com/Ares-X/LonelySail/blob/b270e3a6c52b9add60f51040ef9847a43adde294/src/render/scene/asset-gltf.js)。静态 `loadVoyageSolid` 不保留蒙皮。现有 `Whales.shadow()` 和鲸息/浪花应由游戏继续控制。可把旧潜航/远景代理保留为默认，只在单独验收后的浮出/跃水镜头调用此候选。

## 复现与边界

原始输入保存在仓库既有 `art/studio/humpback-whale/v1/model.glb`，SHA-256 `aa9b27eb682fbe79ef44c92007e4a514c6c86afa7c773eaa54fa9fa89d6a9266`。保留原始模型与贴图，不重复提交原高分贴图、不引入外部素材。所有修改可以从该输入重建。以 Blender 4.3.2、Pillow 13、Three r187、Playwright Chromium 测试。

```sh
# 在 repo 根目录 npm ci --ignore-scripts --no-audit --no-fund 后，本包目录执行：
mkdir -p work
git show b270e3a6c52b9add60f51040ef9847a43adde294:art/studio/humpback-whale/v1/model.glb > work/source.glb
python source/prepare.py work/source.glb work/near-input.glb --lod near
python source/prepare.py work/source.glb work/far-input.glb --lod far
blender -t 2 -b --python-exit-code 1 --python source/build.py -- work/near-input.glb work/model.glb --triangles 18960
blender -t 2 -b --python-exit-code 1 --python source/build.py -- work/far-input.glb work/lod-2.glb --triangles 5000
# PINNED_GAME 为 b270e3a6 基准版本，验证脚本校验读取的三个源文件 Git blob SHA。
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/source.glb model.glb lod-2.glb work "$PINNED_GAME"
python source/compose.py work .
python source/metadata.py . work/verify.json
```

实际的浏览器验收见 `validation.json`：三固定机位近景轮廓与原版一致，远景最小 IoU 99.4%；每档一次模型绘制。49 个时相真实蒙皮、头部稳定、尾部上下偏移约 1.67 m、胸鳍约 0.49 m、UV 重合点不分离、循环首尾闭合。还验证了饱和胸鳍偏角、两独立实例、真实静态接收平面上的原生动态投影、HTTP 读取途中中止/预中止、本地保留 GLB 字节读取、幂等释放。预览全是这些 GLB 的实际画面，**不是游戏截图**，不是硬件帧率报告。

实测以海面 0、基准游戏的近海位姿做几何对照：approach −8 m 完全潜水；shallow −4.5 m 在某些相位尾尖可高出海面约 0.23 m；直接复用 surface −0.55 m 与 0.075 弧度俯仰，会露出约 53%–56% 的采样顶点（非体积）。所以保留增强辨识度的上扬尾部，但不把这份候选当成平游姿态；集成时必须先校准呈现深度、尾尖和喷气挂点。未验真机性能、正式水面折射、跨关卡和整包离线可玩。

