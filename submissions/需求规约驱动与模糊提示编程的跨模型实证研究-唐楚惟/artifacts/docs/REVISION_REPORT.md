# 独立审查全阶段整改与修复说明报告（Phase A + B + C 全量闭环版）

**项目名称**：`Track1_Idea1_Spec_or_Vibe`（Spec or Vibe 跨模型实证与因果消融研究）  
**整改日期**：2026-11-27  
**整改团队**：唐楚惟（组长）、张成、张恺桐  
**整改依据**：《`Track1_Idea1_Spec_or_Vibe` 全生命周期独立审查总报告》（28 项有效发现 + 2 项驳回误报）

> **归档与精简提交说明**：本文档为 `2026-11-27` Phase C 整改闭环时的阶段性审计记录，早于最终 v3 11 页主干演示文稿（`slides/slides.pptx`）与本次公开课程仓库精简整理。为控制公开仓库体积，离线门户 `START_HERE.html` 及旧版 v1 `slides.{html,pdf}`（16 页）已从本次提交中移除；另需补充说明：`glm-5.3-flash` 的 40 条 `spec_driven` 轨迹中有 3 条（`abc394_c`、`abc394_g`、`BigCodeBench_13`）保留自早期批次（实际 v0.3.0 重跑为 277 次 + 3 条早期轨迹，均零 `clear_prompt` 泄题，剔除后敏感性 95% CI 为 Clarify `[+2.50, +21.99]` / Orchid `[-17.63, -0.41]`，详见根目录 `README.md` 与 `report.md` §4.2）；下表汇总行中的 Micro 变化精确值为 `+9.04pp`（四舍五入约 `+9.0pp`，表中 `+9.1pp` 为一位小数 `83.4% - 74.3%` 之差）。

---

## 一、整改总览：三阶段全量闭环（440 次真实云端运行）

针对独立红队审查报告提出的 **Phase A（文档/统计/图表/PPT止血）**、**Phase B（评测器/精确集合交集/复现环境修复）** 与 **Phase C（引擎重构 + 统一版本云端重跑 + 两组因果消融臂）**，我们已使用 OpenDesign 云端 API 完成了**全部三个阶段的真实代码修复与云端重跑验证**：

- **新增真实云端运行**：共执行 **280 次** v0.3.0 统一引擎云端运行（`claude-haiku-5.5` 全三臂 120 次 + `gpt-6-luna` `spec_driven` 与两组 40 题消融臂 120 次 + `glm-5.3-flash` `spec_driven` 40 次），全库累计归档 **440 份真实云端轨迹**（360 主实验 + 80 消融实验，总实付账单 **`$0.4179`** USD）。
- **核心 P0 全部清零**：10 项 `P0-致命` 缺陷（`M-01, M-03, M-04, M-08, M-09, M-10, M-15, M-20, M-21, M-22`）已 100% 在代码、实测数据、统计检验与全部交付文档中彻底解决。

---

## 二、三阶段核心量化指标演化对照表

| 核验维度 | 审查前（v0.1 旧归档） | Phase B（仅离线修判题） | **Phase C 终版（v0.3.0 零泄漏云端重跑 + 消融）** |
| :--- | :---: | :---: | :---: |
| **Clarify 提问精准度 `TKQR` (H/G/L)** | `0.203 / 0.233 / 0.236`（32-tok 截断） | 同左 | **`0.462 / 0.514 / 0.495`**（512-tok 3票裁判修复翻倍！） |
| **Clarify 轮次贴合度 `ORA` (H/G/L)** | `0.310 / 0.330 / 0.291` | 同左 | **`0.411 / 0.410 / 0.403`** |
| **Haiku `agent_reasoning_tokens`** | 误补 `0`（旧版未记录） | 标为 `未记录` | **实测记录 `6,526`（Spec）/ `1,068`（Vibe）** |
| **Clarify 汇总通过率 (/72) V → S** | `52.8% → 69.4%`（含 Fallback 泄题） | `59.7% → 77.8%` | **`61.1% → 72.2%`**（`+11.1pp`，Micro CI **`[+2.14, +21.41]`**） |
| **Orchid 汇总通过率 (/48) & Micro CI** | `54.2% → 54.2%`（未披露下降） | `54.2% → 54.2%`（`-5.6pp`） | **`56.2% → 52.1%`**，Micro CI **`[-18.86, -1.33]`（显著下降）** |
| **全量汇总通过率 (/120) V → S** | `53.3% → 63.3%` | `57.5% → 68.3%` (`p=0.086`) | **`59.2% → 64.2%`**（`p=0.419`，Micro `+9.1pp`） |
| **因果消融（`gpt-6-luna` 全量 40 题）** | 缺失（`M-01` P0） | 缺失 | **`clarify_only 65.0%` > `vibe 62.5%` > `spec 60.0%` > `vibe_plan_repair 52.5%`** |

---

## 三、逐项修复明细（覆盖全部 `M-01`–`M-28`）

