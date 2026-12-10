# 小克苏鲁雕像 · 潮痕石碑
独立、静态、待审核的海边小摆件。不替换活动克苏鲁 v2.1，也不是触须石柱、达贡或跪姿祭祀像；未设剧情位置、译文、发光、触须动画、玩家触发、碰撞或可行走路径。

- 基准：LonelySail `release/next` `b270e3a6c52b9add60f51040ef9847a43adde294`，`art/studio/cthulhu-statue/v1/model.glb`，SHA-256 `ac436b49352344e2b8a3dfbc6ab364927cf25a1c1bec394b282b496050ed3bce`。原版本保持不动。独立素材身份见 `identity-proof.json`。
- 造型：保留已有原始符号凹痕、手握边沿、翅膀骨脊、眼窝、原环雕底座。低饱和灰绿石料，凸部浅盐痕，底座潮湿沉积；没有画成绿光或重新刻符号。仅对实际 +Z 石板面修复近景 UV，不移动任何三角位置。不是文学译文。
- 接入：`model.glb` 一个不透明绘制，标准自包含 glTF 2.0，米制、+Y 向上、石板朝 +Z。使用项目 `loadVoyageGLTF()` 可见完整贴图；`loadVoyageSolid()` 是最低保真顶点色预览。保留原原点；用空节点 `TabletIdolSeat` 局部 [0,−0.4998,0] 接地，经过几何探针检查。它不是碰撞器。资源生命周期请调用同一模块的 `disposeVoyageObject()`；两个独立加载互不释放纹理。
- 证明：石板 47,335 个共测点，原凹纹 360/361 判定保留；实测翅膀 208/208 个占据判定一致，环座 81/81 个底点可核查；独立的浏览器工装 25/25 个点接地。同机位近景重新投影后中央线条保真略提高，底座边缘仍比 V1 略软；见附带光学诊断。此处只验证固定石像视觉与安座。轮廓用 WebGL2 七个同机位匹配；海、水雾和灰岩地台均为本地预览工装，不随 GLB 发布，未测试真机帧率/正式关卡。
- 复现（从一份副本或空工作目录）：设置 `LS_RUNTIME_ROOT` 为带 Three r187、esbuild、playwright-core 的 checkout，设置 `LS_PIN_CHECKOUT` 为上述固定 SHA 的项目 checkout；运行 `bash rebuild.sh`。需要 Blender 4.3.2（`-t 2`）、Python NumPy/SciPy/Pillow、本机 Chromium（非安装的 chromium 可由 `LS_PLAYWRIGHT_ADAPTER` 提供）。最终用 `prepare-handoff.sh` 产出同机位图。独立重建记录与 GL/几何证明附后。
