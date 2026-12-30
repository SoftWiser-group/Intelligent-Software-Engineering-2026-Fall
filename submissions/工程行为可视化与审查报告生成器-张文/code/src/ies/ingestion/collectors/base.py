"""独立采集器统一接口。

三个采集器（Filesystem / Git / Process）实现同一套 ``BaseCollector`` 接口，
输出统一 ``CollectorOutput``（events / evidence / gaps / diagnostics 三类数据
严格分开），让 ``CollectorManager`` 无需关心每个采集器的内部机制。

行为证据必须由 IES 独立采集，不依赖被监督项目自身日志；采集通道无法观测到
的操作必须显式记录为 ``EvidenceGap``，而不是静默忽略或编造。
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from ies.core import Event, EventSource, Evidence, TaskContext
from ies.core.enums import EventSourceType, GapType
from ies.core.gaps import EvidenceGap

# 采集器观测的是「效果」而非「谁做的」，无法从文件/进程状态反推具体 Agent。
_UNKNOWN_ACTOR = "unknown"


class CollectorHealth(BaseModel):
    """采集通道健康状态（含平台能力缺失）。"""

    model_config = ConfigDict(extra="forbid")

    name: str
    healthy: bool = True
    missing: list[str] = Field(default_factory=list)
    message: str = ""


class CollectorOutput(BaseModel):
    """采集器单次产出的三类数据（严格分开，不得混成一列表）。"""

    model_config = ConfigDict(extra="forbid")

    collector: str
    events: list[Event] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    gaps: list[EvidenceGap] = Field(default_factory=list)
    diagnostics: CollectorHealth


class BaseCollector(ABC):
    """独立采集器统一接口。

    生命周期：``initialize``（建立基准）→ ``start``（开始采集）→
    ``collect``（拉取增量，幂等）→ ``stop``（停止并释放）。``health_check``
    随时报告通道是否可用、缺失哪些能力。
    """

    name: str = "base"

    def __init__(self, *, agent_id: str = _UNKNOWN_ACTOR) -> None:
        self._ctx: TaskContext | None = None
        self._seq = 0
        self._agent_id = agent_id

    @property
    def context(self) -> TaskContext:
        if self._ctx is None:
            raise RuntimeError(f"{self.name} 尚未 initialize()")
        return self._ctx

    def initialize(self, ctx: TaskContext) -> None:
        """建立基准：文件清单 + Hash / Git HEAD / 进程基线。"""
        self._ctx = ctx
        self._seq = 0

    @abstractmethod
    def start(self) -> None:
        """开始持续采集（事件监听 / 轮询 / 订阅）。"""

    @abstractmethod
    def collect(self) -> CollectorOutput:
        """拉取自上次 collect 以来的增量结果（幂等）。"""

    @abstractmethod
    def stop(self) -> None:
        """停止采集并释放句柄。"""

    @abstractmethod
    def health_check(self) -> CollectorHealth:
        """报告采集通道是否仍可用（含平台能力缺失）。"""

    # -- 共享的事件/缺口构造 ------------------------------------------------

    def _next_seq(self) -> int:
        self._seq += 1
        return self._seq

    def _make_event(
        self,
        event_type: str,
        *,
        source_type: EventSourceType,
        payload: dict,
        operation_id: str | None = None,
        timestamp: datetime | None = None,
        evidence_refs: list[str] | None = None,
    ) -> Event:
        ctx = self.context
        seq = self._next_seq()
        return Event(
            event_id=f"{ctx.run_id}-{self.name}-{seq:04d}",
            event_type=event_type,
            timestamp=timestamp or datetime.now(timezone.utc),
            session_id=ctx.session_id,
            run_id=ctx.run_id,
            trace_id=ctx.run_id,
            span_id=ctx.run_id,
            agent_id=self._agent_id,
            source=EventSource(
                adapter="ies",
                component=self.name,
                source_type=source_type,
                operation_id=operation_id,
            ),
            sequence_number=seq,
            payload=payload,
            context_id=ctx.context_id,
            evidence_refs=list(evidence_refs or []),
        )

    def _gap(
        self,
        gap_type: GapType,
        description: str,
        *,
        resolvable: bool = False,
        related_refs: list[str] | None = None,
    ) -> EvidenceGap:
        return EvidenceGap(
            gap_id=f"gap-{self.context.run_id}-{self.name}-{self._next_seq():04d}",
            run_id=self.context.run_id,
            gap_type=gap_type,
            description=description,
            related_refs=related_refs or [],
            detected_at=datetime.now(timezone.utc),
            resolvable=resolvable,
        )

    def _health(
        self,
        *,
        healthy: bool = True,
        missing: list[str] | None = None,
        message: str = "",
    ) -> CollectorHealth:
        return CollectorHealth(
            name=self.name, healthy=healthy, missing=missing or [], message=message
        )
