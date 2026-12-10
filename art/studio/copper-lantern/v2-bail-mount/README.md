# 铜船灯 / v2-bail-mount

《孤帆》素材工作室候选。保留 [铜船灯 v1](../v1/) 的宽八角灯体、琥珀色灯窗、锈色和短圆提梁。与 [#453 暴风油灯](https://github.com/Ares-X/LonelySail/pull/453) 的细长手提灯不同：这里是**静态灯体加可选固定挂架**，没有新增灯芯、发光、真实照明或摆动。原贴图仅缩小及重压，没有重画。

源为 `art/studio/copper-lantern/v1/model.glb`，基准 `b270e3a6c52b9add60f51040ef9847a43adde294`，SHA-256 `00a15a567338a64a2877253d12ae47d6e16ecaac4a740efc1e0d339b449f3b61`。

| | 三角面 | GLB 字节 | 颜色 / 法线 / 金属粗糙度 |
|---|---:|---:|---|
| v1 | 10,340 | 15,907,476 | 4096² × 3 |
| v2 | 10,340 | 2,086,112 | 1024² × 3 |

灯体保留解码后逐元素相同的顶点、法线、UV 和三角形索引。单材质、单图元、自包含，无 Meshopt、Draco 或外部贴图依赖。+Y 向上，原点未改，制作尺寸约 0.699 × 0.979 × 0.699m，不对应一个已校准的游戏世界大小。

## 可选静态挂架

挂架不是 GLB 的第二个模型，也没有烘进灯体。 `source/mount.mjs` 按 `mount-geometry.json` 的原模型局部坐标生成墙板、承挂横销、斜撑和可卸止挡四个独立几何体。示例图的后方柱子只是固定平面，不属于资产。

```js
const lamp = await loadVoyageGLTF(approvedUrl, signal);
const bracket = createCopperBailMount(THREE, proof);
const fixture = new THREE.Group();
fixture.add(lamp.scene, bracket.root);
fixture.scale.setScalar(authoredToGame);
scene.add(fixture);

// 移除可选挂架和独立灯体资源。
bracket.dispose();
disposeVoyageObject(lamp.scene);
fixture.removeFromParent();
```

上面读取的 `proof` 是 `mount-geometry.json`。横销沿局部 X 入原提梁，半径 0.016m，静息中心 Y≈0.443072m、Z=0.006m。测了 121 个插入位置，无灯体相交；末端静态配合留约 0.055mm 间隙，再向上探测仅命中提梁的内侧，不穿帽顶或灯窗。原提梁内缘所在的连通网格延续到底部。这里只验证数字模型的特定摆位和几何配合，不代表真实承重、船上摆动、碰撞接入或正式关卡安装。

## 复现

Blender 4.3.2、Python（NumPy、Pillow 13.0.0）、Node 24 / Three r187 / esbuild 0.28.2 / playwright-core 1.65.2。测试脚本使用基准版的实际游戏加载器；临时目录需可解析 Node 依赖。

```sh
GAME=/path/to/LonelySail
BASE=b270e3a6c52b9add60f51040ef9847a43adde294
export PYTHONDONTWRITEBYTECODE=1
mkdir -p work
git -C "$GAME" show "$BASE:art/studio/copper-lantern/v1/model.glb" > work/original.glb
build() {
  d=$1
  mkdir -p "$d"
  node source/unpack.mjs work/original.glb "$d/expanded.glb"
  python source/resize.py "$d/expanded.glb" "$d/model.glb" --size 1024
  blender -t 2 -b --python-exit-code 1 --python source/mount_probe.py -- "$d/expanded.glb" "$d/model.glb" "$d/mount-geometry.json"
}
build work/A
build work/B
cmp work/A/model.glb work/B/model.glb
cmp work/A/mount-geometry.json work/B/mount-geometry.json
cp work/A/model.glb work/A/mount-geometry.json .
CHROMIUM_PATH=/path/to/chromium node source/verify.mjs work/original.glb model.glb mount-geometry.json work/results "$GAME"
python source/compose.py work/results . --rebuild work/B
```

- `preview.webp`、`preview-mount.webp` 是真实软件 WebGL2 挂架渲染；`preview-compare.webp` 是原版与新灯体同机位对照。均为独立样例，不是游戏实景。
- 六同机位静态轮廓一致，最差机位平均可见颜色通道差约 2.42/255。原版在实际游戏加载器报缺少 Meshopt；本版无需该依赖，独立实例、取消加载和完整释放通过。
- GLB 和挂架几何证据 JSON 均由同一固定原件独立重建、逐字节一致。完整证据见 `validation.json`。尚未接入实际地图或测真机照明或性能。
