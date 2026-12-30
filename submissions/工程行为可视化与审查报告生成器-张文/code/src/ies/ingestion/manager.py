"""CollectorManager：采集生命周期与汇聚。

负责三个采集器的 initialize / start / collect / stop 与数据汇聚，把各通道的
events / evidence / gaps 合并成一次 ``RunObservation``，并把事件发布到
``EventBus``。
"""

from pydantic import BaseModel, ConfigDict, Field

from ies.core import Event, Evidence, TaskContext
from ies.core.gaps import EvidenceGap
from ies.ingestion.collectors.base import BaseCollector, CollectorHealth
from ies.ingestion.event_bus import EventBus


class RunObservation(BaseModel):
    """一次运行的综合观察结果：events / evidence / gaps / 各通道健康状态。"""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    events: list[Event] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    gaps: list[EvidenceGap] = Field(default_factory=list)
    diagnostics: list[CollectorHealth] = Field(default_factory=list)


class CollectorManager:
    """采集器生命周期与数据汇聚的管理器。"""

    def __init__(self, collectors: list[BaseCollector], *, bus: EventBus | None = None) -> None:
        self.collectors = list(collectors)
        self.bus = bus or EventBus()
        self._ctx: TaskContext | None = None

    def initialize(self, ctx: TaskContext) -> None:
        self._ctx = ctx
        for collector in self.collectors:
            collector.initialize(ctx)

    def start(self) -> None:
        for collector in self.collectors:
            collector.start()

    def collect_once(self) -> RunObservation:
        if self._ctx is None:
            raise RuntimeError("CollectorManager 尚未 initialize()")
        events: list[Event] = []
        evidence: list[Evidence] = []
        gaps: list[EvidenceGap] = []
        diagnostics: list[CollectorHealth] = []
        for collector in self.collectors:
            out = collector.collect()
            events.extend(out.events)
            evidence.extend(out.evidence)
            gaps.extend(out.gaps)
            diagnostics.append(out.diagnostics)
        self.bus.publish_all(events)
        return RunObservation(
            run_id=self._ctx.run_id,
            events=events,
            evidence=evidence,
            gaps=gaps,
            diagnostics=diagnostics,
        )

    def stop(self) -> None:
        for collector in self.collectors:
            collector.stop()

    def run(self, ctx: TaskContext) -> RunObservation:
        """一次性离线采集（路径 A）：initialize → start → collect → stop。"""
        self.initialize(ctx)
        self.start()
        observation = self.collect_once()
        self.stop()
        return observation
