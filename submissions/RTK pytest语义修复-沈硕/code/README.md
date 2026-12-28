# 代码与复现

- [RTK 修复版源码与历史](https://github.com/Shotsuke/rtk/tree/bed93517a87fd98af7b83ac7c73a764f3ea38213) · [配对上游基线](https://github.com/rtk-ai/rtk/tree/6c94fc51026937ff880a5b5a0eadd4b6de71bdf1) · [5 项进程测试](https://github.com/Shotsuke/rtk/blob/bed93517a87fd98af7b83ac7c73a764f3ea38213/tests/python_pytest_invocation_test.rs)
- 本目录提供独立于 RTK 的课程实验脚本。下列步骤在 macOS 或 Linux 的同一个 Bash 终端中执行，从本组 `code/` 目录开始。请在干净的副本中操作，以免把下载的项目和构建产物带入课程提交。
- 实验使用 Git、Rust 1.91、Python 3.11.15、pytest 8.4.1 和 C++20 编译器。Python 包版本见 [依赖清单](requirements-validation.txt)，RTK 使用固定提交的 Cargo.lock。首次下载源码、构建和安装依赖需要网络。运行实验无需模型 API、Docker 或全局安装 RTK。

## 1. 比较同一组进程回归测试

```bash
work=$(mktemp -d)
echo "$work"
git clone https://github.com/Shotsuke/rtk.git "$work/fix"
git -C "$work/fix" checkout --detach bed93517a87fd98af7b83ac7c73a764f3ea38213
git -C "$work/fix" worktree add --detach "$work/base" 6c94fc51026937ff880a5b5a0eadd4b6de71bdf1
cp "$work/fix/tests/python_pytest_invocation_test.rs" "$work/base/tests/"
(cd "$work/fix" && cargo test --locked --target-dir target --test python_pytest_invocation_test)
(cd "$work/base" && cargo test --locked --target-dir target --test python_pytest_invocation_test)
```

修复版预期 5 项全过。基线只额外放入同一个测试文件，保持生产代码不变。最后一条命令预期报告 1 项通过、4 项失败，Cargo 返回非零。请核对 [测试名与结论](../artifacts/regression.csv)，编译报错不能算复现。继续执行下一节。

## 2. 准备两版程序、公开样例和 Python 环境

```bash
(cd "$work/base" && cargo build --locked --target-dir target)
(cd "$work/fix" && cargo build --locked --target-dir target)
git clone https://github.com/moi15moi/Coverage-bug-report.git fixtures/coverage-bug-report
git -C fixtures/coverage-bug-report checkout --detach 2df897bbeb4b4224a9233641378f3d783989f548
git clone https://github.com/mahmoud/boltons.git fixtures/boltons
git -C fixtures/boltons checkout --detach d31d821d56c8f7756af9c30a864077f2e5855321
python3.11 -m venv "$work/venv"
py="$work/venv/bin/python"
"$py" -m pip install -r requirements-validation.txt ./fixtures/coverage-bug-report
```

- [Coverage-bug-report](https://github.com/moi15moi/Coverage-bug-report/tree/2df897bbeb4b4224a9233641378f3d783989f548) 来自 [pytest 讨论 #13572](https://github.com/pytest-dev/pytest/discussions/13572)。原作者提供 C++ 扩展案例，RTK 对照由本组添加。采用普通安装，使用可编辑安装会改变导入条件。构建依赖由该项目的 pyproject.toml 指定。
- [boltons](https://github.com/mahmoud/boltons/tree/d31d821d56c8f7756af9c30a864077f2e5855321) 选取 `tests/test_cacheutils.py` 的 33 个测试，比较默认环境和显式设置 PYTHONPATH 两种情况。
- [实验清单](fixtures/suite.json) 含上述两个项目的 4 个配置和 [自建控制样例](contract/fixtures/basic/test_contract_fixture.py) 的 3 个配置。另有 7 个独立的受控场景由 [demo.py](demo.py) 生成。

## 3. 运行 14 个配置并校验

```bash
"$py" verify.py --python "$py" \
  --baseline "$work/base/target/debug/rtk" \
  --candidate "$work/fix/target/debug/rtk" \
  --output "$work/results"
cat "$work/results/demo-audit.log"
cat "$work/results/contract-audit.log"
cat "$work/results/baseline-negative-control.log"
```

[verify.py](verify.py) 依次运行两组实验、校验记录、确认旧版仍能触发差异并执行 17 项校验工具测试。实验只在专用虚拟环境中临时放置 [观察器](contract/observer.py)。重跑请更换输出目录。

预期 `patched_strict_matches` 为 7，修复版 `passed` 为 7。旧版检查的 `outcome_matches` 为 6，`argv_matches` 为 0，故该步返回 1，整体验证仍成功。详细结果位于 `$work/results/{demo,contract}/results.json`，每次执行的输出保存在各自的 `runs/` 下。[读表说明](../artifacts/README.md) 给出比较方法。

## 4. 可选的 RTK 兼容性检查

在修复版工作树内执行。完整测试还会调用 Git 和 fish 等本机工具。下列命令允许 Cargo 首次联网获取依赖，原实验在完成下载后加了 `--offline`。

```bash
(cd "$work/fix" && cargo test --locked --all --no-fail-fast)
(cd "$work/fix" && cargo test --locked --all -- --ignored)
(cd "$work/fix" && cargo test --locked --no-default-features --no-fail-fast)
(cd "$work/base" && cargo test --locked --no-default-features --test fish_wrap_test)
```

历史 Linux 非默认特性套件有 1 项 fish 失败，详见 [兼容性记录](../artifacts/README.md)。不同平台和工具版本的可运行测试数量可能不同。
