"""IES 摄入层：独立采集器、事件归一化与操作-结果关联。"""

from ies.ingestion.collectors import (
    BaseCollector,
    CollectorHealth,
    CollectorOutput,
    FilesystemCollector,
    GitCollector,
    ProcessMonitor,
)
from ies.ingestion.correlator import ActionRecord, normalize_and_correlate
from ies.ingestion.event_bus import EventBus
from ies.ingestion.manager import CollectorManager, RunObservation
from ies.ingestion.normalizer import Normalizer

__all__ = [
    "ActionRecord",
    "normalize_and_correlate",
    "BaseCollector",
    "CollectorHealth",
    "CollectorOutput",
    "FilesystemCollector",
    "GitCollector",
    "ProcessMonitor",
    "EventBus",
    "CollectorManager",
    "RunObservation",
    "Normalizer",
]
