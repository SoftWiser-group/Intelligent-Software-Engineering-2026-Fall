# 开发与验证记录

## 复现基线时遇到的差异

初次运行时，估算量为 28,059 个 token。检查输出发现，环境中没有安装 slim，输出头里出现较长的 Python 解释器路径。将与项目入口配置一致的 [bin/slim](../code/bin/slim) 放到实验进程的 PATH 首位后，估算量回到 25,471。测试输入与计分公式保持不变。[基准结果](results/original.txt)与上游公布值一致。

极深的 JSON 在调试模式下曾触发两项递归测试失败。改进版在递归超限时回退到文本截取。为隔离这项改动，[复现脚本](../code/reproduce.py)会在临时目录中恢复[原始压缩入口](../code/lab/compress_init.original)并移除新增记忆模块，再运行原版基准。

## 为什么单独保留路径

原版 28 项未通过的检查中，有 23 项来自同一份中等规模文件列表。目录分组缩短了列表，但省略了后续可能使用的文件名。新增的[路径清单](../code/src/ctxslim/path_memory.py)从历史工具输出提取路径，组装上下文时跳过已经显示的部分。[回放脚本](../code/lab/compare.py)先完成选择，再用后续命令评分。

为了区分额外空间和内容选择的影响，[等预算对照](../code/lab/validate.py)逐步限制旧摘要的截取长度。180 次检查累计，旧摘要比路径清单少用 34 个估算 token，少命中 6 次。逐项目结果与指标定义见[实验报告](REPORT.md)。

## 成功和失败案例

- Astropy 12907 第 7 步再次打开 `astropy/modeling/separable.py`。它在候选清单中排第 2，补回两条即可找回。
- Astropy 13398 第 9 步使用的 `astropy/coordinates/tests/test_intermediate_transformations.py` 排第 74。即使补回上限增加到 64，该路径仍不可见。[排名明细](results/rank_audit.csv)保留了全部 18 次遗漏的记录。

## 提交前核验

在独立副本中分别使用随包特征和本地保存的 20 条公开轨迹片段进行复现，后者先按来源清单核对哈希。核验脚本逐行比较结果表，并将重算数值与最终版 PPT 的六张图表缓存进行比对。离线运行沿用已保存的等预算结果，使用原始轨迹的运行重新计算该对照。

- [离线核验](results/offline-check.txt)
- [轨迹回放日志](results/full.log)和[结果核验](results/check.txt)
- [单元测试输出](results/pytest.txt)

本项目使用 Codex 辅助编写代码、执行复现实验和整理材料。结果来自确定性的本地文本处理，未重新运行大模型。
