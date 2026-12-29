# SPEC — 3DGS 编辑站点（第 1 轮：20 分钟检查点）

> 本文件是 `BRIEF.md` 的实现规格。BRIEF 只说要什么；这里定"怎么算做到了"。
> 实现改了做法就同步改这里（见 §6 进度表）。

## 1. 需求拆解

| # | BRIEF 要求 | 拆成可执行的点 | 验收标准（怎么判定"做完了"） |
|---|---|---|---|
| R1 | 多图层，各自显隐 | 两个 PLY 各自解析成独立图层（独立 geometry + 独立 mask），初始都可见；点 `[data-layer]` 翻转 `mesh.visible` | 页面初始两图层都渲染；点 gallery 后只剩 rings 的画面，再点回来 gallery 恢复；点击不触发整页刷新、不重新下载资产（network 无新请求） |
| R2 | 矩形框选 + 删除 | 屏幕空间矩形 → NDC → 对所有**可见**图层的每个高斯中心做投影测试（`w>0`），命中集合写入 `mask=0`；拖拽时画矩形 overlay；状态栏显示"选中 N 点" | 选 `[data-tool="rect"]` 后在画布拖出一个矩形，矩形内的高斯从画面消失（非全屏消失）；删除前后 `#status` 的可见点数下降且与选中数一致；框外点不受影响 |
| R3 | 撤销删除 | 删除压入历史；撤销把该操作涉及的高斯 `mask` 还原为 1 | 删除后点 `[data-action="undo"]`，画面回到删除前的像素状态（逐点 mask 全 1），可见点数回到删除前 |
| R4 | 整体变换 0.5×/次 + 重置 | 场景根节点 `scale` 累积 ×0.5；框选投影走 `modelMatrix`，所以缩放后框选依然正确 | 点 3 次 `scale-down` → 场景明显变小（累计 0.125×），`#status` 显示 0.125；点 reset → 回到 1.000 |
| R5 | 撤销/重做 ≥10 步 | 统一 operation 栈 `{type:'delete'|'scale'}`，`cursor` 指针 + 上限 100 步；undo/redo 各改一层 | 连续 10 次删除 + 10 次 undo → 逐点回到初态；再 10 次 redo → 回到终态；历史清空后再 undo 不报错、不崩 |
| R6 | 50 万高斯拖拽可用 | 单 pass、无排序、无 CPU 上传；全部属性在 GPU（instanced）；渲染循环用 rAF，无每帧 JS 遍历 | 两个图层同时可见时轨道拖拽连续不卡顿（目标 ≥30fps，设计目标 60fps）；Chrome Performance 无长任务 >100ms |
| R7 | 首帧 ≤30s、dev 能起、控制台无报错 | 串行 fetch+解析（避免 2×124MB 峰值内存）；LOADING 状态可见；`npm run dev` 保持 `server.mjs` 原样 | `npm run dev` → 打开 `http://127.0.0.1:5173`，30s 内看到两个场景，Console 无 error |
| R8 | 抗造 | 拖入文件做扩展名/大小/PLY 头校验，失败给 toast 且不破坏现有场景；全局 `error`/`unhandledrejection` 兜底；空选区删除、空历史 undo 均 no-op + 提示；`visibilitychange` 暂停/恢复 rAF | 拖入 .txt/截断的 .ply/超大文件 → 出 toast，现有画面继续可用；空选区点删除不崩；切标签页 10s 回来画面正常、相机不乱跳 |

## 2. 技术方案

### 2.1 资产处理（关键取舍）
BRIEF 说 118MB/场景、500k 高斯、248B/高斯。**决策：不预转 .ksplat/.splat，改为前端自解析 + 只保留渲染必需字段。**

- 理由：库 `0.4.7` 的 PLY 路径把整份 SH 系数搬进 SplatBuffer 并做排序/重排，两个场景峰值内存 ~2×300MB+，首帧时间不可控（R7 风险）；且该库没有导出 `SplatMesh`，删点必须重建 buffer（秒级），R2/R3 交互做不了。
- 做法：`fetch → ArrayBuffer → 解析 header（校验 format / element / property 表）→ 按 property 索引取出 14 个字段 → 丢弃其余 48 个 SH 系数`。每高斯只留 `pos(12B) + color(12B) + scale(12B) + rot(16B) + alpha(4B) + mask(4B) = 60B`，500k ≈ 30MB。
- 颜色：只用 SH DC 项，`color = 0.28209479177387814 * f_dc + 0.5`（丢高阶 SH → 无视角相关反光，这是本轮明确取舍）。

### 2.2 渲染
自写 instanced-quad 高斯光栅化（`ShaderMaterial`，WebGL2）：

- 顶点着色器：四元数→旋转矩阵 R，`M = R·diag(scale)`，`Σ = M·Mᵀ`；用 `mv = viewMatrix·modelMatrix` 把协方差变到相机空间；Jacobian `J` 投影到屏幕得到 2D 协方差；求特征值/特征向量 → 屏幕空间两个主轴，`±2σ` 展开成四边形。`mask<0.5` 的高斯直接 clip 掉（不占几何，只占顶点）。
- 片元：`α = exp(-0.5·r²)·α_i`，`α<0.004` discard，普通 alpha 混合（`NormalBlending`，`depthTest:false`）。
- 不使用库：`Viewer` 单实例只能持有一个合并后的 SplatMesh，无法按图层显隐；自写渲染还顺便拿到 60fps 的基础（无排序、无 CPU 上传）。

