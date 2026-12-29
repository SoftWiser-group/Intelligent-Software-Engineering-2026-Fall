# 结构化需求对 Coding Agent 产出质量的影响

**选题方向** Track 1（如何更系统地使用 Coding Agent 完成软件开发）

## 项目简介

本组比较两种基于编码智能体的软件开发流程：**规格驱动**（实现前先撰写规格说明与验收标准）与**直接实现**（不写文档，边做边改）。

- **任务**：浏览器端的 3D 高斯点云（3D Gaussian Splatting，3DGS）编辑器。功能包括载入 `.ply` 场景、图层显隐、矩形框选、删除选区、撤销重做、整体缩放。由于给定的高斯渲染库只暴露整场景接口，投影、深度排序与 alpha 混合均需自行实现。
- **设计**：两臂使用同一份任务简报、同一模型、相同的 20 分钟预算，各自在独立仓库与独立会话中完成；唯一变量是实现之前是否撰写规格文档。产出由同一套 17 项自动化验收与四维连续量表（功能 35 / 稳定性 25 / 性能 15 / 可维护 25）评分。
- **结论**：两种流程各有优势。
  - 规格臂在**功能覆盖**（17/17 对 16/17）与**工程文档**（SPEC.md、自建 19 项验收、随机压测）上占优；
  - 直接臂在**渲染深度顺序**、**画面质量**（饱和度中位数 0.640 对 0.263、亮部占比 4.8% 对 22.8%）与**界面完整度**上占优；
  - 运行性能（帧间隔 p95 7.24 对 7.22 ms）与接力测试（两臂均为 4/4）基本持平。

  两种优势来自不同的反馈信号：规格臂按自行列出的验收条目收敛，条目覆盖处完整，条目之外的渲染顺序与界面状态不在视野内；直接臂按每次运行后的画面收敛，可见问题会被直接修正。

## 如何运行或复现实验

以下命令均在提交目录根下执行。

1. **环境**：Node.js ≥ 22（评测与运行器依赖全局 `fetch` / `WebSocket`）、Python 3.12（`numpy`、`Pillow`，仅参考渲染与图像指标需要）、Chrome 或 Edge（无头评测）。

2. **生成场景**（两个 118 MB 的 `.ply` 未随仓库提交，可按固定种子重新生成）：

   ```bash
   node code/harness/scene/gen-ply.mjs --which all --seed 20240501 --outdir code/arms/spec-arm/public/scenes
   node code/harness/scene/gen-ply.mjs --which all --seed 20240501 --outdir code/arms/vibe-arm/public/scenes
   ```

3. **启动某一臂**：

   ```bash
   cd code/arms/spec-arm
   npm ci
   PORT=5173 node server.mjs        # 浏览器打开 http://127.0.0.1:5173
   ```

   `vibe-arm` 同理。

4. **跑 17 项自动化验收并计分**：

   ```bash
   node code/harness/acceptance/run.mjs --url http://127.0.0.1:5173/ --out artifacts/results/S1-acceptance-repro.json
   node code/eval/score.mjs --run S1 --arm spec --stage T1 \
     --acceptance artifacts/results/S1-acceptance-repro.json \
     --out artifacts/results/S1-scores-repro.json
   ```

   预期输出：17 项验收的 PASS/FAIL 明细，以及 F1/F3/F4/F5 与总分 S（与 `artifacts/results/S1-t1-scores.json` 对照）。

5. **渲染探针与参考渲染**（对应汇报中的深度顺序与画面质量数据）：

   ```bash
   node code/eval/pose0.mjs --url http://127.0.0.1:5173/ --out probes/pose-spec --natural
   node code/eval/probe.mjs --url http://127.0.0.1:5173/ --out probes/spec --tag spec --dist 14 --elev 18
   python code/eval/ref.py --pose probes/pose-spec/pose0.json --out probes/ref-spec.png
   ```

   对比图见 `artifacts/figures/`，生成脚本见 `code/eval/` 与 `code/tools/make_fig.py`。

## 材料索引

- [汇报 PPT](slides/slides.pptx)（附 [PDF](slides/slides.pdf)）
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)
- [开发记录与实验结果](artifacts/)
