"""L3 Reader：只读数据接入层（P0 / P5）。"""

from tr.l3.reader.run_reader import (
    ProjectSnapshot,
    RunContext,
    RunNotFoundError,
    RunReader,
)
from tr.l3.reader.trace_reader import (
    DB_TO_TABLE,
    TABLES,
    TABLE_TO_DB,
    TracePage,
    TraceReader,
    UnknownTableError,
)

__all__ = [
    "RunReader",
    "RunContext",
    "ProjectSnapshot",
    "RunNotFoundError",
    "TraceReader",
    "TracePage",
    "TABLES",
    "TABLE_TO_DB",
    "DB_TO_TABLE",
    "UnknownTableError",
]
