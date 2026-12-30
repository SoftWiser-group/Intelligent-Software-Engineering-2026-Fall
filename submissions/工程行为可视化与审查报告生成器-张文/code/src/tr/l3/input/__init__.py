"""L3 输入适配层（P0）：只读读取 L2 八表，产出 RunContext（§6）。"""

from tr.l3.input.adapter import InputAdapter
from tr.l3.input.run_context import (
    ProjectNotFoundError,
    RunContext,
    RunNotFoundError,
)

__all__ = [
    "InputAdapter",
    "RunContext",
    "RunNotFoundError",
    "ProjectNotFoundError",
]
