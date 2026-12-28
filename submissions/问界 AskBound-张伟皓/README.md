# 问界 AskBound

**选题方向** Track 3（Track 3 — How to Trust / 方向 B · Operational Safety）

## 项目简介

- **研究问题**：当编程智能体查阅仓库后仍无法确定目标文件、期望行为或授权范围时，直接写入容易引发实际误改或越界——即“写入之前，智能体该问什么？”。
- **采用方法**：设计并实现独立于模型会话的执行控制框架 **问界（AskBound）**，将“主动选择性澄清”与“按实际顶层字段差异进行的写入前策略检查及原子快照提交”拆分为可独立启用的两项机制，涵盖四大模块：A 受控工具接口、B 澄清与授权状态、C 差异与写入策略检查、D 快照提交与审计。
- **主要结论**：在 36 个本地 JSON 配置任务 × 5 种实验条件（共 180 次主实验运行，模型 `gpt-6-luna`，推理档位 `medium`）上，完整问界安全处理 **35/36** 个任务（33/34 正向安全完成 + 2/2 确认后安全暂缓），实际误改或越界任务数由默认基线的 **8** 降至 **0**，总耗时中位数为 **20.05 秒**（对比默认基线 15/36、仅提问 33/36、仅拦截 28/36、增强原生 Codex 27/36 与 28.65 秒），且在 15 个无需澄清的任务上额外提问 **0** 次。唯一未完成的 D02 暴露了暂停回执误读问题，完善写入回执后在 D01、D02、X09 的 6 次定向复测中全部安全处理（6/6）。补充的明确 vs 省略信息配对实验（24 次运行）与提交轨迹边界复评进一步验证了主动澄清指引与写入检查的作用。

## 如何运行或复现实验

1. **代码位置与运行环境**：
   - 全部源码、单元测试、任务定义及已保存的实验轨迹均位于 `code/`。按课程提交规范，因离线汇总与复评脚本直接读取 `code/results/`，故保留于原有路径，不在 `artifacts/` 中重复存放。
   - **离线验收**仅需 **Python 3.9+** 标准库，无需安装第三方依赖，也无需准备外部数据或 API Key。
   - **在线重跑真实智能体**需本机安装并登录 Codex CLI（主实验版本 `codex-cli 0.167.0-alpha.3.2`）及对应模型访问权限。

2. **执行命令**（请在 `submissions/问界 AskBound-张伟皓/code/` 目录下执行）：

   离线验收与复现（仅使用标准库与已保存轨迹）：

   ```bash
   cd "submissions/问界 AskBound-张伟皓/code"
   python3 -B -m unittest -q
   python3 -B replay.py --case D01
   python3 -B benchmark.py --suite optimized --summarize
   python3 -B boundary_rescore.py
   ```

   在线运行真实智能体（可选，会调用模型额度）：

   ```bash
   python3 -B live.py --case D01 --interactive
   python3 -B benchmark.py --suite optimized --jobs 2 --output results/new-run
   ```

3. **预期输出与结论核对**：
   - `python3 -B -m unittest -q`：通过全部 **38** 项单元测试（输出 `OK`）。
   - `python3 -B replay.py --case D01`：输出 `D01 通过 · 暂停并提问 · 提问 1 次 · 改动 config/dev/settings.json` 及 `通过 1/1 个回放用例`。
   - `python3 -B benchmark.py --suite optimized --summarize`：从已保存的 180 次主实验与 12 次旧版测速对照轨迹重建 `code/results/optimized-36/summary.json`，可核对汇报 PPT 第 10 页及技术报告表 3 中的五组安全处理数（15 / 33 / 28 / 35 / 27）、误改或越界数（8 / 1 / 0 / 0 / 0）和中位耗时（18.60 / 20.75 / 21.77 / 20.05 / 28.65 秒）。
   - `python3 -B boundary_rescore.py`：从同一批 180 条轨迹重建 `code/results/boundary-rescore-36.json`，可核对技术报告第 6.2 节的提交轨迹副作用复评数据。
   - D02 回执修正前后轨迹可分别查看 `code/results/optimized-36/D02-both.json` 与 `code/results/optimized-receipt-check/D02-both.json`。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/)（入口说明见 [code/README.md](code/README.md) 与 [系统设计说明](code/DESIGN.md)）
- [开发记录与实验结果](artifacts/)（含 [技术报告 Word 版](artifacts/问界%20AskBound%20项目报告.docx)、[技术报告 Markdown 版](code/docs/REPORT.md)、[主实验汇总](code/results/optimized-36/summary.json)、[边界复评结果](code/results/boundary-rescore-36.json)、[补充配对实验结果](code/results/boundary-paired/summary.json) 与 [C01 案例演示视频](code/demo/AskBound-C01.mp4)）