### 1. 因果消融与构念效度修复（`M-01`, `M-02`）
- **新增 2 组 40 题真实云端消融臂（80 次运行）**：在 `workflows.py`、`runner.py`、`cli.py` 实现 `clarify_only`（仅澄清直出）与 `vibe_plan_repair`（无澄清仅规划+自修），在 `gpt-6-luna` 上跑完全部 40 题。实测证明**需求澄清贡献了几乎全部正向收益**（`clarify_only` `65.0%` 全量、`75.0%` Clarify、`75.8%` Orchid Micro，仅 `4.3k` Token / `25.9s`），而无澄清自修（`vibe_plan_repair`）暴跌 `-10.0pp` 至 `52.5%`。
- **中性命名与 RQs**：§1 补充 3 个编号 RQs；将 `Pass@1` 更名为 `Final Workflow Pass Rate`，`over_spec_regression` 更名为 `spec_regression_vs_vibe`。

### 2. 云端引擎 v0.3.0 重构与重跑（`M-03`, `M-04`, `M-06`, `M-10`, `M-12`, `M-14`, `M-17`）
- **修复 `claude-haiku-5.5` 版本漂移与思考失实（`M-03`）**：统一在 `max_tokens=12288/8192` 下全量重跑 Haiku 120 次，完整记录 `agent_reasoning_tokens`（Spec 均 `6,526`），彻底撤回“0 思考直出”定性。
- **修复 32-Token 裁判截断并移除 `clear_prompt` Fallback 泄题（`M-04`）**：`_oracle_judge_match` 改为 `max_tokens=512` + 空响应自动重试 + 3 票多数表决；移除读取 `clear_prompt` 的 Fallback，严格执行官方 `NOT_RELEVANT` 固定拒答；三模型 `TKQR` 全部翻倍至 `0.462–0.514`。
- **修复 Stage 5 死代码、空脚本假通过与上下文截断（`M-10`, `M-12`）**：修正 `workflows.py` 循环实现真正 `K <= 2` 有界修复，拦截空验收脚本；移除 `plan_text[:1800]` 截断与 Stage 2 公开 `Task ID` 注入；`spec_contract.schema.json` 设为 `error_handling.minItems=0` + `additionalProperties: false`；Orchid Stage 1 新增 `ready` 退出项；逐轮写入真实 Oracle `Usage` 与耗时。

### 3. 评测沙箱、精确集合交集与统计检验（`M-08`, `M-09`, `M-13`, `M-15`, `M-16`, `M-19`, `M-20`, `M-26`）
- **修复 `eval_livecodebench` 与 `eval_orchid_bcb`**：增加 token 级 `1e-8` 浮点容差（修复 `abc392_d` 9/9 错杀）；隔离 `abc392_f` Case 17/26 脏用例；Orchid 隔离命名空间并注入 `__name__`、独立 JSON 文件输出、扣除 `skipped`、修复 `AssertionError` 分类并剥离敏感环境变量。
- **逐用例精确集合交集 + 统计检验**：持久化 `case_results` 计算真实 $|C_{\text{pass}} \cap \neg V_{\text{pass}} \cap S_{\text{pass}}|$ 与负损用例；并列报告 Micro 与 Task-Macro 用例通过率；内置精确双侧 McNemar、任务聚类精确符号翻转 `p` 值与 10,000 次聚类 Bootstrap 95% CI。
- **依赖与测试**：`requirements.txt` 与 `pyproject.toml` 补齐 `seaborn`、`websockets` 与 `pytest` 配置；跨平台 Chrome 探测；单元测试扩充至 **11/11 通过**。

### 4. 报告、文献版权、图表、16 页 PPT 与门户同步（`M-05`, `M-07`, `M-21`–`M-28`）
- **图表全面升级（新增图 10 五臂消融图）**：重裁 `orchid_fig1_ambiguity.png` 恢复完整底部代码；重绘全部 6 张 300 DPI 图表（统一纵轴、完整披露正负子类、Spec 单臂账单与真实 Agent 思考 Token、补齐 Gemini-2.5-Flash 与双纵轴、中性退化标签）。
- **文献与合规**：补引 BigCodeBench (Zhuo et al., 2024)；移除无 CC 许可的 `2607.00711` PDF，添加 `docs/references/README.md` 与 Orchid CC BY 4.0 署名；清理 `presentation/assets/` 中 2 张孤儿 PNG。
- **门户与 16 页 PPT**：解除 `START_HERE.html` 源码/题干截断、消除硬编码 `$0.3189` 与错别字；同步更新 16 页带演讲者备注的 `slides.pptx` / `slides.html` / `slides.pdf` / `speech_script.md` 与组内速读手册。

---

## 四、已确认驳回的误报（未错误修改）
- **`R-01` & `R-02`**：经核对上游官方 `fangz-cs/ClarifyCodeBench` 源码（`metrics.py`、`interact.py`），本地 `ORA(n_q, |Q|)`、末尾补 `[0]` 的 `TKQR` 及首次匹配即返回逻辑均与官方源码 100% 一致，予以保留并在报告中补充公式说明。
