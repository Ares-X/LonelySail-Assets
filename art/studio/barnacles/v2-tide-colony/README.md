# 潮线藤壶群 · v2-tide-colony

针对《孤帆》岩面、浸水桩木或船壳水线的小型附着群落候选。根据原模型同坐标正投影视图重建 34 个分岔式藤壶位置：扁矮错峰的灰白钙壳、不规则外板、成对的实体闭合盖/缝、少数缺盖凹腔，带湿暗灰和盐蚀浅纹。定位是潮线中近景细节，不是可拾取、超近看微观生物或可碰撞对象。岩面为测试场景，不在资产里。

| 版本 | 三角面 | 字节 | 类型 |
| --- | ---: | ---: | --- |
| V1 | 989,908 | 5,589,500 | 原无纹理资产，需要 Meshopt |
| V2 细节 | 4,962 | 617,512 | 一图元，512² 底色与法线 |
| V2 远景 | 2,324 | 83,256 | 一图元，256² 底色，无逐像素法线；真实减面 |

- 源：`art/studio/barnacles/v1/model.glb`，`b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `86883fb06d693fe74f08589491e33fc23f77aa71da88449583d0a550354e825d`。以原版布局为参考，并非原版几何烘焙；没有外部纹理。
- 细节 SHA-256 `8f666fae13d2c6ea23bbdd82e6d193389a4cd490fc9387c5201d5ca431c33297`；远景 SHA-256 `310360112faabe4b17942688405360bef9ecd22c6ec9c56659269e8346f708ff`。
- Y-up，外向轴 **+X**，原贴附面严格保留在 X = −0.089630126953125。Y/Z 约 0.676/1.012，壳层有效厚度 0.149；原最厚处 0.179，重建有意收短部分高颈。尺寸不等同游戏世界，需要跟目标岩面缩放。块的轴不应误当作 +Y 生长。
- 两档尽量保留布局，远景减少中小盖板和壳体分段，用于实际投影较小的群落；还没有定生产切换距离。近远档应分批，不需要在同一队列内加载两次近景资源。以屏占、地形与真机预算决定使用密度。
- 正常用 `loadVoyageGLTF` 保留纹理与实例化，`loadVoyageSolid` 仅保留线性顶点颜色，不会显示纹理细节，且不自动实例化。

```js
const {scene} = await loadVoyageGLTF(modelURL, signal);
const colony = createBarnacleInstances(scene, sites.length);
sites.forEach((s, i) => colony.set(i, s.surfacePoint, s.surfaceNormal, s.scale, s.roll, 0.002));
colony.commit();
group.add(colony.mesh);
// 先释放各实例集合，再由资产所有者释放共享几何、材质和贴图。
colony.dispose();
disposeVoyageObject(scene);
```

## 复建与实际验证

Python 3.12 + NumPy/Pillow、Node + 仓库 Three r187。使用独立临时目录，不提交中间解码数据。

```sh
LS_RUNTIME_ROOT=/abs/path/to/LonelySail node /abs/path/source/decode.cjs /abs/path/barnacles-v1.glb
python3 /abs/path/source/build.py --input /abs/path/barnacles-v1.glb --lod close --out model.glb
python3 /abs/path/source/build.py --input /abs/path/barnacles-v1.glb --lod far --out lod-1.glb
LS_RUNTIME_ROOT=/abs/path/to/LonelySail CHROMIUM=/abs/path/chromium \
 node /abs/path/source/review-placement.cjs /abs/path/barnacles-v1.glb model.glb
LS_RUNTIME_ROOT=/abs/path/to/LonelySail LS_ASSET_TEST_REPO=/abs/path/to/LonelySail \
 CHROMIUM=/abs/path/chromium node /abs/path/source/test-game-loader.cjs
```

软件 Chromium WebGL2：相同岩面、光照、机位实绘原版与重建版；两档分别提交 16/64 块测试群落，均为一批实例 draw，另有一 draw 测试岩面。倾斜岩面 64 个贴附锚点的世界坐标误差小于 1e-6；这不是检查整片岩面的实物碰撞。实例释放不销毁借用的材质；固定项目实际 loader 无解码器加载两档，颜色回退和独立贴图释放验证通过。两输出可字节复建。未接入游戏或实际硬件，不宣称 FPS、真实海面潮汐响应或生产部署。
