# RelCheck 0.5.0 源码与实验版本

本目录包含可安装的项目源码、示例、测试及评测程序。完整历史见[独立仓库固定版本](https://github.com/Fgaoshihao/agent-relcheck/tree/373be955f858eb8a5d99e5d0b2906ef879d960e1)。安装和运行命令见[小组 README](../README.md)。

## 从哪里读起

| 目的 | 入口 |
| --- | --- |
| 安装与命令行 | [pyproject.toml](pyproject.toml)、[cli.py](relcheck/cli.py)、[Agent Skill](.agents/skills/relcheck/SKILL.md) |
| 定位片段、比较变化和选择检查 | [nodes.py](relcheck/nodes.py)、[diff.py](relcheck/diff.py)、[engine.py](relcheck/engine.py) |
| 执行脚本或提出复核问题 | [executable.py](relcheck/checks/executable.py)、[review.py](relcheck/checks/review.py) |
| 重现双语手册和报告标题示例 | [双语演示](examples/bilingual/demo.py)、[关系配置](relations.toml)、[故障注入](demo/cases.py)、[六个场景](tests/test_examples.py) |
| 核对汇报数据 | [check_results.py](check_results.py) 读取 [artifacts](../artifacts/)，检查用例计数、五关增量和累计用量。 |
| 查看实验 A 的指引 | [条件式 Skill](evaluation/file_backup/alpha/SKILL.md)、[调用提示](evaluation/file_backup/alpha/INVOCATION.md) |
| 查看实验 B 的执行和计分 | [运行器](evaluation/slop_code/pilot.py)、[离线评分](evaluation/slop_code/grade.py)、[汇总](evaluation/slop_code/report.py)、[共用环境与计量模块](evaluation/swe_milestone/) |

`evaluation/swe_milestone/` 中的四个模块供 SlopCodeBench 运行器和测试复用。两项汇报实验都来自 SlopCodeBench。`.githooks/` 仅作为项目代码保留，示例与测试无需给课程仓库安装钩子。

## 如何核对首轮实验版本

PPT 第 12–15 页对应 `database_migration_required_001`。此后项目调整过提示词和检查逻辑。我们根据封存的首轮文件生成了[版本补丁](evaluation/slop_code/first_run.patch)，从本目录的当前源码还原当时的 CLI、Skill、运行器和汇总逻辑。

可在本目录执行以下命令，在独立临时目录中查阅首轮文件。补丁只应用于临时副本。

```sh
trial_dir="$(mktemp -d)"
cp -R relcheck .agents evaluation "$trial_dir/"
(
  cd "$trial_dir" || exit 1
  git apply --check evaluation/slop_code/first_run.patch &&
  git apply evaluation/slop_code/first_run.patch
)
printf '%s\n' "$trial_dir"
```

首轮提示由临时目录中 `evaluation/swe_milestone/adapter.py` 的 `HINT` 和 `evaluation/slop_code/pilot.py` 的 `REQUIRED` 组成。普通组不附加这段指引。首轮工具及提示摘要见[首轮记录](../artifacts/database_migration/database_migration.json)的 `config.relcheck_sha256` 和 `config.treatment_prompt_sha256`。当前代码中的 `from_001` 是后续改进方案。

## 复现范围

- 提交材料可以直接重跑演示、项目测试、六种模拟场景，复算已评分结果。评测使用[固定版本公开题库](https://github.com/gabeorlanski/scb-problems/tree/9cd9ca3a51c3d3e2a99d2488a25baf73a2204451)，做题期间与评分环境分离。
- 重新生成 Agent 解答还需要独立工作区、容器镜像、隔离网络、模型访问权限和题库。数据库迁移的模型、镜像摘要、算力、超时及代码版本记录在首轮 JSON 的 `config` 中。[原实验说明](https://github.com/Fgaoshihao/agent-relcheck/blob/373be955f858eb8a5d99e5d0b2906ef879d960e1/evaluation/slop_code/database_migration.md)说明了运行条件。云端备份实验未保留可核验的具体模型版本及整轮用量。
- 随附源码按汇报范围选取，省去其他项目的实验驱动、环境缓存、原始对话和工作区快照。用于计算指标的记录均位于 [artifacts](../artifacts/)。
