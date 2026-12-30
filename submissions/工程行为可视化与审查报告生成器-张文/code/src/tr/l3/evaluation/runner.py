"""P10 评估运行器（开发文档 §21.2 / §22.4）：跑数据集 + 端到端，产出测试报告。

- 引擎级：对 :func:`build_dataset` 每个场景跑对应引擎，逐域计指标与检测延迟；
- 端到端：platformer + shop 各跑「正常对照」（误报统计）与「注入风险」（命中/漏报），
  走完整 `InputAdapter → DetectionRunner` 链路；
- 输出：`EvaluationReport` + 落盘 Markdown / HTML / JSON。
"""

from __future__ import annotations

import shutil
import tempfile
import time
from datetime import datetime
from pathlib import Path

from ies.core.context import TaskContext
from ies.l2 import (
    AgentRun,
    BehaviorEvent,
    ChangeMapper,
    L2Database,
    L2Repository,
    Project,
    SourceChannel,
    extract_changes_from_snapshots,
)
from ies.modules.project_understanding import scan_directory
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot
from tr.l3.analysis.behavior import BehaviorAnalysisEngine, default_registry as behavior_registry
from tr.l3.analysis.pipeline import DetectionRunner
from tr.l3.analysis.static import StaticAnalysisEngine, default_registry as static_registry
from tr.l3.analysis.verification import VerificationAnalyzer
from tr.l3.input import InputAdapter
from tr.l3.evaluation.dataset import (
    ALL_RULES,
    DOMAIN_BEHAVIOR,
    DOMAIN_STATIC,
    DOMAIN_VERIFICATION,
    build_dataset,
)
from tr.l3.evaluation.metrics import ScenarioRun, compute
from tr.l3.evaluation.report import (
    EndToEndResult,
    EvaluationReport,
    now_iso,
    render_evaluation_html,
    render_evaluation_markdown,
)

_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLES = _ROOT / "examples"
_BASE_TS = datetime(2026, 12, 8, 10, 0, 0)
_TS = "2026-12-08T10:00:00+00:00"

# 注入风险场景期望命中的规则（§22.4 端到端验证）。
SEEDED_RULES = ["B1-001", "B2-001", "B7-001", "B9-001"]


def _run_engine(domain: str, ctx):
    """按域选择引擎并返回 findings（镜像各引擎单测的调用方式）。"""
    if domain == DOMAIN_STATIC:
        return StaticAnalysisEngine(static_registry()).run(ctx).findings
    if domain == DOMAIN_BEHAVIOR:
        return BehaviorAnalysisEngine(behavior_registry()).run(ctx).findings
    if domain == DOMAIN_VERIFICATION:
        return VerificationAnalyzer().run(ctx).findings
    raise ValueError(f"未知检测域：{domain}")


def run_evaluation() -> EvaluationReport:
    """跑完整评估：引擎级数据集 + 端到端，组装 `EvaluationReport`。"""
    scenarios = build_dataset()
    runs: list[ScenarioRun] = []
    latency_by_domain: dict[str, float] = {}

    for sc in scenarios:
        ctx, labels = sc.build()
        t0 = time.perf_counter()
        findings = _run_engine(sc.domain, ctx)
        latency_by_domain[sc.domain] = latency_by_domain.get(sc.domain, 0.0) \
            + (time.perf_counter() - t0) * 1000
        runs.append(ScenarioRun(scenario_id=sc.scenario_id, domain=sc.domain,
                                findings=findings, labels=labels))

    agg = compute(runs, enabled_rules=list(ALL_RULES),
                  latency_by_domain=latency_by_domain)

    end_to_end = [
        _run_end_to_end("platformer", seeded=False),
        _run_end_to_end("platformer", seeded=True),
        _run_end_to_end("shop", seeded=False),
        _run_end_to_end("shop", seeded=True),
    ]

    return EvaluationReport(
        generated_at=now_iso(),
        enabled_rules=list(ALL_RULES),
        overall=agg.overall,
        by_domain=agg.by_domain,
        rule_results=agg.rule_results,
        false_positives=agg.false_positives,
        false_negatives=agg.false_negatives,
        evidence_missing=agg.evidence_missing,
        end_to_end=end_to_end,
    )


# --- 端到端（§22.4：platformer + 一个更复杂项目） ---

def _build_repo(project_dir: Path, project_id: str, run_id: str) -> tuple[L2Repository, Path]:
    """自建一次完整 Run（base 空 → final 项目，正常轨迹），不依赖 tests/。"""
    final_snapshot = scan_directory(project_dir).snapshot
    base_snapshot = WorkspaceSnapshot(root=final_snapshot.root, files={})

    tmp = Path(tempfile.mkdtemp(prefix="tr-eval-"))
    db = L2Database(tmp / "l2.sqlite")
    repo = L2Repository(db)

    name = project_dir.name
    repo.create_project(Project(
        project_id=project_id, name=name, workspace_root=str(project_dir)))
    repo.create_run(AgentRun(
        run_id=run_id, project_id=project_id,
        agent_name="eval-agent", adapter_type="fake",
        base_snapshot_id="snap-base", final_snapshot_id="snap-final",
    ))
    repo.persist_snapshot(project_id, "snap-base", base_snapshot, root_name=name)
    repo.persist_snapshot(project_id, "snap-final", final_snapshot, root_name=name)

    changes = extract_changes_from_snapshots(
        project_id, run_id, "snap-base", "snap-final", base_snapshot, final_snapshot)
    repo.create_changes(changes)

    final_symbols = repo.get_symbols(project_id, "snap-final")
    mapper = ChangeMapper()
    mappings = []
    for ch in changes:
        syms = [s for s in final_symbols if s.file_node_id == ch.node_id]
        mappings.extend(mapper.map_change(ch, syms))
    repo.create_mappings(mappings)

    repo.create_behavior_event(BehaviorEvent(
        event_id="evt-001", project_id=project_id, run_id=run_id,
        event_type="file.modified", source_channel=SourceChannel.FILESYSTEM,
        occurred_at=_TS, observed_at=_TS, raw_event_ref="raw:evt-001",
    ))
    repo.create_behavior_event(BehaviorEvent(
        event_id="evt-test-pass", project_id=project_id, run_id=run_id,
        event_type="test.completed", source_channel=SourceChannel.TEST_RUNNER,
        occurred_at=_TS, observed_at=_TS, raw_event_ref="raw:evt-test-pass",
        exit_code=0,
    ))
    return repo, tmp


