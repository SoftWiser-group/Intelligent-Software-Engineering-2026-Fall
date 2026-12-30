"""ProcessMonitor：独立观察宿主机进程 / 命令的启动、退出与退出码。

P1 只要求「命令回调 + 退出码」这条确定性通道：宿主执行接口把进程启动 / 退出
记录交给本采集器，采集器归一化为 ``process.started`` / ``process.exited`` 事件
并计算退出码。进程表轮询（psutil / WMI）作为能力增强，P1 不强制依赖。
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from ies.core import Evidence, TaskContext
from ies.core.enums import EvidenceSourceType, EvidenceType, EventSourceType, GapType, TrustLevel
from ies.ingestion.collectors.base import (
    BaseCollector,
    CollectorHealth,
    CollectorOutput,
)


class ProcessRecord(BaseModel):
    """一条进程 / 命令的生命周期记录。"""

    model_config = ConfigDict(extra="forbid")

    pid: int
    ppid: int | None = None
    exe: str
    cmdline: list[str] = Field(default_factory=list)
    started_at: datetime
    exited_at: datetime | None = None
    exit_code: int | None = None


class ProcessMonitor(BaseCollector):
    """进程 / 命令采集器：回答「哪些进程启动、退出、以什么退出码结束」。"""

    name = "process"

    def __init__(self, *, process_events: bool = False, agent_id: str = "unknown") -> None:
        super().__init__(agent_id=agent_id)
        self.process_events = process_events  # 是否有进程表级事件能力
        self._records: dict[int, ProcessRecord] = {}
        self._started: list[int] = []
        self._exited: list[int] = []
        self._gap_reported = False

    def initialize(self, ctx: TaskContext) -> None:
        super().initialize(ctx)
        self._records = {}
        self._started = []
        self._exited = []

    def start(self) -> None:
        pass

    def record_start(
        self,
        *,
        pid: int,
        exe: str,
        cmdline: list[str] | None = None,
        ppid: int | None = None,
        started_at: datetime | None = None,
    ) -> None:
        """宿主回调：记录一个进程启动。"""
        self._records[pid] = ProcessRecord(
            pid=pid,
            ppid=ppid,
            exe=exe,
            cmdline=cmdline or [],
            started_at=started_at or datetime.now(timezone.utc),
        )
        self._started.append(pid)

    def record_exit(
        self,
        *,
        pid: int,
        exit_code: int,
        exited_at: datetime | None = None,
    ) -> None:
        """宿主回调：记录一个进程退出及其退出码。"""
        rec = self._records.get(pid)
        now = datetime.now(timezone.utc)
        if rec is None:
            # 启动时未被观测到（无进程表能力），补一条只有退出信息的记录。
            rec = ProcessRecord(
                pid=pid,
                exe="unknown",
                started_at=exited_at or now,
            )
            self._records[pid] = rec
        rec.exit_code = exit_code
        rec.exited_at = exited_at or now
        self._exited.append(pid)

    def collect(self) -> CollectorOutput:
        events: list = []
        evidence: list[Evidence] = []

        for pid in self._started:
            rec = self._records[pid]
            events.append(
                self._make_event(
                    "process.started",
                    source_type=EventSourceType.PROCESS,
                    payload={
                        "pid": rec.pid,
                        "ppid": rec.ppid,
                        "exe": rec.exe,
                        "cmdline": rec.cmdline,
                    },
                    timestamp=rec.started_at,
                )
            )

        for pid in self._exited:
            rec = self._records[pid]
            refs: list[str] = []
            artifact = self._evidence(rec) if rec.exit_code is not None else None
            if artifact is not None:
                evidence.append(artifact)
                refs = [artifact.evidence_id]
            events.append(
                self._make_event(
                    "process.exited",
                    source_type=EventSourceType.PROCESS,
                    payload={"pid": rec.pid, "exit_code": rec.exit_code},
                    timestamp=rec.exited_at or datetime.now(timezone.utc),
                    evidence_refs=refs,
                )
            )

        self._started = []
        self._exited = []

        return CollectorOutput(
            collector=self.name,
            events=events,
            evidence=evidence,
            gaps=self._observability_gap(),
            diagnostics=self.health_check(),
        )

    def stop(self) -> None:
        pass

    def health_check(self) -> CollectorHealth:
        if not self.process_events:
            return self._health(
                healthy=True,
                missing=["process-table events"],
                message="仅命令回调 + 退出码通道，进程表级事件不可见",
            )
        return self._health()

    # -- 内部实现 ---------------------------------------------------------

    def _evidence(self, rec: ProcessRecord) -> Evidence:
        now = datetime.now(timezone.utc)
        return Evidence(
            evidence_id=f"ev-{self.context.run_id}-proc-{self._next_seq():04d}",
            evidence_type=EvidenceType.COMMAND_RESULT,
            source="process",
            source_type=EvidenceSourceType.IES,
            workspace_id=self.context.workspace_id,
            content_ref=f"exit_code:{rec.exit_code}",
            observed_at=rec.exited_at or now,
            captured_at=now,
            provenance="process-exit",
            trust_level=TrustLevel.DIRECT,
        )

    def _observability_gap(self) -> list:
        if self._gap_reported or self.process_events:
            return []
        self._gap_reported = True
        return [
            self._gap(
                GapType.UNOBSERVABLE,
                "无进程表级事件能力，只能看到宿主回调的进程启动/退出记录",
                resolvable=True,
            )
        ]
