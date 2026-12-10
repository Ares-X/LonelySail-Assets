# 暴风油灯：保留护笼的可选中距离版本

这是 #453 原版灯的附属资源，不替代默认/近景 GLB，也未接入游戏或发布。分别保留灯壳、玻璃、灯芯、火焰和灯芯锚点；不用 Meshopt 解码器。建议这一档保持 `pointLight: false`。以下验收只覆盖约 85 px 的独立画面：没有测试自动 LOD 切换、整局游戏、显卡性能或低于 2,000 三角面的起步预算。

- 原版：`e5b132d4e2042373e1200f9b35128f7bc3280015` 下的 `art/studio/oil-lantern/v2-storm-wick/model.glb`，SHA-256 `828eae517336a201a79fd06bc52ef4354c6b921ad6da7c95803bc02e21919d08`。
- 中距离 GLB：256,632 字节，SHA-256 `fd913a12a09556724944a9243e271fda2e58ab40980e233dd4a08e69261e822e`。熄灭时实际提交 12,068 → 3,572 个三角面，点亮时 12,956 → 3,852。绘制调用次数不变。
- 固定前/后机位，85 px 轮廓重叠约 97%；护笼采样区域约 99%，所测四组横栏及六组纵向采样保留。真实加载器复验预取 Blob、普通请求、取消与资源释放；独立开关和熄灭后原像素恢复也通过。

## 构建与复验

从已安装依赖的 LonelySail 项目根目录运行。脚本可放在任意目录，也可使用 `LS_RUNTIME_ROOT` 指定包含 `package.json` 和依赖的项目根。示例中的 `TOOLS` 指向本目录，`FULL` 必须是上面的原版 GLB，不能填写 LOD 路径。Chrome 用 Playwright 安装的 Chromium，或由调用者设置 `CHROMIUM`。不会修改 Git 或其他素材。

```sh
TOOLS=path/to/lod-source
FULL=art/studio/oil-lantern/v2-storm-wick/model.glb
QA=./output/oil-lantern-cage-qa
mkdir -p "$QA"

node "$TOOLS/build-lod-cage.mjs" "$FULL" "$QA/lod.glb"
node "$TOOLS/render-ab.cjs" "$FULL" "$QA/lod.glb" "$QA"
python3 "$TOOLS/compare.py" "$QA"
node "$TOOLS/test-game-loader-lod.cjs" "$QA/lod.glb" "$QA"
```

渲染默认读取原版 GLB 同级 `source/oil-lantern-runtime.mjs`；如果只移动了 GLB，可向 `render-ab.cjs` 传第四个参数指定原版控制器路径。所有原版输入在运行前校验哈希。实际加载器测试默认读取项目 Git 内的固定 `b270e3a6c52b9add60f51040ef9847a43adde294`。如使用独立归档，可通过 `LS_ASSET_TEST_REPO` 指向包含该提交的另一个 checkout，或通过 `LS_ASSET_TEST_SOURCE_DIR` 给出三个经哈希校验的原始模块（代码里列明名称和 Git blob）。只需设置其中一种。

复验环境：Node 24.22、Three r187、Chromium 158（软件 WebGL2）、Python 3、Pillow 13、NumPy 2.3.5、SciPy 1.17。对比图会使用可用字体；跨浏览器与不同图像编码库不承诺像素或压缩字节一致。同一环境下迁移工作目录后，GLB、浏览器截图、像素指标和加载器证明逐字节一致。
