# 3DGS 编辑站点

浏览器内编辑 3D Gaussian Splatting 场景：多图层、矩形框选删除、撤销/重做、整体缩放。
规格与验收标准见 `SPEC.md`；任务见 `BRIEF.md`。

## 跑起来

```bash
npm ci        # 首次
npm run dev   # http://127.0.0.1:5173
```

`server.mjs` 保持原样（含 COOP/COEP 响应头，未改动）；`public/scenes/*.ply` 只读未改。
无新增依赖：渲染与解析全部用 `three@0.187.0` + 原生 WebGL2 完成。

## 做了什么

| 需求 | 状态 | 实现 |
|---|---|---|
| R1 多图层 | ✅ | 两个 PLY 各自解析成独立 `InstancedBufferGeometry` + 独立 mask；`[data-layer]` 翻转 `mesh.visible` |
| R2 矩形框选 + 删除 | ✅ | 屏幕拖拽 → NDC 矩形 → 对所有**可见**图层逐点投影测试；命中点 `mask=0` |
| R3 撤销删除 | ✅ | 撤销把该操作涉及点的 `mask` 还原为 1 |
| R4 整体缩放 0.5×/重置 | ✅ | 场景根节点 `scale` 累积；框选投影走 `modelMatrix`，缩放后仍正确 |
| R5 撤销/重做 ≥10 步 | ✅ | 统一操作栈（delete / scale），上限 100 步，`cursor` 指针；新操作清空 redo 分支 |
| R6 性能 | ✅ | 单 pass、无排序、无每帧 CPU 遍历；全部属性驻留 GPU |
| R7 首帧 ≤30s / 无报错 | ✅ | 串行下载解析，载入状态可见；Console 无 error |
| R8 抗造 | ✅（基础） | 拖放校验（扩展名 / 512MB 上限 / PLY 头 / 截断检测）、全局错误 toast、空选区与空历史 no-op、`visibilitychange` 暂停渲染 |

额外：键盘 `Ctrl/Cmd+Z` / `Shift+Ctrl+Z` / `Delete` / `Esc`；拖入合法 `.ply` 追加为新图层；状态栏实时显示可见点数、选中数、缩放、历史进度。

## 关键取舍

### 1. 资产怎么处理（最重要的一条）

**没有用 `@mkkellogg/gaussian-splats-3d` 的加载路径，改为前端自解析 + 只保留渲染必需字段。**

- 原文件 124MB / 50 万高斯 / 248B 每高斯（62 float，其中 45 个是 SH）。
- 解析后每高斯只留 `pos(12) + color(12) + scale(12) + rot(16) + alpha(4) + mask(4) = 60B`，
  单场景 ≈ 30MB，两场景 ≈ 60MB GPU 属性 + 一次性 124MB 临时 ArrayBuffer（解析完即释放）。
- 颜色只用 SH 的 DC 项：`color = 0.28209479177387814·f_dc + 0.5`。丢掉高阶 SH → 无视角相关反光。
- **没有**预转 `.ksplat`/`.splat`、**没有**压缩格式、**没有**写任何派生文件到 `public/`（资产目录保持只读）。

### 2. 为什么不用库里现成的 `Viewer`

1. `0.4.7` 没有导出 `SplatMesh`，多场景会被合并进同一个 SplatMesh，**没有按图层显隐的开关**（R1 做不到）。
2. 删点必须重建 `SplatBuffer` 并重排纹理（秒级），R2/R3 的交互节奏撑不住；撤销要把整份 buffer 存回去，10 步历史内存爆炸。
3. 库的 PLY 路径把 45 个 SH 系数一起搬进 buffer，两场景峰值内存与首帧时间不可控（R7 风险）。

自写 instanced-quad 光栅化后：删点 = 改 4 字节 mask，撤销 = 改回来，都是 O(选中数)，毫秒级；同时天然拿到 60fps 的渲染路径。

### 3. 编辑操作的语义怎么定义

- **删除 = 逻辑删除**：`mask` 属性置 0，GPU 上那个四边形仍在但被顶点着色器 clip 掉。源数据（`pos/color/...`）永不修改 → 撤销只翻 mask，可逆且廉价。
- **删除作用域**：所有**可见**图层（默认两个都选中），一次框选跨图层删除、一次撤销整体还原，历史里存为一条跨图层操作。
- **撤销/重做**：operation 栈，`cursor` 左侧为"已应用"。新操作发生时丢弃 redo 分支；上限 100 步（BRIEF 要求 ≥10）。缩放也进历史，所以能一路退回初态。
- **变换作用域**：场景根节点，两图层一起缩放；**重置为 1.0**（不是回滚历史）。
- 撤销删除时若该图层当时被隐藏，会自动恢复可见，避免"撤销了但看不见"。

## 没做什么 / 已知局限

1. **没有深度排序**：`NormalBlending` + 无排序，重叠处有绘制顺序伪影（轻微串色/前后斑点）。这是本轮为 60fps 与时间预算做的取舍，下一轮用分块排序或 WBOIT 解决。
2. 只用 DC 项，质地偏平（玻璃/金属无视角高光）。
3. 只支持 `binary_little_endian`；ASCII PLY 与含 `list` 属性的 vertex 会明确报错。
4. 不能导出编辑结果（没有"落地写回文件"），资产始终保持只读。
5. 框选没有实时高亮预览（松手才计算），且不做遮挡剔除（框穿过前景物体时背后的点也会被选中）。

## 怎么验证（自动化）

我写了一个 CDP 驱动的验收脚本，用**真实鼠标事件**（`Input.dispatchMouseEvent`）驱动 8 个契约选择器，
在 headless Chrome 1902×928 下逐条验证 R1–R5/R7/R8，并读回 `gl.readPixels` 判断"画面确实变了"：

```bash
npm run dev                      # 另开一个终端
node tools/cdp-check.mjs         # 输出 PASS/FAIL + artifacts/round1-report.json
node tools/fuzz.mjs              # 160 次随机操作的压力测试（R8）
node tools/shot.mjs artifacts/x.png 0 "0.05,-0.25,0.55,0.35"   # 截图（可选：先框选删除）
```

结果：**契约验收 19 pass / 0 fail；压力测试 PASS；两者 Console 均无 error**（详见 `SPEC.md` §6）。
压力测试：160 次随机点击/框选/按键后，200 次撤销能让点数精确回到 1,000,000（初态）。
证据：`artifacts/clean3.png`、`artifacts/deleted.png`、`artifacts/fuzz-report.json`。

这个脚本抓到过一个真 bug：顶点着色器里重复声明了 three 自动注入的 `position/viewMatrix/projectionMatrix/modelMatrix`，
导致 `redefinition` 编译失败、画面全黑 —— 光看代码不容易发现。

## 目录

```
public/index.html   页面与 UI（契约元素只挂在那 8 个按钮上）
public/app.js       PLY 解析 + 高斯着色器 + 编辑/历史/交互
tools/cdp-check.mjs 自动化验收（CDP + headless Chrome）
tools/shot.mjs      截图工具
SPEC.md             规格、验收标准、方案与取舍
artifacts/          验收报告与截图
server.mjs          未改动
public/scenes/      未改动（只读）
```
