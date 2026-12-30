"""P10 评估指标计算（开发文档 §21.2）。

匹配以 rule 为粒度：对每个场景，``expected_pos`` = 正标签规则集合，
``expected_neg`` = 负标签规则集合，``detected`` = 检测命中的规则集合。

- TP = |expected_pos ∩ detected|；FN = |expected_pos − detected|；
- FP = |detected − expected_pos|（意外触发，含「负例规则被误报」）；
- TN = |expected_neg − detected|（本不该触发、也确实未触发）。

派生指标（§21.2）：

- Precision / Recall / F1；
- FPR = FP / (FP + TN)；
- 定位准确率 = 带 target 的 TP 中 ``finding`` 定位命中 target 的比例；
- 证据完整率 = 带非空 ``evidence_refs`` 的发现占比（并显式记录证据缺失明细）；
- 规则覆盖率 = 有正例的启用规则占比；
- 检测延迟 = 引擎运行墙钟时间（由运行器测量后传入）。
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict

from tr.l3.evaluation.dataset import RULES_BY_DOMAIN, SampleLabel
from tr.l3.models.finding import Finding


class MetricSet(BaseModel):
    """一组评估指标（§21.2）。浮点为 0 时表示分母为 0（无样本）。"""

    model_config = ConfigDict(extra="forbid")

    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0

    precision: float = 0.0
    recall: float = 0.0
    f1: float = 0.0
    fpr: float = 0.0

    localization_accuracy: float | None = None   # 无 target 样本时为 None
    evidence_completeness: float | None = None    # 无发现时为 None
    rule_coverage: float = 0.0
    latency_ms: float = 0.0


class DetailRow(BaseModel):
    """一条 FP / FN / 证据缺失明细（§22.4「记录误报、漏报、证据缺失」）。"""

    model_config = ConfigDict(extra="forbid")

    kind: str            # "FP" | "FN" | "EVIDENCE_MISSING"
    scenario_id: str
    domain: str
    rule_id: str
    target: str | None = None
    finding_id: str | None = None


class RuleResult(BaseModel):
    """单条规则的逐规则得分。"""

    model_config = ConfigDict(extra="forbid")

    rule_id: str
    domain: str
    has_positive: bool = False
    has_negative: bool = False
    tp: int = 0
    fp: int = 0
    fn: int = 0
    # 定位是否命中（有 target 时为 True/False，无 target 时为 None）。
    localized: bool | None = None
    evidence_missing: int = 0


@dataclass
class ScenarioRun:
    """一次场景运行的原始结果（运行器产出）。"""

    scenario_id: str
    domain: str
    findings: list[Finding]
    labels: list[SampleLabel]


@dataclass
class Aggregates:
    """聚合后的指标（供报告组装）。"""

    overall: MetricSet
    by_domain: dict[str, MetricSet]
    rule_results: list[RuleResult]
    false_positives: list[DetailRow]
    false_negatives: list[DetailRow]
    evidence_missing: list[DetailRow]


@dataclass
class _Acc:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0
    loc_ok: int = 0
    loc_total: int = 0
    ev_ok: int = 0
    ev_total: int = 0


def _div(n: float, d: float) -> float:
    return n / d if d else 0.0


def _f1(p: float, r: float) -> float:
    return 2 * p * r / (p + r) if (p + r) else 0.0


def _target_matches(f: Finding, target: str) -> bool:
    return f.file_path == target or f.symbol_id == target or f.event_id == target


def _to_metric(acc: _Acc, *, rule_coverage: float, latency_ms: float) -> MetricSet:
    precision = _div(acc.tp, acc.tp + acc.fp)
    recall = _div(acc.tp, acc.tp + acc.fn)
    return MetricSet(
        tp=acc.tp, fp=acc.fp, fn=acc.fn, tn=acc.tn,
        precision=precision, recall=recall, f1=_f1(precision, recall),
        fpr=_div(acc.fp, acc.fp + acc.tn),
        localization_accuracy=_div(acc.loc_ok, acc.loc_total) if acc.loc_total else None,
        evidence_completeness=_div(acc.ev_ok, acc.ev_total) if acc.ev_total else None,
        rule_coverage=rule_coverage, latency_ms=latency_ms,
    )


def compute(
    runs: list[ScenarioRun],
    *,
    enabled_rules: list[str],
    latency_ms: float = 0.0,
    latency_by_domain: dict[str, float] | None = None,
) -> Aggregates:
    """按 rule 粒度匹配并聚合全部指标（可复现：纯确定性计算）。"""
    enabled = list(enabled_rules)
    overall = _Acc()
    by_domain: dict[str, _Acc] = defaultdict(_Acc)

    rule_acc: dict[str, dict] = {
        r: {"tp": 0, "fp": 0, "fn": 0, "loc_ok": 0, "loc_total": 0,
            "ev_missing": 0, "has_pos": False, "has_neg": False}
        for r in enabled
    }

    false_positives: list[DetailRow] = []
    false_negatives: list[DetailRow] = []
    evidence_missing: list[DetailRow] = []

    for run in runs:
        acc = by_domain[run.domain]
        detected_by_rule: dict[str, list[Finding]] = {}
        for f in run.findings:
            detected_by_rule.setdefault(f.rule_id, []).append(f)
        detected = set(detected_by_rule)

        expected_pos = {l.rule_id for l in run.labels if l.positive}
        expected_neg = {l.rule_id for l in run.labels if not l.positive}

        # 正/负例覆盖标记。
        for l in run.labels:
            ra = rule_acc.get(l.rule_id)
            if ra is None:
                continue
            if l.positive:
                ra["has_pos"] = True
            else:
                ra["has_neg"] = True

        # TP / FN。
        for rid in expected_pos:
            if rid in detected:
                overall.tp += 1
                acc.tp += 1
                rule_acc[rid]["tp"] += 1
            else:
                overall.fn += 1
                acc.fn += 1
                rule_acc[rid]["fn"] += 1
                false_negatives.append(DetailRow(
                    kind="FN", scenario_id=run.scenario_id, domain=run.domain, rule_id=rid))

        # FP（意外触发，含负例规则被误报）。
        for rid in sorted(detected - expected_pos):
            overall.fp += 1
            acc.fp += 1
            ra = rule_acc.get(rid)
            if ra is not None:
                ra["fp"] += 1
            for f in detected_by_rule[rid]:
                false_positives.append(DetailRow(
                    kind="FP", scenario_id=run.scenario_id, domain=run.domain,
                    rule_id=rid, finding_id=f.finding_id))

        # TN（负例未触发）。
        tn = len(expected_neg - detected)
        overall.tn += tn
        acc.tn += tn

        # 定位准确率：带 target 的 TP。
        targets = {l.rule_id: l.target for l in run.labels if l.positive and l.target}
        for rid, target in targets.items():
            if rid not in detected:
                continue
            overall.loc_total += 1
            acc.loc_total += 1
            rule_acc[rid]["loc_total"] += 1
            if any(_target_matches(f, target) for f in detected_by_rule[rid]):
                overall.loc_ok += 1
                acc.loc_ok += 1
                rule_acc[rid]["loc_ok"] += 1

        # 证据完整率 + 证据缺失明细。
        for f in run.findings:
            overall.ev_total += 1
            acc.ev_total += 1
            if f.evidence_refs:
                overall.ev_ok += 1
                acc.ev_ok += 1
            else:
                evidence_missing.append(DetailRow(
                    kind="EVIDENCE_MISSING", scenario_id=run.scenario_id,
                    domain=run.domain, rule_id=f.rule_id, finding_id=f.finding_id))
                ra = rule_acc.get(f.rule_id)
                if ra is not None:
                    ra["ev_missing"] += 1

    # 规则覆盖率（全局 + 各域）。
    def _coverage(rule_ids) -> float:
        if not rule_ids:
            return 0.0
        return _div(sum(1 for r in rule_ids if rule_acc.get(r, {}).get("has_pos")), len(rule_ids))

    latency_by_domain = latency_by_domain or {}
    total_latency = latency_ms or sum(latency_by_domain.values())

    overall_metric = _to_metric(overall, rule_coverage=_coverage(enabled), latency_ms=total_latency)

    domain_metrics: dict[str, MetricSet] = {}
    for domain, acc in by_domain.items():
        domain_metrics[domain] = _to_metric(
            acc,
            rule_coverage=_coverage(RULES_BY_DOMAIN.get(domain, ())),
            latency_ms=latency_by_domain.get(domain, 0.0),
        )

    rule_results: list[RuleResult] = []
    for rid in enabled:
        ra = rule_acc[rid]
        domain = next(d for d, rules in RULES_BY_DOMAIN.items() if rid in rules)
        rule_results.append(RuleResult(
            rule_id=rid, domain=domain,
            has_positive=ra["has_pos"], has_negative=ra["has_neg"],
            tp=ra["tp"], fp=ra["fp"], fn=ra["fn"],
            localized=(ra["loc_ok"] == ra["loc_total"]) if ra["loc_total"] else None,
            evidence_missing=ra["ev_missing"],
        ))

    return Aggregates(
        overall=overall_metric,
        by_domain=domain_metrics,
        rule_results=rule_results,
        false_positives=false_positives,
        false_negatives=false_negatives,
        evidence_missing=evidence_missing,
    )
