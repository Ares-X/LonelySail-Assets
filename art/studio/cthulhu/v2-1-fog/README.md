# 克苏鲁 V2.1 · 已登记素材的接入样例

目标包：`art/studio/cthulhu/v2-1-fog/`，基准 `Ares-X/LonelySail@b270e3a6c52b9add60f51040ef9847a43adde294`。三个既有 GLB 保持原样，不随本样例复制。这个包只有控制器、消费验收和接入说明。不改素材目录开关，不登记成游戏正式资产。

| 档位 | 已有文件 | 面数 · 形变 | SHA-256 |
| --- | --- | --- | --- |
| 高 | `lod-0.glb` | 10,767 · 29 | `1c38286a97ed7d9c4d0dd0df8ab3812db86b2dfa8c85a7e3ae7aca06a64d7c87` |
| 中 | `model.glb` | 10,767 · 10 | `3eb1b8116ba6f6df7ddf3523fe69a01fd68eff6ab81440f02a24af60a5b8ac13` |
| 低 | `lod-2.glb` | 10,767 · 6 | `a34a7e3a11d82137edf9b47cee083866abb8e277ac3049657143cfec8d270dd3` |

三档网格相同。高／中／低实际只改变贴图和形变预算，不是减面级别。无额外 GLTF 解码器。共用 96 秒动画时间轴和带符号的头部控制；切换保证共享头部参数和时间相位连续，不保证不同形变基础的全身表面逐点相同。

## 用现有游戏 GLTF 解析层接线

```js
import { createAncientGod } from './source/ancient-god.mjs';
// 由宿主导入项目已有的 src/render/scene/gltf-resource.js:parseGLTF。
const loader = {
  async loadAsync(url) {
    const response = await fetch(url, { signal });
    if (!response.ok) throw new Error('古神素材读取失败: ' + response.status);
    return parseGLTF(await response.arrayBuffer());
  },
};
const god = await createAncientGod({
  loader,
  baseURL: encounterModelBaseURL,   // 服务端映射表：上表中的三个文件名
  signal,
  presence: 0,
  preset: { wingSpan: 120, submerge: 10 }, // 仅示例，最终由遭遇场景标定
});
scene.add(god.root);
god.setAnchor(worldX, worldZ, yawRadians);
god.setPresence(1);                // 0–1，按时间进出场，不直接产生游戏事件
// 游戏 tick，dt 是秒；只有宿主主动传 qualityCap 时才启用自动选档：
god.update(dt, { seaLevel, qualityCap: 1, projectedSpanPx });
// 脚本镜头可选：归一化 yaw/pitch ∈ [-1, 1]，然后恢复 idle。
god.setHeadPose(-0.35, 0.10);
god.resumeIdleHead();
// 场景退出时：
god.dispose();
```

- 宿主负责水面遮挡、海雾、光照、绘制预算、位置、路径与事件。控制器不接管 renderer，不自建循环，也不应该在同一网格上再运行动画 mixer。
- `setQuality('low'|'standard'|'high')` 返回承诺。成功为 `true`；失败、被较新的请求替代或被上限拦截为 `false`；无效值会拒绝。只并行持有一次未完成解析，失败保持上个良好模型。不要让画质切换阻塞帧更新。过期的解析即便完成也不会入场。支持手动切换；自动距离选择用实际渲染缓冲像素测量，不用 CSS 宽高。
- 每次 GLB 解析创建独立 scene 时维持默认 `owned`。已有共享缓存实例用 `resourceOwnership:'borrowed'`，宿主保留原 geometry、textures、bitmap 及其最后回收责任；控制器隔离可变 graph/material/morph。自有模型从场景移除时同时释放 GPU 对象和不再使用的已解码 ImageBitmap；借用模型的图片由调用方回收。
- 这些文件目前在 Studio，不会自动进入游戏或离线包。实施真正接入时，先确定场景资源所有权、正式素材地址和现有构建器可发现的导入路径；不要把 Studio URL 写成生产 CDN 或离线资源。
- 模型由项目提供，继承现有素材版本的授权；此补充不改变 GLB 内容或另行授权。

## 验收

验收现在从独立素材仓运行，读取两个不同的目录：

- `GAME_ROOT`：保留 `b270e3a6` 的 GLTF 解析源码，以及该版本项目的 Three r187、Playwright Core 和 esbuild。验收检查解析器 SHA；当前游戏如果路径或源码已变，使用历史版本，不把这份验收冒充最新游戏的结果。
- `ASSET_ROOT`：默认是此脚本所在的素材仓根目录，也可指定单独的本地恢复目录。其 `art/studio/cthulhu/v2-1-fog/` 下应有上表三个已登记 GLB。使用已恢复的本地副本即可，不要重新上传或提交这三个文件。脚本只读本地 GLB，不访问私有 R2，也不写入游戏、素材仓或线上。

```sh
GAME_ROOT=/path/to/pinned/LonelySail \
ASSET_ROOT=/path/to/local/LonelySail-Assets \
node art/studio/cthulhu/v2-1-fog/verify.cjs --check-inputs

GAME_ROOT=/path/to/pinned/LonelySail \
ASSET_ROOT=/path/to/local/LonelySail-Assets \
CHROMIUM_PATH=/path/to/chromium node art/studio/cthulhu/v2-1-fog/verify.cjs
```

`--check-inputs` 仅核对文件和 SHA，不启动浏览器。完整检查开启本机回环 HTTP，用软件 Chromium WebGL2 实际绘制：三份文件均加载、10,767 三角面与一个图元分别实际绘制、带符号的头部变形变化可见、换档共享头部参数/相位/灯强度/根节点不跳、延迟加载不复活旧请求、双实例不串色/动作、资源所有权和重复清理。`verification.json` 保留分仓前在固定提交、从移动后的消费样例目录独立重跑的历史记录。原控制器会释放纹理对象，但在换档探针中没有显式关闭两个 ImageBitmap；此版本关闭两个，借用模式不会替宿主关闭。这份验收不覆盖真机性能、最新游戏海况、WebGPU 游戏路径、上线或整包离线。
