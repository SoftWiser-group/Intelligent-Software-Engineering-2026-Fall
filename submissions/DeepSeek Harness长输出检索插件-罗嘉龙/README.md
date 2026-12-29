# DeepSeek Harness 长输出检索插件

**选题方向：Track 2 — 改进现有 Coding Agent 的组件或 Harness。**

组长：罗嘉龙；组员：孙纯伟。具体分工见 [CONTRIBUTIONS.md](CONTRIBUTIONS.md)。

## 项目简介

Coding Agent 执行测试或构建命令后，超长工具输出通常只向模型展示头尾。关键证据位于中间时，模型需要自行定位完整日志、搜索关键词并读取局部内容。本项目在 DeepSeek Harness（DSH）中实现两层可消融的插件：

1. **完整日志接入与检索工具**：自动接入 Windows `pwsh` 留存的完整 stdout/stderr，绑定会话引用；`spill_search` 提供字面量检索、完整匹配计数、物理行号和前／末次匹配选择，`spill_read` 提供有大小限制的字符窗口读取。
2. **稀疏导航索引**：自动扫描固定日志词表，过滤高频词，输出实际关键词、匹配次数和末次命中附近的读取位置。索引只提供导航，不生成任务答案，也不强制模型停止检索。

## 实验与主要结论

最新 Phase 6 在六类合成长日志定位任务上，每类两个 seed，共 12 道既有题目，比较原生 DSH、仅检索工具、检索工具＋索引，共 36 个独立 CLI 会话。主任务模型实际记录为 `deepseek-official / deepseek-flash`，`reasoningEffort=high`。

| 指标（每次运行的均值） | 原生 DSH | 仅检索工具 | 检索工具＋索引 |
| --- | ---: | ---: | ---: |
| 严格正确 | 12/12 | 12/12 | 12/12 |
| 累计输入 token，含缓存读取 | 149,305.67 | 75,901.58 | 81,649.17 |
| 额外工具调用 | 5.58 | 2.50 | 2.00 |
| 完整 CLI 耗时／秒 | 26.14 | 10.70 | 10.85 |

仅工具相对原生，平均累计输入减少 49.2%，耗时减少 59.1%。索引相对仅工具的额外收益不稳定：调用减少，但累计输入增加 7.6%，耗时增加约 1.4%。当前保守推荐仅检索工具，索引作为实验选项。所有工具调用、纠错与失败开销均保留。

累计输入按每轮模型 usage 的未缓存输入与缓存读取累加，包含重复上下文；它不等于费用。实验验证合成日志信息定位，不直接验证代码修复能力。Phase 6 是既有题目的重复验证，每题每组一次；样本较小，结论不外推为普遍收益。

## 如何运行或复现实验

两种复现方式都从本组目录执行；详细说明见 [代码说明](code/README.md)。

### 不调用模型：离线复算已提交结果

环境：Python 3.12；Windows 若缺少 IANA 时区数据，先执行 `python -m pip install -r code/requirements.txt`。

```powershell
python code/scripts/reproduce.py --phase phase6
```

该命令校验脱敏归档全部成员的 SHA-256，在本组目录的 `.work/` 中恢复冻结代码与日志，展开 gzip，重新评分并检查与已提交逐次结果和关键汇总一致。不访问 API，不修改提交的结果。复算历史批次可用 `--all`。

### 重新运行模型实验

需要 Windows、可用的 DSH 安装和自己的 DeepSeek API 凭据；历史实验 DSH 包接口为 `0.2.1-rc.5`，Node.js 为 22.16.0，Python 为 3.12.14。当前插件为 0.1.1。完整步骤、模型配置与版本限制见 [在线运行说明](code/README.md#重新运行模型实验)。重新运行会产生 API 费用，数值可能因服务、缓存和模型随机性变化。

## 材料索引

- [期末汇报 PPT](slides/slides.pptx)：采用组员确认的“汇报版”，文件内容未修改。
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/README.md)
- [实验材料与归档映射](artifacts/README.md)
- [最新完整报告](artifacts/phase6/documentation/phase6/RESULTS.md)
- [最新六类任务结果](artifacts/phase6/documentation/phase6/BY-TASK.md)
- [逐次结果 CSV](artifacts/results/trial-scores.csv)
- [设计演进与失败案例](artifacts/DESIGN-AND-CASES.md)

提交目录排除了 `.env`、已安装依赖、本机 DSH home、原项目 Git 历史和 PPT 草稿。冻结源码按内容去重；历史来源文件在 `ARCHIVE-MAP.json` 中映射到唯一提交副本，离线复算脚本负责恢复原始目录结构。
