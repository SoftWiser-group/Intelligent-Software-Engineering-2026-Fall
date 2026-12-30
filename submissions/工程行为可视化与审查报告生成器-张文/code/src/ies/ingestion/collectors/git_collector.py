"""GitCollector：独立观察版本库的提交、分支、Diff 与工作区状态。

只读调用 Git，不修改仓库；不信任被监察项目自行上报的 Git 日志。非 Git 仓库
环境通过 ``health_check`` 报告能力缺失而非报错。
"""

from __future__ import annotations

import hashlib
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ies.core import Evidence, TaskContext
from ies.core.enums import EvidenceSourceType, EvidenceType, EventSourceType, GapType, TrustLevel
from ies.ingestion.collectors.base import (
    BaseCollector,
    CollectorHealth,
    CollectorOutput,
)


class GitState(BaseModel):
    """一次版本库状态：HEAD + 分支 + 工作区脏状态 + 变更文件。"""

    model_config = ConfigDict(extra="forbid")

    head: str | None = None
    branch: str | None = None
    dirty: bool = False
    changed_files: list[str] = Field(default_factory=list)


class GitCollector(BaseCollector):
    """Git 采集器：回答「版本库的提交、分支、Diff 发生了什么」。"""

    name = "git"

    def __init__(self, repo_path: str | Path, *, agent_id: str = "unknown") -> None:
        super().__init__(agent_id=agent_id)
        self.repo = Path(repo_path)
        self._last: GitState | None = None
        self._gap_reported = False

    def _git(self, *args: str) -> str:
        # 用 rstrip 而非 strip：`status --porcelain` 首行以状态位「空格+M+空格」开头，
        # strip 会把首行开头的空格去掉，导致 `baseline()` 里 line[3:] 多切掉路径首字符
        # （`src/...` → `rc/...`）。rstrip 只去行尾换行，保留行首空格。
        return subprocess.run(
            ["git", "-C", str(self.repo), *args],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.rstrip()

    def _available(self) -> bool:
        try:
            self._git("rev-parse", "--is-inside-work-tree")
            return True
        except (subprocess.CalledProcessError, OSError):
            return False

    def baseline(self) -> GitState:
        if not self._available():
            return GitState()
        head = self._git("rev-parse", "HEAD")
        branch = self._git("rev-parse", "--abbrev-ref", "HEAD")
        status = self._git("status", "--porcelain")
        changed = [line[3:] for line in status.splitlines() if line.strip()]
        return GitState(
            head=head,
            branch=branch,
            dirty=bool(status),
            changed_files=changed,
        )

    def diff(self, paths: list[str] | None = None) -> str:
        if not self._available():
            return ""
        args = ["diff"]
        if paths:
            args += ["--", *paths]
        return self._git(*args)

    def initialize(self, ctx: TaskContext) -> None:
        super().initialize(ctx)
        self._last = self.baseline()

    def start(self) -> None:
        pass

    def collect(self) -> CollectorOutput:
        current = self.baseline()
        if self._last is None:
            self._last = current
            events, evidence = [], []
        else:
            events, evidence = self._diff(self._last, current)
            self._last = current
        return CollectorOutput(
            collector=self.name,
            events=events,
            evidence=evidence,
            gaps=self._transient_gap(),
            diagnostics=self.health_check(),
        )

    def stop(self) -> None:
        pass

    def health_check(self) -> CollectorHealth:
        if not self._available():
            return self._health(
                healthy=False,
                missing=["git-repository"],
                message="工作区不是 Git 仓库或 git 不可用",
            )
        return self._health()

    # -- 内部实现 ---------------------------------------------------------

    def _diff(self, before: GitState, after: GitState) -> tuple[list, list]:
        events, evidence = [], []
        now = datetime.now(timezone.utc)

        if after.head is not None and after.head != before.head:
            diff_text = (
                self._git("diff", before.head, after.head)
                if before.head
                else self._git("show", after.head)
            )
            refs: list[str] = []
            artifact = self._evidence(diff_text, now) if diff_text else None
            if artifact is not None:
                evidence.append(artifact)
                refs = [artifact.evidence_id]
            events.append(
                self._make_event(
                    "git.commit_created",
                    source_type=EventSourceType.GIT,
                    payload={"commit": after.head, "prev_commit": before.head},
                    timestamp=now,
                    evidence_refs=refs,
                )
            )

        if after.branch is not None and after.branch != before.branch:
            events.append(
                self._make_event(
                    "git.branch_changed",
                    source_type=EventSourceType.GIT,
                    payload={"branch": after.branch, "prev_branch": before.branch},
                    timestamp=now,
                )
            )

        if after.changed_files != before.changed_files:
            events.append(
                self._make_event(
                    "git.status_changed",
                    source_type=EventSourceType.GIT,
                    payload={"changed_files": after.changed_files, "dirty": after.dirty},
                    timestamp=now,
                )
            )

        return events, evidence

    def _evidence(self, diff_text: str, now: datetime) -> Evidence:
        return Evidence(
            evidence_id=f"ev-{self.context.run_id}-git-{self._next_seq():04d}",
            evidence_type=EvidenceType.DIFF,
            source="git",
            source_type=EvidenceSourceType.IES,
            workspace_id=self.context.workspace_id,
            content_hash=hashlib.sha256(diff_text.encode("utf-8")).hexdigest(),
            observed_at=now,
            captured_at=now,
            provenance="git-diff",
            trust_level=TrustLevel.DIRECT,
        )

    def _transient_gap(self) -> list:
        if self._gap_reported:
            return []
        self._gap_reported = True
        return [
            self._gap(
                GapType.TRANSIENT_EVENT,
                "提交之间的中间改写（改后又 revert 且未提交）不可见，只能看到已提交/暂存/工作区差异的最终结果",
                resolvable=True,
            )
        ]
