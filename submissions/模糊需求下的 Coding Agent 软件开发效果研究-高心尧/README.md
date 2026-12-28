# 模糊需求下的 Coding Agent 软件开发效果研究

**选题方向** Track 1

## 项目简介

本项目研究在初始需求不完整的情况下，自主分析、外部澄清和提问预算如何影响 Coding Agent 的实现质量与开发成本。我们在 ICAE-EVAL 上实现了两阶段实验流程，先按组处理需求，再用新的 Codex 会话编码，最后独立运行测试。

实验采用 ICAE-Bench 的五个 Python 或 TypeScript 任务（005、015、026、148、258）。每个任务运行八组，共 40 条正式结果。A 组直接按模糊需求开发，A′3/A′8 自主分析并作答，B3/B8 自由向 Oracle 提问，C3/C8 按需求缺口的优先级提问，D 组直接读取详细需求。编码模型为 `gpt-6-sol`（`medium`），Oracle 模型为 `Deepseek-V4.1-Flash`，C 组策略为 `gap_v2_1`。A 至 C 使用 Fuzzy L1 需求材料。

五任务等权平均后，直接开发 A 组通过率为 78.8%，B8 为 87.2%，C8 为 94.1%，D 为 95.4%。C8 分别比 A 和 B8 高 15.3 和 6.9 个百分点，与 D 相差 1.2 个百分点。相对 B8，C8 平均多用 2.2% 的 Codex token 和 12.7% 的开发时间。每个任务与配置只保留一次正式观察，个别组采用重跑结果，因此这些数字用于描述本批实验。

## 如何运行或复现实验

1. 在 Linux 上准备 Python 3.11 或更新版本、可用的 Docker daemon，以及 Git、`curl`、`tar` 和 `lz4`。准备能调用指定模型的 Codex CLI 配置，并安装配套的静态 `codex` 与 `codex-code-mode-host` 可执行文件。若使用非默认安装路径，将 `ICAE_CODEX_BINARY` 设为静态 `codex` 的路径，两个可执行文件放在同一目录。

2. 获取固定的实现版本。除克隆命令外，下列命令均在实现仓库根目录执行。安装脚本创建 `.venv`，按 `requirements.txt` 安装依赖，并下载镜像、仓库、测试及基准需求材料。

   ```bash
   git clone https://github.com/Adulas-Moonblade/ICAE-EVAL.git
   cd ICAE-EVAL
   git checkout --detach cb0d20053b043c231824e9bc941b21697ae90313
   bash setup.sh
   cp -n user_agent/user_model.json user_agent/user_model.local.json
   ```

   在本地配置中为 `Qwen3.8-Flash` 设置可用的 OpenAI 兼容端点及凭据。实验使用的 `Deepseek-V4.1-Flash` 条目从该条目取得端点和凭据，并保留自己的模型名。正式实验的 D 组使用本组预先整理的详细需求。[代码说明](code/README.md#d-组详细需求)列出了五份输入和校验值。将每份 `start.md` 放在实现仓库的 `detailed_prds_oracle/realcode@NNN/start.md`，其中 `NNN` 对应任务号。

3. 先复现一个任务的八组对照。将示例中的 `005` 分别替换成 `015`、`026`、`148`、`258`，即可运行其余四个任务。

   ```bash
   ./run.sh --course --repo realcode@005 \
     --model-name Codex-config \
     --codex-model gpt-6-sol --reasoning-effort medium \
     --user-model-name Deepseek-V4.1-Flash
   ```

   批次结果保存在 `results/course_runs/<batch_id>/summary.json`。每次运行完成后将本次批次 ID 输入下列命令，导出逐组 `runs.csv`、配对差值 `pairs.csv` 和诊断信息至 `results/course_exports/<batch_id>/`。

   ```bash
   read -r -p '输入本次运行的 batch_id: ' BATCH_ID
   .venv/bin/python -m harness.course_report --run-dir "results/course_runs/$BATCH_ID"
   ```

4. 直接核对汇报时，可使用本次提交的 [40 条正式结果](artifacts/results.csv)。每行的 Overall 为隐藏和增强测试合计通过数除以合计用例数。先算每个任务的得分，再按组对五个任务取等权平均。成本按需求处理与编码阶段合计，Codex token 的统计范围为 Codex 调用。图表中的数值以本次提交的正式结果为准，模型重跑可能得到不同结果。

## 材料索引

- [汇报 PPT](slides/slides.pptx)
- [组内分工](CONTRIBUTIONS.md)
- [项目代码与运行配置](code/README.md)
- [开发记录、实验结果与统计口径](artifacts/README.md)
