# 潮蚀木栈桥 · v2-tideweather

固定式小型外海登陆栈桥候选，不取代游戏现有的起航港、灯岬或动态驳船。保留原版单侧双道绳栏、错落木桩、两盏悬灯、正反两处镂空端架和出挑甲板轮廓，重建了 30 块有真实缝隙的错宽旧木板、10 根立桩、纵/横承梁、双层悬链绳、独立灯帽及实心闭合吊环。两盏灯仅为未通电的装饰，未写入港口灯光。

- 来源：`art/studio/wooden-pier/v1/model.glb` @ `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `1450d70c469a58413045d056a68201172d988766b7a4a982597547b040c59e41`。以实测正投影、板面平面和轴承柱位置做原创低模重建，未复用原位图。
- 产物：`model.glb` SHA-256 `b9c4384c12f88ceae8592af8c5150bc9ac2e5a345002551cf8384fc6c636e566`。8,354 三角面、一个网格/材质/绘制图元、1,083,680 字节，对比原 1,980,032 面、12,727,336 字节。内置 1024×512 底色、法线与粗糙度，不需要 Meshopt。
- 保留 Y-up 和旧底面 Y ≈ −0.215729；实际量出的旧栈桥长边在 Y 轴有约 14.89° 的偏转。局部甲板长 .9225、宽 .356、顶面 Y = −.1128，归一化原版坐标，并非最终世界米数。以实际通行宽度选世界缩放，窄型登陆试装示例可从 5.5 倍起步：无阻挡通道约 .946m，板面宽约 1.958m。
- `PierWalkDatum` 给出偏离灯具一侧的 .172 单位宽无遮挡通道，`PierSocket_Start/End` 是两端平面完全对齐的接点，`PierLanternAnchor_Start/End` 可另接带动态灯具。实物板缝最大 .002264，平顶面相邻削角边最大间距 .004906（都是归一化长度）。不得把栏杆以内整块饰面或中轴误作人形净空。

## 复制接入

```js
const {scene: model} = await loadVoyageGLTF(pierURL, signal);
model.scale.setScalar(5.5);
const lane = createPierWalkway(model);
const arrival = lane.pointAt(lane.zMin + 0.03, 0);
```

`createPierWalkway` 只返回本地坐标到世界坐标的转换与范围，不安装碰撞，不替换 `harbourModel` 或游戏既有移动判定。正常渲染用 `loadVoyageGLTF`；候选在 `loadVoyageSolid` 的线性顶点色回退也通过，但此支路不保留贴图。编辑时用 `--sections` 导出 Deck_A/B、Frame、Piles、Fasteners、Edging、Rail、Ropes、Lanterns 九个独立部件；默认包仅保留一个便于绘制的合批文件。真机定远近阈值，不默认另加载重复的编辑器版本。

## 复建与验收

Python 3.12 + NumPy/Pillow，Node + 仓库 Three r187。从独立临时目录运行：

```sh
python3 /abs/path/source/build.py --input /abs/path/studio/wooden-pier/v1/model.glb --out model.glb
python3 /abs/path/source/build.py --input /abs/path/studio/wooden-pier/v1/model.glb --sections --out editable.glb
LS_RUNTIME_ROOT=/abs/path/to/LonelySail CHROMIUM=/abs/path/to/chromium \
 node /abs/path/source/review-pier.cjs /abs/path/studio/wooden-pier/v1/model.glb model.glb
LS_RUNTIME_ROOT=/abs/path/to/LonelySail LS_ASSET_TEST_REPO=/abs/path/to/LonelySail \
 CHROMIUM=/abs/path/to/chromium node /abs/path/source/test-game-loader.cjs
```

- 独立 Chromium SwiftShader WebGL2 实绘：正反、中近目视、潮面与远景；原版与新模型使用共同机位、世界尺度与照明。潮面是本地背景，不是已接入游戏的截图。所有保存镜头页面和 GL 无错误，一次模型 draw，潮面镜头另一次背景水面 draw。
- 净空证明：2405 位置，五条纵向测线，110 次中心单射线落在板缝/斜边；以双侧约 .0076 单位采样的足底宽度验证，无悬空样本；实测最大步面高度差 .001512。30 条不同高度/左右偏置的纵向清障射线均未遇障。两端镂空面 12 条前后直线穿过验证。对齐两模块的接点误差低于 1e−8，平面无高度阶差。验证为代理足底/射线几何，不等于真人或生产角色步行。
- 每个闭合吊环与上钩中心线最近 .000518（合计半径 .00245），9 个采样点落在灯帽体内，未用遮挡蒙混连接。固定源提交的实际游戏装载器在 HTTP 和预取 Blob 无解码器路径中通过，同时验证坐标元数据、颜色回退和独立材质释放。重复构建字节一致。无真机 FPS 或上线宣称。