### 2.3 编辑语义（关键取舍）
- **删除**是"逻辑删除"：`mask` 属性置 0，GPU 上还在（顶点被 clip），但不可见、不可再选中、计入可见点数减 1。
- **撤销**只把 mask 翻回 1 → O(选中数)，不需要重建 buffer，所以能撑 10 步以上、毫秒级。历史步数上限 100。
- **重做**栈在新的编辑操作发生时清空（标准行为）。
- **框选作用域**：所有可见图层（默认两个都选中），跨图层一次删除、一次撤销。
- **变换作用域**：场景根节点，两图层一起缩放（"整个场景缩小"）。
- 未做（本轮到点）：拖拽框选时的实时高亮预览、按图层独立历史、压缩格式、SPZ。

### 2.4 抗造
`parsePly()` 全程 `try/catch` + 明确错误文案（非 PLY / 截断 / 非法 format / 缺属性）；拖入文件先查大小（>512MB 拒绝）再查头；`window.onerror`、`unhandledrejection` 统一 toast；`visibilitychange` 暂停 rAF，避免回来后 `dt` 过大导致相机跳变。

## 3. 自动化契约映射

| 选择器 | 元素 | 行为 |
|---|---|---|
| `#viewer` | `div`，内含 `<canvas>` | 渲染容器 |
| `[data-layer="gallery"]` | 按钮 | 翻转 gallery 图层 `visible` |
| `[data-layer="rings"]` | 按钮 | 翻转 rings 图层 `visible` |
| `[data-tool="rect"]` | 按钮 | 进入/退出矩形框选模式（active class 标记） |
| `[data-action="delete"]` | 按钮 | 删除选中点（无选区 → 提示，不压栈） |
| `[data-action="undo"]` | 按钮 | 撤销一步 |
| `[data-action="redo"]` | 按钮 | 重做一步 |
| `[data-transform="scale-down"]` | 按钮 | scale ×= 0.5 |
| `[data-transform="reset"]` | 按钮 | scale = 1 |
| 初始态 | — | 两图层可见，scale = 1 |

契约属性只挂在 8 个按钮上，`html/body/包裹层` 不带这些属性。

## 4. 任务清单

| 阶段 | 任务 | 状态 |
|---|---|---|
| P1 | 读 BRIEF、评估库能力（`addSplatScene` 合并、无 SplatMesh 导出） | done |
| P2 | 写 SPEC.md | done |
| P3 | PLY 解析器（header 校验 + 14 字段抽取 + 截断检测） | done |
| P4 | instanced-quad 高斯着色器 + 渲染循环 + OrbitControls | done |
| P5 | 图层显隐 / 框选 / 删除 / mask / 历史栈 / 缩放 | done |
| P6 | 状态栏、toast、拖放校验、visibilitychange | done |
| P7 | README（资产处理 + 编辑语义取舍） | done |
| P8 | dev server 起 + 控制台检查 | done |
| P9 | 自动化验收脚本 `tools/cdp-check.mjs`（headless Chrome + CDP 驱动契约按钮）+ `tools/shot.mjs` 截图 | done |
| 后续 | 深度排序（分块/worker）、框选实时高亮、每图层独立历史、压缩资产 | todo |

## 6. 验收实况（本轮跑过的证据）

`node tools/cdp-check.mjs`（headless Chrome，1902×928 viewport，真实 `Input.dispatchMouseEvent` 拖拽）：
**19 pass / 0 fail**，Console 无 error。关键数据：

| 检查 | 结果 |
|---|---|
| 两图层就绪 | 1.3 s（本地，远低于 30 s） |
| 初始态 | gallery 500000 / rings 500000，均可见，scale=1 |
| 非全黑 | litFrac 0.106 → 0.152（取景收紧后） |
| R1 关 gallery | litFrac 0.106 → 0.070；再点回 0.106 |
| R4 两次缩小 | scale=0.25，litFrac → 0.006；reset → 1 |
| R2 框选+删除 | 选中 946328，存活数 1000000 → 53672，**removed === selected** |
| R3 撤销 | 点数回到 [500000, 500000]，litFrac 回到 0.106 |
| R5 重做/多步 | redo 回删除后；cursor 6 → 0 后点数完全复原 |
| R8 坏文件 | `.txt` → "只接受 .ply"；截断/缺属性 PLY → 明确缺失字段列表；场景不丢 |
| R8 切标签页 | 回来后 litFrac > 0（仍正常渲染） |
| R8 随机压力（`tools/fuzz.mjs`） | 160 次随机操作（狂点 8 个按钮 / 随机框选删除 / 随机按键）→ Console 无 error，200 次撤销后点数回到 **1,000,000**、取景回到初态；`hist` 上限与 redo 分支清理正常 |

证据文件：`artifacts/round1-report.json`、`artifacts/clean2.png`（初始画面）、`artifacts/deleted.png`（框选删除后，右侧被干净切掉 → 屏幕空间"穿透选择"语义）。

**本轮已修的真 bug**：顶点着色器里重复声明了 `position/viewMatrix/projectionMatrix/modelMatrix`（three 的 `ShaderMaterial` 会自动注入），导致 `redefinition` 编译失败、画面全黑。是验收脚本抓出来的，不是猜的。

## 7. 风险与已知局限

1. **未做深度排序**：`NormalBlending` + 无排序 → 重叠处会有绘制顺序伪影（轻微串色/前后面斑点）。这是本轮为 60fps 与 20 分钟预算做的取舍；下一轮用分块排序或 WBOIT 解决。
2. 只用 DC 项 → 无视角相关高光，玻璃/金属质感会偏平。
3. `binary_little_endian` 才支持；ASCII PLY 拒绝并提示。
4. 删除是 mask 语义，原始文件与内存中的源数据始终不变 → 无法"落地导出"，本轮不做导出。
