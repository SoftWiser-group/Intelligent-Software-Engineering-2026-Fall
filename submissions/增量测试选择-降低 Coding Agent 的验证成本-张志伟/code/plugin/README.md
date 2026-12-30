# dsh-verify-cost

给 Coding Agent 的验证环节加一个**成本开关**：同一个 `verify` 工具，可以选择
「跑全套」「按改动选测」「省到极致（文档改动直接跳过）」，并把每次验证的
测试数、耗时、反馈字节记进账本。

> 课程项目：智能软件工程导论 Track 2 — 面向 Coding Agent 的验证成本控制。
> 实验数据见 `../../artifacts/results/`；选题过程见 `../../artifacts/docs/`；项目说明见 `../../README.md`。

## 它解决什么

Agent 改完代码后通常有两种极端：要么每轮 `pytest` 跑全套，慢且输出长；要么只跑
自己记得的那一个测试，容易漏掉回归。中间那层「这次 diff 到底该跑哪些测试」没有
工具负责。本插件用仓库里已经缓存的覆盖率映射（测试 → 覆盖行）做选择：

1. `git diff -U0` 取出本次改动的文件与行号（未跟踪文件按全文计）；
2. 查 `.verify/map.json`，选出「覆盖任一改动行」的测试；
3. 加一条安全网：改动了 `pkg/mod.py`，至少带上 `tests/test_mod.py`；
4. 没有映射、没有命中、或改动行无人覆盖时，明确回退全套并说明原因；
5. 结果写 `.verify/ledger.jsonl`，供报告与复现使用。

## 四种模式

| 模式 | 行为 | 适用 |
|---|---|---|
| `full` | 跑全套测试 | 发版前、怀疑跨模块回归 |
| `selected` | 只跑覆盖改动行的测试（含同模块安全网） | 日常迭代 |
| `naive` | 只按 `tests/test_<module>.py` 文件名匹配 | 文件名基线的消融对照 |
| `budget` | 文档类改动直接跳过；其余同 `selected` | 长会话、赶时间 |

模式由环境变量 `DSH_VERIFY_MODE` 决定，默认 `budget`。

## 安装

```bash
export DSH_HOME=/path/to/your/.dsh-home
dsh plugin --profile headless add /absolute/path/to/plugin
```

`dsh plugin add` 会把包加进 profile 的 `dependencies` 与 `dsh.profile.bundles`，
插件的 `cordis.patch.yml` 随即生效。启动后应能看到 `verify` 工具。

Python 侧依赖 `pytest` 与 `coverage`（仅建映射时需要 coverage）：

```bash
python -m venv .venv && .venv/bin/pip install pytest coverage
```

## 工具参数

```json
{ "reason": "修完 mean() 的空序列守卫，确认 calc 相关测试" }
```

返回一行摘要 + 原始 pytest 输出（上限 12,000 字符）：

```
verify(selected): 28/634 tests, 0.2s, 0.1KB, exit=0, changed=1 file(s), uncovered_lines=0
```

完整 JSON 字段：`mode / skipped / reason / selected / totalTests / changedFiles /
uncoveredLines / durationMs / bytes / exitCode / output / text`。

## 环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `DSH_VERIFY_MODE` | `budget` | `full` / `selected` / `naive` / `budget` |
| `DSH_VERIFY_PYTHON` | `python3` | 跑 pytest 的解释器（建议指向装了 pytest 的 venv） |

## 覆盖率映射

`.verify/map.json` 由 `bench/make_bench.py` 在基准仓库里生成一次并提交：

```json
{ "tests": { "tests/test_calc.py::test_mean[values0-0.0]": { "faultlib/calc.py": "7,8" } },
  "total": 634 }
```

真实仓库可以用同样的办法生成：在 CI 里跑一次
`coverage run --context=test -m pytest`，把上下文导出成上面的形状即可。映射缺失时
插件不会猜，直接回退全套。

## 已知边界

- 选择基于**行覆盖**，不建模 fixture / 参数化 / 动态导入的隐式依赖；安全网只兜住
  「同模块同名测试」这一种常见情况，不保证零漏检——所以 `full` 模式始终保留。
- 只支持 git 工作区；非 git 目录直接回退全套。
- 账本只追加，不做轮转；实验脚本每次运行前会清空它。
