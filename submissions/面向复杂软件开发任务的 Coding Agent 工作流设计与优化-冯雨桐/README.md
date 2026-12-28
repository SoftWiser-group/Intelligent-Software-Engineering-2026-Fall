# 面向复杂软件开发任务的 Coding Agent 工作流设计与优化

**选题方向：Track 1 – How to use**  
**组长：冯雨桐；组员：许锦浩、周凡淇**

## 研究问题与方法

本项目研究分阶段工作流对 Coding Agent 软件开发质量的影响。A 组在单个会话中自主规划、开发和测试；B 组依次执行需求拆解、独立验收设计、两批实现、独立审查和有限返工。程序通过 DeepSeek Harness（DSH）调用模型网关，生成项目后，再使用 NL2Repo-Bench 的固定外部测试评分。

评测包含 retrying、markdownify、schedule-master、box、dbutils、more-Itertools 六题，共 1,156 项参考测试。七个模型共配置 84 次 A/B 运行，其中 80 次取得评分；Grok 的 dbutils 和 more-Itertools 两题未开始。另有 jsonlines 开发样本，用于记录工作流调试、内部验收和独立审查过程。

## 实验结果

PPT 展示 GPT-6.2 Sol、GPT-6.2 Astra 和 DeepSeek-v4.1-flash 的 18 个模型与任务配对。其中 B 胜 8 对、平 2 对、负 8 对。补充表加入 Opus 5.5 和 Qwen4-Max。

不同统计范围的结果如下：

| 统计范围 | 配对数 | A 平均通过率 | B 平均通过率 | B−A（百分点） |
| --- | ---: | ---: | ---: | ---: |
| 七模型取得 A/B 评分的配对 | 40 | 58.67% | 57.38% | −1.29 |
| PPT 三模型 | 18 | 70.17% | 71.14% | +0.96 |
| PPT 三模型中双方均正常完成 | 14 | 71.15% | 70.65% | −0.50 |

比较均值时需要说明模型范围和配对纳入条件。本实验每个模型与任务仅进行一轮 A/B 配对，结果用于描述本次运行的差异。

详细结果见[实验报告](artifacts/batch/REPORT.md)，各配对的状态见[纳入清单](artifacts/audit/pair-inclusion.csv)。

## 复现方法

### 核对统计结果

在本小组目录执行以下命令。脚本只使用 Python 标准库，从已有分数表和逐用例记录复算 PPT 结果，无需调用模型。

```sh
python3 code/summarize_results.py
```

结果写入 `artifacts/recomputed/`，可与[已保存的汇总表](artifacts/ppt/)比较。

### 重新评分

项目已保存模型生成的代码和测试输入，重新评分无需模型 API。原实验在 Apple Silicon macOS 上运行，评分环境为 Python 3.10.18，控制环境为 Python 3.12.16；评分器依赖 macOS 的 `sandbox-exec`。

在本小组目录执行以下命令，进入 `code/` 并安装依赖。首次安装需要网络。

```sh
cd code
uv venv --python 3.12.16 .venv
uv pip install --python .venv/bin/python -r pilot/sdk-requirements.txt
uv venv --python 3.10.18 .batch-env
uv pip install --python .batch-env/bin/python -r batch/requirements-mac.txt
```

随后在 `code/` 中运行以下示例，先校准 retrying 的参考实现，再对 Sol 的 A/B 代码评分：

```sh
SSE_BATCH_TASK=retrying .venv/bin/python - <<'PYCODE'
from pathlib import Path
from batch.score import score

task = 'retrying'
root = Path.cwd()
out = root.parent / 'artifacts/regraded/gpt-6.2-sol' / task
reference = score(task, root / '.batch-inputs/experiment/reference' / task, out / 'reference')
inventory = sorted(k for k, v in reference['cases'].items() if v == 'passed')
for arm in ('A', 'B'):
    source = root.parent / 'artifacts/batch/frozen/gpt-6.2-sol' / task / arm / 'workspace'
    result = score(task, source, out / arm, inventory)
    print(arm, result['passed'], '/', result['total'])
PYCODE
```

历史结果为参考实现 23/23、A 组 22/23、B 组 23/23。新评分及日志写入 `artifacts/regraded/gpt-6.2-sol/retrying/`。其他任务可通过修改任务名和模型名复评；Qwen4-Max 的 more-Itertools 使用[中断复评程序](code/batch/regrade_interrupted.py)。

本次整理已用 Python 3.9.6 / pytest 8.4.1 补充复跑 retrying，结果与上述记录一致。完整六题测试及历史依赖环境尚未重新验证。

### 重新生成项目

重新生成需要兼容的模型网关、API 密钥、模型权限和调用费用，操作见[代码说明](code/README.md)。模型通过 API 提供服务；服务版本、采样和运行状态可能影响生成结果。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [代码与运行配置](code/README.md)
- [开发记录与实验结果](artifacts/README.md)
- [来源及修改记录](artifacts/SOURCE.json)
- [材料审查与 PPT 修订清单](artifacts/audit/REVIEW.md)

## 材料说明

工作流、实验代码和历史记录基于提交 `cf2d83e456ff89d9c57c4763155991399797a8ea` 整理。本次调整了中文沙箱路径处理、六题评分映射和批量进度计算，并新增两个统计核对脚本。具体修改见来源记录。

基准题面、参考代码和测试属于第三方材料；A/B 工作区保存模型生成的被测项目。小组负责工作流设计、代码与实验组织。各类材料的归属见[来源说明](artifacts/audit/ATTRIBUTION.md)。
