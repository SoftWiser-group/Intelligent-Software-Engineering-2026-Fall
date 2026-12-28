# 开发记录与实验结果

以下数据来自 2026 年 11 月 17 日对同一组版本的双平台复测。表格从本组保存的逐次 JSON 记录和 Cargo 日志提取，省略本机路径、账号和环境信息。所有比对均以同一配置下的原生调用为参照。

## 问题、选择与实现

1. **定位问题。** 在相同测试目录下比较 `python -m pytest` 和经 RTK 改写的命令。旧版可能从 PATH 选取另一套环境中的 pytest。即使解释器相同，模块入口和控制台入口也可能产生不同的导入路径。
2. **选择修复方式。** `rtk bypass` 可以直接执行原命令，但会放弃 pytest 输出过滤。我们将识别范围限定为字面 Python 可执行文件名或路径紧跟 `-m pytest`，执行时保留原调用，输出仍由现有过滤器处理。裸 `pytest` 维持原行为。动态解释器名和 `-m` 前的解释器选项不在本次覆盖范围内。
3. **提交和复测。** [初始实现](https://github.com/Shotsuke/rtk/commit/40712284fb6c452de58af42b5d80a400e9dd51b1) 与上游新增的 Cargo 命令分支修改了同一处重写逻辑。[同步上游后的版本](https://github.com/Shotsuke/rtk/tree/bed93517a87fd98af7b83ac7c73a764f3ea38213) 保留两个分支，用 [基线 6c94fc51](https://github.com/rtk-ai/rtk/tree/6c94fc51026937ff880a5b5a0eadd4b6de71bdf1) 重新做配对比较。实现和讨论见 [PR #5116](https://github.com/rtk-ai/rtk/pull/5116)。

## 一个可直接核对的失败案例

在 [公开 C++ 扩展项目](https://github.com/moi15moi/Coverage-bug-report/tree/2df897bbeb4b4224a9233641378f3d783989f548) 的源码目录运行 `python -m pytest tests/test_a_cpp_module.py`。普通安装后，源码目录下的同名包会挡住已安装的扩展。以下摘自 macOS 的 `coverage-root` 普通运行记录。

| 执行方式 | 退出码 | 关键输出 |
| --- | ---: | --- |
| 原生 | 2 | `ModuleNotFoundError: No module named 'coverage_bug_report.a_cpp_module'` |
| 旧版 | 0 | `Pytest: 1 passed in 0.01s` |
| 修复版 | 2 | `Pytest: 0 passed, 0 failed, 1 error in 0.03s` |
| 绕过过滤 | 2 | `ModuleNotFoundError` |

原生和修复版都在收集测试时报告错误。旧版启动的 pytest 还收到了额外的 `--tb=short -q -rxX` 参数。移到仓库外运行同一个测试文件，四组均返回 0。两种工作目录可在 [逐次结果](runs.csv) 中分别筛选 `coverage-root`、`coverage-outside` 核对。

## 14 个配置的比较

每个平台都跑四组。表中 `native` 是原生调用，`baseline` 是旧版，`patched` 或 `candidate` 是修复版，`bypass` 是绕过过滤。两个平台的下列计数一致。

| 每个平台的检查项 | 旧版 | 修复版 |
| --- | ---: | ---: |
| 7 个自建场景的退出码与完整观察记录一致 | 1/7 | 7/7 |
| 7 个公开及自建配置的测试结果一致 | 6/7 | 7/7 |
| 同一批配置的 pytest 参数一致 | 0/7 | 7/7 |

- **demo** 用真实 pytest 构造环境对齐、错误失败、错误成功、工作目录导入、复杂参数、标准输入和显式路径 7 种情况。每个场景运行 4 组，共 28 次。严格一致要求退出码和观察记录都与原生相同。
- **contract** 含两个公开项目各 2 个配置和 3 个自建控制，见 [清单](../code/fixtures/suite.json)。每组各运行一次普通模式和观察模式，共 56 次。观察器记录解释器、虚拟环境、工作目录、参数、选中的测试和各阶段结果。先检查两种模式退出码相同，再做组间比较。
- [runs.csv](runs.csv) 每行对应一次执行。macOS 和 Linux 各 84 次，共 168 行，覆盖同样的 14 个配置。计数不能用来估计故障发生率。筛选单个平台、单组和 `mode=observed` 后，`argv_match` 比较 pytest 参数，`outcome_match` 比较 contract 的退出码、测试选择、收集与各阶段结果，`strict_match` 比较完整记录。1 表示一致，0 表示有差异，空白表示未采集或不适用。字节数仅描述输出长度。

## 进程回归和工程兼容性

[5 项进程测试](regression.csv) 由本组随补丁新增。把同一个测试文件放进未修复的上游，两平台都只有“解释器缺失时不换用其他 Python”通过。修复后另 4 项也通过，分别检查指定解释器与参数、标准输入与未识别输出、相对可执行路径、原始命令权限。部分测试直接调用新增的过滤接口，因此 4 个失败不能当成 4 个独立的用户缺陷。

[工作区测试](workspace.csv) 是另一项兼容性检查。修复版默认套件在 macOS 通过 5,579 项，在 Linux 通过 5,586 项，均为 0 失败，另各有 8 项默认忽略。显式运行这 8 项时全部通过。5 项进程测试已包含在默认套件内。

关闭默认特性后，macOS 通过 5,072 项，Linux 通过 5,077 项、失败 1 项。失败项为 `unix::the_pipeline_swap_gate_never_sees_a_wrap`。在未打补丁的 Linux 基线上单独重跑 `fish_wrap_test`，结果为 18 项通过、同一项失败。该现象在上游已有，仍作为已知限制保留。
