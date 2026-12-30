# 增量测试选择：降低 Coding Agent 的验证成本

**选题方向**：Track 2（How to build）

## 项目简介

Coding Agent 每改一次代码，通常都要重跑整套测试，既等待又产生大量与本次改动无关的输出。本项目在 DeepSeek Harness（DSH）中实现了一个验证插件 `dsh-verify-cost`：它用本次 `git diff` 的改动行查询覆盖率映射，选出需要执行的测试，再补入同模块测试作为安全网；没有可用映射或交集为空时回退全量。插件返回的不只是通过/失败，还包括选中数、总测试数、验证字节与耗时，并将每次验证写入 `.verify/ledger.jsonl`。

我们在自建受控基准 `faultlib`（8 个注入缺陷、634 项可见测试）上做了 120 次 headless 会话：

- 离线选测：`selected` 在 8/8 个任务上选齐失败测试，`naive` 文件名基线为 6/8；
- 在线会话：120/120 通过独立验收与可见回归；
- 验证开销：输出字节均值 740 → 98.6 B（−86.7%），验证耗时均值 2890.7 → 136.5 ms（−95.3%）；
- 整段会话：端到端墙钟均值 10.75 → 7.97 s（−25.9%），token 中位数 9232 → 9229（−0.03%，基本不变）。

结论：增量选测可靠地减少了**等待**，不是减少了 token 账单。当前基准由 8 个受控缺陷任务组成，真实仓库外部有效性有限；Flask 两例目前只做了离线召回检查。

## 目录结构

```text
.
├── README.md
├── CONTRIBUTIONS.md
├── slides/
│   └── slides.pptx
├── code/
│   ├── plugin/              DSH 插件 dsh-verify-cost
│   ├── bench/               faultlib 基准与覆盖率映射
│   ├── eval/                离线选测、120 次在线实验与统计
│   └── work/flask-recall/   Flask 两例的离线召回检查
└── artifacts/
    ├── README.md
    ├── docs/                选题调研与候选选题
    └── results/             五个阶段的原始实验数据
```

## 如何运行或复现实验

1. **环境**：Python 3.9+、pytest、coverage；最终实验使用本机 macOS 上的 DSH headless（路径为 `/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh`）和 DeepSeek V4 Flash，单会话超时 600 s。依赖见 [code/requirements.txt](code/requirements.txt)。
2. **安装**（在 `code/` 目录下）：

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

3. **重建基准**（当前 `bench/work/` 是生成后的任务快照且不含 `.git`；重跑实验前先生成带 git 的任务仓库）：

   ```bash
   .venv/bin/python bench/make_bench.py
   ```

4. **离线指标**（不需要 Agent）：

   ```bash
   .venv/bin/python eval/selection_quality.py
   ```

5. **120 次在线会话**（可选，需要本机 DSH CLI、`DEEPSEEK_API_KEY`，并把插件安装到 `code/.dsh-home` 对应的 headless profile；安装说明见 [code/plugin/README.md](code/plugin/README.md)）：

   ```bash
   .venv/bin/python eval/run_experiment.py \
     --rounds 5 --tasks t1,t2,t3,t4,t5,t6,t7,t8 \
     --modes full,selected,naive --tag rerun
   ```

6. **汇总结果**（在 `code/` 目录下；`analyze.py` 接受结果目录或 `rows.json`）：

   ```bash
   .venv/bin/python eval/analyze.py ../artifacts/results/05-最终实验-120次
   ```

7. **查看结果**：不用重跑，直接打开 [artifacts/results/05-最终实验-120次/summary.json](artifacts/results/05-最终实验-120次/summary.json)、`rows.json` 和 `raw/`。

### 结果口径

- “验收通过”按 `hiddenPass && visiblePass` 统计：隐藏验收与可见回归都通过才算 120/120 中的一次通过。
- “离线召回”按任务级统计：先在该任务的缺陷版上全量跑出真实失败用例，再检查 `selected` / `naive` 是否选中它们；`full` 仅作基线。
- 字节和验证耗时取每次会话的 `verifyLedger` 值；墙钟是 headless 会话从启动到退出的时间；token 取整段会话累计值。`full` 与 `selected` 的对比按同任务同轮配对，报告均值时使用全部 40 次会话。
- 自建基准的边界和 Flask 检查的局限见 [artifacts/README.md](artifacts/README.md)。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [代码与运行配置](code/README.md)
- [产物说明](artifacts/README.md)
- [结果数据](artifacts/results/)（`05-最终实验-120次` 为主数据）
- [选题调研](artifacts/docs/01-选题调研.md)
- [候选选题](artifacts/docs/02-候选选题.md)
