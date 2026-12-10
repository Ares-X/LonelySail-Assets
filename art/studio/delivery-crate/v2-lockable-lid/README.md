# 交接木箱：插销与可开启箱盖

资产工作室的候选版本，`publish:false`。不替换游戏现有的 `assets/harbour/delivery-crate.glb`，不启用玩家交互。原件为 James Ray Cock 的 Poly Haven [Wooden Crate 01](https://polyhaven.com/a/wooden_crate_01)，CC0，见 `assets/catalog.json`。沿用原木箱、绳柄、箱盖与三个原始贴图（三个图像字节流全部一致）；仅替换原锁扣与固定环，加上可滑动插销、两组独立铰链及磨旧铁件。

重制和复验（Blender 4.3.2）：

```sh
P=art/studio/delivery-crate/v2-lockable-lid
blender -b --python-exit-code 1 --python "$P/source/build.py" -- assets/harbour/delivery-crate.glb /tmp/lonelysail-delivery-crate-v2
python3 "$P/source/compatible-hardware-glb.py" /tmp/lonelysail-delivery-crate-v2/Delivery-Crate-Sliding-Latch.glb /tmp/lonelysail-delivery-crate-v2/model.glb
blender -b --python-exit-code 1 --python "$P/source/verify-staged-hinge.py" -- /tmp/lonelysail-delivery-crate-v2/model.glb
node "$P/source/check-motion.mjs"
```

以加载器返回的「交接木箱」节点调用 `bindDeliveryCrate(slot)`。每帧传秒数和开关目标给 `step(dt, open)`：先沿本地 +Y 拉起 50 mm 再开盖，关盖归位后才放下插销。最大开盖 100°。实例互不影响，`reset()` 可直接复位。现有码头 `harbourCargoScene` 走 `loadVoyageGLTF`，保留可动节点；改走把网格压平的 `loadVoyageSolid` 会丢失该能力。新版 WebGPU 只识别既有道具材质组合。生成器用白色顶点乘数和 UV 让 34 个新铁件网格走现有的双面顶点色变体，不改 shader、不换原木贴图。保持现有坐标与航向；若正式接入，还需玩家输入、遮挡/交互判定，确保动态阴影会在盖子运动时重新绘制。

重新导入成品 GLB，插销和箱盖 1,101 个姿态、活动铰链 401 个角度均无意外网格接触；未拉插销时，约 1.1° 就被机械挡住。真实 Chromium 实测开关可恢复相同像素，两个实例隔离。以基线实际港口货具加载器从 HTTP 加载，7 个槽齐全，交接木箱在 (-1.43, 1.262, 3.25)，偏航 .16 rad（测试甲板高度 1.25），开盖最高点比关闭增加 0.380 m，关回和卸载通过。独立用例不等于完整航行、离线或动态阴影验收。
