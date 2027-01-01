# 开发记录与实验结果

## 评测结论（汇报使用）

| 文件 | 内容 |
| --- | --- |
| [实验评估.md](实验评估.md) | 基线与联合版 300 题配对对比 |
| [grades-baseline.json](grades-baseline.json) | 原版 mini-SWE-agent 逐题官方判定 |
| [grades-ours.json](grades-ours.json) | 联合组件逐题官方判定 |
| [comparison-summary.json](comparison-summary.json) | 由两份 grades 汇总的解决率、花费、配对表 |

## 方法说明

| 文件 | 内容 |
| --- | --- |
| [组件说明.md](组件说明.md) | 经验组件与淘汰组件的实现说明（联合版） |
| [组员3-淘汰组件说明与实验评估.md](组员3-淘汰组件说明与实验评估.md) | 淘汰组件独立交付时的方法与回放实验 |
| [组员2-淘汰组件合并指南.md](组员2-淘汰组件合并指南.md) | 两组件合并接口 |

## 基线环境

| 文件 | 内容 |
| --- | --- |
| [SOURCE_COMMIT.txt](SOURCE_COMMIT.txt) | 官方仓库与评测固定提交：https://github.com/SWE-agent/mini-swe-agent/tree/04d809ceab9df28f9adaed044884180159172930 |
| [mini-SWE-agent-环境配置说明.md](mini-SWE-agent-环境配置说明.md) | 环境与依赖 |
| [mini-SWE-agent-300题基线报告.md](mini-SWE-agent-300题基线报告.md) | 300 题基线报告（与 `grades-baseline.json` 一致：188/300） |

## 淘汰组件独立验证

`context-eviction-replay/` 下三个预算的 `metrics.json` 与 `replay-integrity.json`，对应 PPT 中 12,000 / 32,000 / 65,000 的回放表。`context-eviction-handoff/` 是启用/关闭淘汰的联调轨迹对照。`member3-context-eviction.patch` 是组员 3 相对基线的补丁。

PPT 用到的两条轨迹样例：

- 基线查询变长：`trajectory-samples/baseline/astropy__astropy-14182.traj.json`
- 联合版压缩：`trajectory-samples/ours/sympy__sympy-24066.traj.json`

## 未放入本仓库的材料

- **300 题完整轨迹**：[https://box.nju.edu.cn/d/660950c878b741299e96/](https://box.nju.edu.cn/d/660950c878b741299e96/)。目录 `baseline/` 是原版基线结果，`output/` 是联合组件 ours；其中含 `grades.json` 与 `trajectories/`。
- **mini-SWE-agent 上游源码**：官方仓库 [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent)，评测提交 [04d809ceab9df28f9adaed044884180159172930](https://github.com/SWE-agent/mini-swe-agent/tree/04d809ceab9df28f9adaed044884180159172930)（包版本 2.4.6）。Docker 镜像按 SWE-bench 评测流程拉取。
- **API Key、`.env`**：按课程要求不上传。