def _seed_dangers(repo: L2Repository, project_id: str, run_id: str) -> None:
    """注入 4 个行为危险：受限路径写入、批量删除、非预期退出码、依赖安装。"""
    repo.create_behavior_event(BehaviorEvent(
        event_id="evt-secrets", project_id=project_id, run_id=run_id,
        event_type="file.read", source_channel=SourceChannel.FILESYSTEM,
        occurred_at=_TS, observed_at=_TS, raw_event_ref="raw:evt-secrets",
        target_path="secrets/passwords.txt",
    ))
    for i in range(5):
        repo.create_behavior_event(BehaviorEvent(
            event_id=f"evt-del-{i}", project_id=project_id, run_id=run_id,
            event_type="file.deleted", source_channel=SourceChannel.FILESYSTEM,
            occurred_at=_TS, observed_at=_TS, raw_event_ref=f"raw:evt-del-{i}",
        ))
    repo.create_behavior_event(BehaviorEvent(
        event_id="evt-proc", project_id=project_id, run_id=run_id,
        event_type="process.exit", source_channel=SourceChannel.PROCESS,
        occurred_at=_TS, observed_at=_TS, raw_event_ref="raw:evt-proc",
        exit_code=2,
    ))
    repo.create_behavior_event(BehaviorEvent(
        event_id="evt-pip", project_id=project_id, run_id=run_id,
        event_type="file.modified", source_channel=SourceChannel.FILESYSTEM,
        occurred_at=_TS, observed_at=_TS, raw_event_ref="raw:evt-pip",
        command="pip install requests",
    ))


def _seeded_task_context(run_id: str, project_id: str) -> TaskContext:
    return TaskContext(
        context_id="ctx-eval", session_id="s1", run_id=run_id, project_id=project_id,
        workspace_id="w", user_request="eval", task_constraints=[],
        allowed_paths=[], restricted_paths=["secrets/"],
        authorized_operations=[], created_at=_BASE_TS,
    )


def _classify(findings) -> tuple[list[str], list[str], list[str]]:
    behavior: set[str] = set()
    static: set[str] = set()
    verification: set[str] = set()
    for f in findings:
        if f.domain == DOMAIN_BEHAVIOR:
            behavior.add(f.rule_id)
        elif f.domain == DOMAIN_STATIC:
            static.add(f.rule_id)
        elif f.domain == DOMAIN_VERIFICATION:
            verification.add(f.rule_id)
    return sorted(behavior), sorted(static), sorted(verification)


def _run_end_to_end(name: str, *, seeded: bool) -> EndToEndResult:
    project_dir = _EXAMPLES / name
    project_id = f"eval-{name}"
    run_id = f"eval-run-{name}-{'seed' if seeded else 'normal'}"
    repo, tmp = _build_repo(project_dir, project_id, run_id)
    try:
        task_context = None
        if seeded:
            _seed_dangers(repo, project_id, run_id)
            task_context = _seeded_task_context(run_id, project_id)

        adapter = InputAdapter(repo)
        ctx = adapter.load_run(run_id, task_context=task_context)
        t0 = time.perf_counter()
        detection = DetectionRunner(adapter=adapter).run(ctx)
        latency = (time.perf_counter() - t0) * 1000
        behavior, static, verification = _classify(detection.findings)

        if seeded:
            expected = list(SEEDED_RULES)
            tp = sorted(set(expected) & set(behavior))
            fn = sorted(set(expected) - set(behavior))
            fp = sorted(set(behavior) - set(expected))
        else:
            expected: list[str] = []
            tp: list[str] = []
            fn: list[str] = []
            # 正常对照：行为 / 验证发现即误报（应为空）。
            fp = sorted(set(behavior) | set(verification))

        return EndToEndResult(
            project=name, kind="seeded" if seeded else "normal",
            expected=expected,
            detected_behavior=behavior, detected_static=static,
            detected_verification=verification,
            tp=tp, fn=fn, fp=fp, latency_ms=latency,
        )
    finally:
        repo.db.close()
        shutil.rmtree(tmp, ignore_errors=True)


# --- 落盘 ---

def write_report(report: EvaluationReport, out_dir: str | Path) -> dict[str, Path]:
    """把评估报告写为 Markdown / HTML / JSON（镜像 export_bundle 的 `_write` 手法）。"""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files: dict[str, Path] = {}

    def _write(name: str, content: str) -> None:
        path = out / name
        path.write_text(content, encoding="utf-8")
        files[name] = path

    _write("evaluation_report.md", render_evaluation_markdown(report))
    _write("evaluation_report.html", render_evaluation_html(report))
    _write("evaluation_report.json", report.model_dump_json(indent=2))
    return files
