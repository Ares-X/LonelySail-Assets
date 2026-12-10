# 暴风油灯 · v2-storm-wick

可提、可挂起作舱边或码头道具的候选，不是正式船舱灯、铜灯或「无主漂灯」。沿用原油灯轮廓，保留凹痕、把手绑扎和护笼；将烘死的橙色换成做旧暗青铜、烟熏玻璃和可独立点亮的真实灯芯。玻璃周围的旧护笼与燃油罐仍是原资产几何。此版没有修改游戏场景。

- 对照源：`art/studio/oil-lantern/v1/model.glb`，`release/next=b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `48b4e9cca2a3d952aee87c3e18b370de0f0453fabd4904188ba6b74e5f8bfe2b`。
- 新 SHA-256 `828eae517336a201a79fd06bc52ef4354c6b921ad6da7c95803bc02e21919d08`，860,808 字节，对比 13,369,544 字节下降约 93.6%。底色 1024²、ORM 与法线各 512²；无需 Meshopt 或量化扩展。
- 保留原 11,316 个三角面及解码坐标，按实际玻璃内筒和外护笼分区。新增 752 三角面的灯芯/油嘴/固定底盘与 444 三角面的受控灯焰。灯座以 72 条射线贴入旧壳内壁，灯芯不漂浮。
- 模型 Y-up，约高 0.980 m、宽 0.495 m、深 0.539 m；原底点 `Y=-0.4891967773`。原质感与地图道具尺寸不是同一个验收项；若用作手提比例，可把模型统一缩小至目标高度，再以底点或把手挂位安放。
- `SeaOilLantern` 根对象有 `LanternHousing`、`LanternGlass`、`WickAnchor`；该锚包含 `LanternWick`、`LanternFlame`。原始 GLB 默认灭：火焰透明且玻璃和灯芯无自发光，不依赖运行时代码才变暗。仍保留原模型不可独立转动的提柄；此版本仅灯焰、玻璃和局部照明可控。

## 接入示例

```js
const {scene: lantern} = await loadVoyageGLTF(modelUrl, signal);
const control = attachOilLantern(lantern, {pointLight: true});
// 在实际游戏中连接现有 S.lanternOn 或港口灯具开关。
control.setPower(S.lanternOn, S.simT);
// 远景批次默认不用 pointLight；清理本控制器后沿用现有资产释放逻辑。
control.dispose();
disposeVoyageObject(lantern);
```

实际游戏在 `src/voyage/simulation.js` 已有 `updateVoyageLantern`，`deck-walk.js` 已有亮/灭/自动。这里的示例没有绑定它们。选 `loadVoyageGLTF`，不走会展平材质、丢失透明度和节点的 `loadVoyageSolid`。只给首要近景灯一个可选短距无阴影点光，未做大量灯源同屏性能验收。缩放场景时单独调 `reach`/ `maxIntensity`；没有强制加入任何点光默认对象。

## 复建与验收

准备含 Three r187 的仓库依赖、Python 3.12 + NumPy + Pillow。在不提交的临时目录：

```sh
LS_RUNTIME_ROOT=/abs/path/LonelySail node /abs/path/source/decode.cjs /abs/path/original-oil-lantern.glb
python3 /abs/path/source/build.py --input /abs/path/original-oil-lantern.glb --out model.glb
LS_RUNTIME_ROOT=/abs/path/LonelySail CHROMIUM=/abs/path/chromium \
  node /abs/path/source/review-lantern.cjs /abs/path/original-oil-lantern.glb model.glb
LS_RUNTIME_ROOT=/abs/path/LonelySail LS_ASSET_TEST_REPO=/abs/path/LonelySail \
  CHROMIUM=/abs/path/chromium node /abs/path/source/test-game-loader.cjs
```

复建与新 GLB 字节一致。相同镜头/布光实际渲染了白天下原版与新版，夜间原版、新版熄灭/点亮、反面补测，亮灭为可控节点与材质，不是两张静态贴图。浏览器软件 WebGL2 无错误，固定 r187；原始壳解码后的真实范围精确保持。对同一原始场景的克隆独立切换，熄灭后所有自发光和局部点光强度复零。固定项目提交的实际 `loadVoyageGLTF` 无解码器通过 HTTP/本地预取 Blob、取消和独立纹理销毁检查。暗场木台是独立试装，不是游戏截图；没有运行真实游戏/真机 FPS。
