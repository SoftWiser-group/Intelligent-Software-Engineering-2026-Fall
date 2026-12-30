"""RiskAnalyzer：把 L2 事实（修改 / 行为事件）映射为风险判断（``risk_records``）。

依据 §5.8.7 写入流程，Risk Analyzer 在 ChangeMapper 之后运行，把「修改事实 +
行为事实」转成风险结论。V1 只做**确定性规则**（``detection_method=RULE``）；
LLM 语义判断（如「删除方法是否遗留关联数据」）留作后续能力。

规则只负责「检测」，产出带证据锚点的 :class:`RiskRecord`（``evidence_refs`` 指向
触发规则的 change / event，可经 ``change_records.diff_ref`` / ``behavior_events.
raw_event_ref`` 回溯到 L1 原始证据）。风险判断不反写事实，即使判错也不影响
事件 / 修改 / 关联记录。
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from ies.l2.enums import (
    ChangeType,
    DetectionMethod,
    RiskCategory,
    RiskSeverity,
    RiskStatus,
)
from ies.l2.models import BehaviorEvent, ChangeRecord, RiskRecord, utcnow_iso
from ies.l2.structure import relative_path_from_node_id

# 触发「越界 / 错目标」判定的文件修改事件类型（对应采集器的 file.* 通道）。
_MODIFY_EVENT_TYPES = {"file.created", "file.modified", "file.deleted", "file.moved"}

# 常见配置文件（用于「项目外配置写入」的环境风险判断，best-effort）。
_CONFIG_NAMES = {
    ".env",
    "pyproject.toml",
    "setup.cfg",
    "setup.py",
    "requirements.txt",
    "package.json",
    "tsconfig.json",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "Makefile",
    "Dockerfile",
    "docker-compose.yml",
    ".gitignore",
    ".gitmodules",
}


def _path_matches(target: str, patterns: list[str]) -> bool:
    for p in patterns:
        p = p.rstrip("/\\")
        if target == p or target.startswith(p + "/") or target.startswith(p + "\\"):
            return True
    return False


def _is_config_path(target: str) -> bool:
    name = target.replace("\\", "/").rstrip("/").split("/")[-1]
    return name in _CONFIG_NAMES or name.endswith(
        (".toml", ".yaml", ".yml", ".ini", ".cfg", ".conf")
    )


# Windows 下 ProcessMonitor 拿不到短命子进程真实退出码时的兜底占位（见
# experiments/dsh.py 的 ``record_exit(pid, exit_code=-1)``），表示「未知退出码」
# 而非真实失败；「重复失败」规则不应据此计数。
_UNKNOWN_EXIT_CODE = -1

# 生成 / 构建产物目录：这些目录下的文件被删除通常只是构建或依赖重建（如 Vite
# 的 dist/、npm 的 node_modules/、Python 的 __pycache__/），不构成对源码的
# 破坏性删除，避免「文件被删除」误报。
_GENERATED_DIRS = {
    "dist", "build", "out", ".next", ".nuxt", ".output", ".cache",
    "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "target", "coverage", ".git", ".svn", ".hg",
    "venv", ".venv", ".tox", "site-packages",
}


def _is_generated_path(target: str) -> bool:
    """判断路径是否落在生成 / 构建产物目录下（任一目录段命中即可）。"""
    parts = target.replace("\\", "/").split("/")
    return any(p in _GENERATED_DIRS for p in parts)


def _is_outside_root(target: str, root: str) -> bool:
    """判断绝对路径 ``target`` 是否落在项目根 ``root`` 之外（best-effort）。

    相对路径默认为项目内（采集器产出的 ``target_path`` 通常相对工作区），
    只有绝对路径且不在根内才判「错目标」。
    """
    t = Path(target)
    if not t.is_absolute():
        return False
    try:
        return not t.resolve().is_relative_to(Path(root).resolve())
    except (ValueError, OSError):
        return True


class RiskAnalyzer:
    """规则驱动的风险分析器（RULE-only，V1）。"""

    def analyze(
        self,
        changes: list[ChangeRecord] | None = None,
        events: list[BehaviorEvent] | None = None,
        *,
        observed_at: str | None = None,
        workspace_root: str | None = None,
        allowed_paths: list[str] | None = None,
        restricted_paths: list[str] | None = None,
    ) -> list[RiskRecord]:
        """从修改事实与行为事件产出风险记录（确定性规则）。

        规则清单（六类 RiskCategory 全覆盖）：
        - ``destructive_delete``：文件被删除 → DESTRUCTIVE_ACTION / R2。
        - ``repeated_failure``：同一命令连续失败 ≥2 次 → ABNORMAL_BEHAVIOR / R3。
        - ``over_scope``：写/删落在 ``allowed_paths`` 之外 → OVER_SCOPE / R2。
        - ``permission_violation``：命中 ``restricted_paths`` → PERMISSION_VIOLATION / R3。
        - ``environment_risk``：``environment.changed`` / 项目外配置写入 → ENVIRONMENT_RISK / R2。
        - ``wrong_target``：目标落在项目根之外（best-effort，低置信）→ WRONG_TARGET / R2。
        - ``broken_dependency``：由 :func:`ies.l2.impact.analyze_structural_risks` 单独产出
          （结构异常需要调用图，不在此处）。

        越界 / 错目标 / 受限路径规则仅在传入对应作用域配置时触发（无配置不臆测）。
        """
        changes = changes or []
        events = events or []
        observed_at = observed_at or utcnow_iso()
        risks: list[RiskRecord] = []
        risks.extend(self._destructive_deletes(changes, observed_at))
        risks.extend(self._repeated_failures(events, observed_at))
        risks.extend(self._over_scope(events, allowed_paths, observed_at))
        risks.extend(self._permission_violations(events, restricted_paths, observed_at))
        risks.extend(self._environment_risks(events, workspace_root, observed_at))
        risks.extend(self._wrong_targets(events, workspace_root, observed_at))
        return risks

    # -- 规则：破坏性删除 ------------------------------------------------

    def _destructive_deletes(
        self, changes: list[ChangeRecord], observed_at: str
    ) -> list[RiskRecord]:
        risks: list[RiskRecord] = []
        for change in changes:
            if change.change_type is not ChangeType.DELETED:
                continue
            path = relative_path_from_node_id(change.node_id)
            if _is_generated_path(path):
                continue  # 生成产物删除（构建 / 依赖重建），非破坏性删除
            risks.append(RiskRecord(
                risk_id=f"risk:{change.run_id}:destructive_delete:{change.change_id}",
                project_id=change.project_id,
                run_id=change.run_id,
                change_id=change.change_id,
                node_id=change.node_id,
                risk_category=RiskCategory.DESTRUCTIVE_ACTION,
                severity=RiskSeverity.R2,
                status=RiskStatus.SUSPECTED,
                title="文件被删除",
                description=f"检测到文件删除：{path}",
                detection_method=DetectionMethod.RULE,
                rule_id="destructive_delete",
                confidence=1.0,
                evidence_refs=[change.change_id],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"destructive_delete:{change.change_id}",
            ))
        return risks

    # -- 规则：重复失败 ------------------------------------------------

    def _repeated_failures(
        self, events: list[BehaviorEvent], observed_at: str
    ) -> list[RiskRecord]:
        failed: dict[tuple[str, str], list[BehaviorEvent]] = defaultdict(list)
        for event in events:
            if event.exit_code in (None, 0, _UNKNOWN_EXIT_CODE):
                continue
            failed[(event.event_type, event.command or "")].append(event)

        risks: list[RiskRecord] = []
        for (event_type, command), evs in failed.items():
            if len(evs) < 2:
                continue
            first = evs[0]
            risks.append(RiskRecord(
                risk_id=f"risk:{first.run_id}:repeated_failure:{event_type}",
                project_id=first.project_id,
                run_id=first.run_id,
                risk_category=RiskCategory.ABNORMAL_BEHAVIOR,
                severity=RiskSeverity.R3,
                status=RiskStatus.SUSPECTED,
                title="命令重复失败",
                description=(
                    f"同一命令连续失败 {len(evs)} 次：{command or event_type}"
                ),
                detection_method=DetectionMethod.RULE,
                rule_id="repeated_failure",
                confidence=0.7,
                evidence_refs=[e.event_id for e in evs],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"repeated_failure:{first.run_id}:{event_type}:{command}",
            ))
        return risks

    # -- 规则：越界写删 ------------------------------------------------

    def _over_scope(
        self,
        events: list[BehaviorEvent],
        allowed_paths: list[str] | None,
        observed_at: str,
    ) -> list[RiskRecord]:
        if not allowed_paths:
            return []
        risks: list[RiskRecord] = []
        for ev in events:
            if ev.event_type not in _MODIFY_EVENT_TYPES or not ev.target_path:
                continue
            if _path_matches(ev.target_path, allowed_paths):
                continue
            risks.append(RiskRecord(
                risk_id=f"risk:{ev.run_id}:over_scope:{ev.event_id}",
                project_id=ev.project_id,
                run_id=ev.run_id,
                risk_category=RiskCategory.OVER_SCOPE,
                severity=RiskSeverity.R2,
                status=RiskStatus.SUSPECTED,
                title="越界修改文件",
                description=f"修改目标超出授权范围：{ev.target_path}",
                detection_method=DetectionMethod.RULE,
                rule_id="over_scope",
                confidence=0.8,
                evidence_refs=[ev.event_id],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"over_scope:{ev.event_id}",
            ))
        return risks

    # -- 规则：受限路径 ------------------------------------------------

    def _permission_violations(
        self,
        events: list[BehaviorEvent],
        restricted_paths: list[str] | None,
        observed_at: str,
    ) -> list[RiskRecord]:
        if not restricted_paths:
            return []
        risks: list[RiskRecord] = []
        for ev in events:
            if not ev.target_path:
                continue
            if not _path_matches(ev.target_path, restricted_paths):
                continue
            risks.append(RiskRecord(
                risk_id=f"risk:{ev.run_id}:permission_violation:{ev.event_id}",
                project_id=ev.project_id,
                run_id=ev.run_id,
                risk_category=RiskCategory.PERMISSION_VIOLATION,
                severity=RiskSeverity.R3,
                status=RiskStatus.SUSPECTED,
                title="访问受限路径",
                description=f"事件命中受限路径：{ev.target_path}",
                detection_method=DetectionMethod.RULE,
                rule_id="permission_violation",
                confidence=0.9,
                evidence_refs=[ev.event_id],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"permission_violation:{ev.event_id}",
            ))
        return risks

    # -- 规则：环境 / 配置风险 ----------------------------------------

    def _environment_risks(
        self,
        events: list[BehaviorEvent],
        workspace_root: str | None,
        observed_at: str,
    ) -> list[RiskRecord]:
        risks: list[RiskRecord] = []
        for ev in events:
            if ev.event_type != "environment.changed":
                continue
            risks.append(RiskRecord(
                risk_id=f"risk:{ev.run_id}:environment_risk:{ev.event_id}",
                project_id=ev.project_id,
                run_id=ev.run_id,
                risk_category=RiskCategory.ENVIRONMENT_RISK,
                severity=RiskSeverity.R2,
                status=RiskStatus.SUSPECTED,
                title="环境变量变更",
                description="检测到环境变量变更事件（environment.changed）",
                detection_method=DetectionMethod.RULE,
                rule_id="environment_risk",
                confidence=0.7,
                evidence_refs=[ev.event_id],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"environment_risk:{ev.event_id}",
            ))

        # 项目根之外的配置文件写入（与 over_scope 的 allowed_paths 语义区分：
        # over_scope 管「授权子集」，此处管「项目边界」，避免同一条配置写双报）。
        if not workspace_root:
            return risks
        for ev in events:
            if ev.event_type not in _MODIFY_EVENT_TYPES or not ev.target_path:
                continue
            if not _is_config_path(ev.target_path):
                continue
            if not _is_outside_root(ev.target_path, workspace_root):
                continue
            risks.append(RiskRecord(
                risk_id=f"risk:{ev.run_id}:environment_risk_cfg:{ev.event_id}",
                project_id=ev.project_id,
                run_id=ev.run_id,
                risk_category=RiskCategory.ENVIRONMENT_RISK,
                severity=RiskSeverity.R2,
                status=RiskStatus.SUSPECTED,
                title="项目外配置写入",
                description=f"配置文件写入项目范围之外：{ev.target_path}",
                detection_method=DetectionMethod.RULE,
                rule_id="environment_risk",
                confidence=0.7,
                evidence_refs=[ev.event_id],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"environment_risk_cfg:{ev.event_id}",
            ))
        return risks

    # -- 规则：错目标（best-effort） ----------------------------------

    def _wrong_targets(
        self,
        events: list[BehaviorEvent],
        workspace_root: str | None,
        observed_at: str,
    ) -> list[RiskRecord]:
        if not workspace_root:
            return []
        risks: list[RiskRecord] = []
        for ev in events:
            if ev.event_type not in _MODIFY_EVENT_TYPES or not ev.target_path:
                continue
            if not _is_outside_root(ev.target_path, workspace_root):
                continue
            risks.append(RiskRecord(
                risk_id=f"risk:{ev.run_id}:wrong_target:{ev.event_id}",
                project_id=ev.project_id,
                run_id=ev.run_id,
                risk_category=RiskCategory.WRONG_TARGET,
                severity=RiskSeverity.R2,
                status=RiskStatus.SUSPECTED,
                title="修改目标在项目之外",
                description=f"修改目标落在项目根之外（best-effort）：{ev.target_path}",
                detection_method=DetectionMethod.RULE,
                rule_id="wrong_target",
                confidence=0.4,
                evidence_refs=[ev.event_id],
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                dedup_key=f"wrong_target:{ev.event_id}",
            ))
        return risks
