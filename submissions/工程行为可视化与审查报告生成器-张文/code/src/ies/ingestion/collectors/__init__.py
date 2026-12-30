"""IES 独立采集器：Filesystem / Git / Process。

三个采集器独立观察环境，输出统一 ``CollectorOutput``（events / evidence /
gaps / diagnostics 三类数据严格分开）。
"""

from ies.ingestion.collectors.base import (
    BaseCollector,
    CollectorHealth,
    CollectorOutput,
)
from ies.ingestion.collectors.filesystem import (
    FileMeta,
    FileSnapshot,
    FilesystemCollector,
    snapshot_dir,
)
from ies.ingestion.collectors.git_collector import GitCollector, GitState
from ies.ingestion.collectors.process_monitor import ProcessMonitor, ProcessRecord

__all__ = [
    "BaseCollector",
    "CollectorHealth",
    "CollectorOutput",
    "FileMeta",
    "FileSnapshot",
    "FilesystemCollector",
    "snapshot_dir",
    "GitCollector",
    "GitState",
    "ProcessMonitor",
    "ProcessRecord",
]
