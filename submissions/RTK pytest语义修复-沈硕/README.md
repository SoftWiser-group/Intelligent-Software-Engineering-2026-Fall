# RTK pytest语义修复

**选题方向** Track 2

**小组成员** 沈硕（组长）、苏易、徐梓鸣

## 项目简介

为了减少编程 Agent 读取的终端输出，RTK 会改写部分命令并压缩输出。我们发现，原来会报错的 `python -m pytest` 在被改写为 `rtk pytest` 后，有时会显示 `1 passed`。这会给 Agent 提供错误的测试反馈。

我们保留用户指定的 Python、模块入口、参数和标准输入，让 RTK 在原命令执行后复用已有的 pytest 输出过滤器。在一个公开的 C++ 扩展案例上，原命令因导入失败返回 2，旧版返回 0，修复版恢复为 2。修复目标是让 Agent 看见真实的测试结果，包括失败。

同一组 5 项进程回归测试在上游基线上通过 1 项，修复后通过 5 项。macOS 和 Linux 分别执行了 14 个配置，结论一致。这些实验验证指定场景下的执行行为，不能推算真实项目受影响的比例或 Agent 解题率的变化。

## 汇报与实验的对应关系

| 汇报页 | 核对内容 | 对应材料 |
| --- | --- | --- |
| 第 2–4 页 | 为什么同一个 Python 环境里，收集错误会变成测试通过 | [复现过程与关键输出](artifacts/README.md) |
| 第 5 页 | 保留原命令并复用 pytest 输出过滤器 | [PR #5116 的代码变更](https://github.com/rtk-ai/rtk/pull/5116/files) |
| 第 6–7 页 | 每个平台 14 个配置、84 次执行，比较测试结果和参数 | [实验配置](code/fixtures/suite.json)、[受控场景](code/demo.py)、[逐次结果](artifacts/runs.csv) |
| 第 8 页 | 5 项进程回归测试与 RTK 工作区兼容性 | [回归对照](artifacts/regression.csv)、[工作区测试](artifacts/workspace.csv) |

## 如何运行或复现实验

在 macOS 或 Linux 上准备 Git 和 Rust 1.91。以下命令在新的工作目录中执行，可以先验证修复版的 5 项回归测试。

```bash
git clone https://github.com/Shotsuke/rtk.git rtk-check
cd rtk-check
git checkout --detach bed93517a87fd98af7b83ac7c73a764f3ea38213
cargo test --locked --test python_pytest_invocation_test
```

终端应显示 `5 passed`。要复现基线、公开案例与自建对照，请按 [运行说明](code/README.md) 从本组的 `code/` 目录开始。完整实验另需 Python 3.11 和 C++20 编译器。输出的 `demo/results.json` 与 `contract/results.json` 分别记录两组实验，可按平台、配置、执行方式和观察模式对照 [逐次结果表](artifacts/runs.csv)。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/README.md) · [固定版本源码](https://github.com/Shotsuke/rtk/tree/bed93517a87fd98af7b83ac7c73a764f3ea38213)
- [开发记录与实验结果](artifacts/README.md) · [RTK 上游 PR #5116](https://github.com/rtk-ai/rtk/pull/5116)
