"""P10 数据集与端到端实验（开发文档 §21 / §22.4）。

四部分职责：

- :mod:`dataset`：带标签数据集（20 条规则各 1 正例 + 每域 1 干净负例）；
- :mod:`metrics`：指标计算（Precision / Recall / F1 / FPR / 定位 / 证据 / 覆盖率 / 延迟）；
- :mod:`report`：评估报告数据模型与 Markdown / HTML 渲染；
- :mod:`runner`：:func:`run_evaluation` 端到端编排 + 落盘。

入口：``run_evaluation() -> EvaluationReport``，``write_report(report, out_dir)``。
"""

from __future__ import annotations

from tr.l3.evaluation.dataset import (
    ALL_RULES,
    BEHAVIOR_RULES,
    DOMAIN_BEHAVIOR,
    DOMAIN_STATIC,
    DOMAIN_VERIFICATION,
    RULES_BY_DOMAIN,
    RULE_TITLES,
    STATIC_RULES,
    VERIFICATION_RULES,
    LabeledScenario,
    SampleLabel,
    build_dataset,
)
from tr.l3.evaluation.metrics import (
    Aggregates,
    DetailRow,
    MetricSet,
    RuleResult,
    ScenarioRun,
    compute,
)
from tr.l3.evaluation.report import (
    EndToEndResult,
    EvaluationReport,
    now_iso,
    render_evaluation_html,
    render_evaluation_markdown,
)
from tr.l3.evaluation.runner import SEEDED_RULES, run_evaluation, write_report

__all__ = [
    "ALL_RULES",
    "BEHAVIOR_RULES",
    "DOMAIN_BEHAVIOR",
    "DOMAIN_STATIC",
    "DOMAIN_VERIFICATION",
    "RULES_BY_DOMAIN",
    "RULE_TITLES",
    "STATIC_RULES",
    "VERIFICATION_RULES",
    "SampleLabel",
    "LabeledScenario",
    "build_dataset",
    "MetricSet",
    "DetailRow",
    "RuleResult",
    "ScenarioRun",
    "Aggregates",
    "compute",
    "EndToEndResult",
    "EvaluationReport",
    "now_iso",
    "render_evaluation_markdown",
    "render_evaluation_html",
    "SEEDED_RULES",
    "run_evaluation",
    "write_report",
]
