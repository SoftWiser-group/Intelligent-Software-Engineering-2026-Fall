"""M1 工作区快照：离线分析的代码输入。

P2 离线场景下，M1 从内存中的 WorkspaceSnapshot 分析代码结构，而非直接读
文件系统；后续接入真实宿主时，WorkspaceProvider 会把工作区内容转成该快照。
"""

from pydantic import BaseModel, ConfigDict, Field


class WorkspaceSnapshot(BaseModel):
    """工作区代码快照：path -> 源文件内容。"""

    model_config = ConfigDict(extra="forbid")

    root: str = ""
    files: dict[str, str] = Field(default_factory=dict)

    def get(self, path: str) -> str | None:
        return self.files.get(path)

    def python_files(self) -> list[str]:
        return sorted(p for p in self.files if p.endswith(".py"))
