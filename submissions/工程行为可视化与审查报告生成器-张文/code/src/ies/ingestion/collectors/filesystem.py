"""FilesystemCollector：独立观察工作区文件变化。

通过「基准快照 → 运行期变化 → 结束快照」差分得到文件创建 / 修改 / 删除 / 移动；
在无法观测到瞬时操作时显式记录 ``EvidenceGap``（轮询差分看不到「创建后又删除」）。

默认使用**轮询 + 差分**模式（无外部依赖、确定性可测）；文件系统事件监听
（watchdog）作为能力增强，P1 不强制依赖。
"""

from __future__ import annotations

import hashlib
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


class FileMeta(BaseModel):
    """单个文件的元数据。"""

    model_config = ConfigDict(extra="forbid")

    path: str
    size: int
    mtime: float
    sha256: str | None = None


class FileSnapshot(BaseModel):
    """一次工作区快照：{相对路径: FileMeta}。"""

    model_config = ConfigDict(extra="forbid")

    files: dict[str, FileMeta] = Field(default_factory=dict)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _excluded(rel: str, exclude: set[str]) -> bool:
    return any(part in exclude for part in rel.split("/"))


def snapshot_dir(
    root: Path, exclude: set[str] | None = None, hash_files: bool = False
) -> FileSnapshot:
    """对工作区做一次快照。"""
    exclude = exclude or set()
    files: dict[str, FileMeta] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if _excluded(rel, exclude):
            continue
        st = p.stat()
        files[rel] = FileMeta(
            path=rel,
            size=st.st_size,
            mtime=st.st_mtime,
            sha256=_sha256(p) if hash_files else None,
        )
    return FileSnapshot(files=files)


class FilesystemCollector(BaseCollector):
    """文件系统采集器：回答「工作区哪些文件被创建 / 修改 / 删除 / 移动」。"""

    name = "filesystem"

    def __init__(
        self,
        root: str | Path,
        *,
        exclude: set[str] | None = None,
        hash_files: bool = False,
        mode: str = "polling",
        agent_id: str = "unknown",
    ) -> None:
        super().__init__(agent_id=agent_id)
        self.root = Path(root)
        self.exclude = exclude or set()
        self.hash_files = hash_files
        self.mode = mode
        self._baseline: FileSnapshot | None = None
        self._last: FileSnapshot | None = None
        self._gap_reported = False

    def snapshot(self) -> FileSnapshot:
        return snapshot_dir(self.root, self.exclude, self.hash_files)

    def initialize(self, ctx: TaskContext) -> None:
        super().initialize(ctx)
        self._baseline = self.snapshot()
        self._last = self._baseline

    def start(self) -> None:
        pass  # 轮询模式无需额外启动；watchdog 模式此处挂监听（P1 不实现）

    def collect(self) -> CollectorOutput:
        current = self.snapshot()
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
        missing: list[str] = []
        if self.mode == "polling":
            missing.append("event-level monitoring")
        if not self.hash_files:
            missing.append("move detection (hash)")
        return self._health(
            healthy=True,
            missing=missing,
            message=(
                "轮询差分模式：瞬时操作不可见；未启用 Hash 时移动被拆分"
                if missing
                else ""
            ),
        )

    # -- 内部实现 ---------------------------------------------------------

    def _diff(
        self, before: FileSnapshot, after: FileSnapshot
    ) -> tuple[list, list]:
        events, evidence = [], []
        now = datetime.now(timezone.utc)

        deleted = {p: m for p, m in before.files.items() if p not in after.files}
        created = {p: m for p, m in after.files.items() if p not in before.files}
        common = set(before.files) & set(after.files)

        moved_pairs: list[tuple[str, str]] = []
        if self.hash_files:
            unmatched_deleted: dict[str, FileMeta] = {}
            for dpath, dmeta in deleted.items():
                matched = None
                for cpath in list(created):
                    cmeta = created[cpath]
                    if (
                        dmeta.sha256
                        and dmeta.sha256 == cmeta.sha256
                        and dmeta.size == cmeta.size
                    ):
                        matched = cpath
                        break
                if matched is not None:
                    moved_pairs.append((dpath, matched))
                    del created[matched]
                else:
                    unmatched_deleted[dpath] = dmeta
            deleted = unmatched_deleted

        for dpath in sorted(deleted):
            events.append(
                self._make_event(
                    "file.deleted",
                    source_type=EventSourceType.FILESYSTEM,
                    payload={"path": dpath},
                    timestamp=now,
                )
            )

        for old_path, new_path in moved_pairs:
            events.append(
                self._make_event(
                    "file.moved",
                    source_type=EventSourceType.FILESYSTEM,
                    payload={"path": new_path, "old_path": old_path},
                    timestamp=now,
                )
            )

        for cpath in sorted(created):
            meta = after.files[cpath]
            refs: list[str] = []
            artifact = self._evidence(cpath, meta, now) if meta.sha256 else None
            if artifact is not None:
                evidence.append(artifact)
                refs = [artifact.evidence_id]
            events.append(
                self._make_event(
                    "file.created",
                    source_type=EventSourceType.FILESYSTEM,
                    payload={"path": cpath, "size": meta.size, "sha256": meta.sha256},
                    timestamp=now,
                    evidence_refs=refs,
                )
            )

        for path in sorted(common):
            b = before.files[path]
            a = after.files[path]
            changed = b.size != a.size or b.mtime != a.mtime
            if self.hash_files:
                changed = changed or b.sha256 != a.sha256
            if changed:
                refs: list[str] = []
                artifact = self._evidence(path, a, now) if a.sha256 else None
                if artifact is not None:
                    evidence.append(artifact)
                    refs = [artifact.evidence_id]
                events.append(
                    self._make_event(
                        "file.modified",
                        source_type=EventSourceType.FILESYSTEM,
                        payload={"path": path, "size": a.size, "sha256": a.sha256},
                        timestamp=now,
                        evidence_refs=refs,
                    )
                )

        return events, evidence

    def _evidence(self, path: str, meta: FileMeta, now: datetime) -> Evidence:
        return Evidence(
            evidence_id=f"ev-{self.context.run_id}-fs-{self._next_seq():04d}",
            evidence_type=EvidenceType.CODE,
            source="filesystem",
            source_type=EvidenceSourceType.IES,
            workspace_id=self.context.workspace_id,
            file_path=path,
            content_hash=meta.sha256,
            observed_at=now,
            captured_at=now,
            provenance="filesystem-snapshot",
            trust_level=TrustLevel.DIRECT,
        )

    def _transient_gap(self) -> list:
        if self._gap_reported or self.mode != "polling":
            return []
        self._gap_reported = True
        return [
            self._gap(
                GapType.TRANSIENT_EVENT,
                "轮询差分模式无法观测到「创建后又删除」等瞬时操作，最终快照可能完全看不出变化",
                resolvable=True,
            )
        ]
