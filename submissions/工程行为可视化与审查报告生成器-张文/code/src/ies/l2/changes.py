"""文件修改事实（``change_records``）的提取。

两种来源：

1. 快照对比（``SNAPSHOT_COMPARE``）：``before`` / ``after`` 两份
   :class:`~ies.modules.project_understanding.snapshot.WorkspaceSnapshot` 逐文件
   差分，得到 ADDED / MODIFIED / DELETED。
2. Git 统一 diff（``GIT_DIFF``）：解析 ``git diff`` 文本，按文件聚合行增删。

``change_records.node_id`` 必须引用已存在的 ``project_nodes`` 节点（DDL 外键）：
快照对比时 ADDED / MODIFIED 锚定到 ``final_snapshot_id``，DELETED 锚定到
``base_snapshot_id``（文件在 base 中仍存在）；Git diff 由调用方指定锚定快照。
"""

from __future__ import annotations

import difflib
import hashlib

from ies.l2.enums import ChangeType, DetectedBy, FactStatus
from ies.l2.models import ChangeRecord, utcnow_iso
from ies.l2.structure import node_id_for
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _count_lines(text: str) -> int:
    return len(text.splitlines())


def _line_diff(before: str, after: str) -> tuple[int, int]:
    """返回 (新增行数, 删除行数)。"""
    matcher = difflib.SequenceMatcher(None, before.splitlines(), after.splitlines())
    added = deleted = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in ("replace", "delete"):
            deleted += i2 - i1
        if tag in ("replace", "insert"):
            added += j2 - j1
    return added, deleted


def _change_id(run_id: str, change_type: str, path: str, seed: str) -> str:
    key = f"{change_type}:{path}:{seed}"
    return f"chg:{run_id}:{hashlib.sha256(key.encode()).hexdigest()[:16]}"


def _unified_diff(path: str, before: str | None, after: str | None) -> str:
    """生成 git 风格 unified diff 文本（供「Diff 可查」展示）。

    ``before`` / ``after`` 为修改前后文件内容，任一侧为 ``None`` 表示该文件在
    那一侧不存在（ADDED 用 ``--- /dev/null``，DELETED 用 ``+++ /dev/null``）。
    """
    before_lines = (before or "").splitlines(keepends=True)
    after_lines = (after or "").splitlines(keepends=True)
    fromfile = f"a/{path}" if before is not None else "/dev/null"
    tofile = f"b/{path}" if after is not None else "/dev/null"
    return "".join(difflib.unified_diff(
        before_lines, after_lines, fromfile=fromfile, tofile=tofile,
    ))


def extract_changes_from_snapshots(
    project_id: str,
    run_id: str,
    base_snapshot_id: str,
    final_snapshot_id: str,
    before: WorkspaceSnapshot,
    after: WorkspaceSnapshot,
    observed_at: str | None = None,
) -> list[ChangeRecord]:
    """对比两份快照，产出逐文件修改事实（detected_by = SNAPSHOT_COMPARE）。"""
    observed_at = observed_at or utcnow_iso()
    changes: list[ChangeRecord] = []

    added = {p for p in after.files if p not in before.files}
    deleted = {p for p in before.files if p not in after.files}
    common = set(before.files) & set(after.files)

    for path in sorted(added):
        content = after.files[path]
        after_hash = _sha256(content)
        changes.append(ChangeRecord(
            change_id=_change_id(run_id, "ADDED", path, after_hash),
            project_id=project_id,
            run_id=run_id,
            node_id=node_id_for(final_snapshot_id, path),
            change_type=ChangeType.ADDED,
            after_hash=after_hash,
            lines_added=_count_lines(content),
            detected_by=DetectedBy.SNAPSHOT_COMPARE,
            observed_at=observed_at,
            metadata={"unified_diff": _unified_diff(path, None, content)},
        ))

    for path in sorted(deleted):
        content = before.files[path]
        before_hash = _sha256(content)
        changes.append(ChangeRecord(
            change_id=_change_id(run_id, "DELETED", path, before_hash),
            project_id=project_id,
            run_id=run_id,
            node_id=node_id_for(base_snapshot_id, path),
            change_type=ChangeType.DELETED,
            before_hash=before_hash,
            lines_deleted=_count_lines(content),
            detected_by=DetectedBy.SNAPSHOT_COMPARE,
            observed_at=observed_at,
            metadata={"unified_diff": _unified_diff(path, content, None)},
        ))

    for path in sorted(common):
        b = before.files[path]
        a = after.files[path]
        if b == a:
            continue
        before_hash = _sha256(b)
        after_hash = _sha256(a)
        added_lines, deleted_lines = _line_diff(b, a)
        changes.append(ChangeRecord(
            change_id=_change_id(run_id, "MODIFIED", path, f"{before_hash}:{after_hash}"),
            project_id=project_id,
            run_id=run_id,
            node_id=node_id_for(final_snapshot_id, path),
            change_type=ChangeType.MODIFIED,
            before_hash=before_hash,
            after_hash=after_hash,
            lines_added=added_lines,
            lines_deleted=deleted_lines,
            detected_by=DetectedBy.SNAPSHOT_COMPARE,
            observed_at=observed_at,
            metadata={"unified_diff": _unified_diff(path, b, a)},
        ))

    return changes


def _path_from_diff_line(line: str) -> str:
    """从 ``+++ b/foo.py`` / ``--- /dev/null`` 取文件路径（剥默认 a/ b/ 前缀）。"""
    path = line[4:].strip()
    if path == "/dev/null":
        return ""
    for prefix in ("b/", "a/"):
        if path.startswith(prefix):
            return path[len(prefix):]
    return path


def _split_diff_blocks(diff_text: str) -> list[str]:
    """把 git diff 文本按 ``diff --git`` 切成逐文件块。"""
    blocks: list[str] = []
    current: list[str] = []
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            if current:
                blocks.append("\n".join(current))
            current = [line]
        elif current:
            current.append(line)
    if current:
        blocks.append("\n".join(current))
    return blocks


def parse_unified_diff(
    project_id: str,
    run_id: str,
    snapshot_id: str,
    diff_text: str,
    observed_at: str | None = None,
    diff_ref: str | None = None,
) -> list[ChangeRecord]:
    """解析 ``git diff`` 文本，产出逐文件修改事实（detected_by = GIT_DIFF）。

    所有 ``node_id`` 锚定到 ``snapshot_id``；DELETED 文件不在该快照中时，
    调用方应传入包含该文件的（base）快照，否则落库会被外键拒绝。
    """
    observed_at = observed_at or utcnow_iso()
    changes: list[ChangeRecord] = []

    for block in _split_diff_blocks(diff_text):
        lines = block.splitlines()
        before_path: str | None = None
        after_path: str | None = None
        rename_to: str | None = None
        change_type = ChangeType.MODIFIED
        added = deleted = 0

        for line in lines:
            if line.startswith("new file mode"):
                change_type = ChangeType.ADDED
            elif line.startswith("deleted file mode"):
                change_type = ChangeType.DELETED
            elif line.startswith("rename from "):
                change_type = ChangeType.RENAMED
            elif line.startswith("rename to "):
                rename_to = line[len("rename to "):].strip()
            elif line.startswith("+++ "):
                after_path = _path_from_diff_line(line)
            elif line.startswith("--- "):
                before_path = _path_from_diff_line(line)
            elif line.startswith("+") and not line.startswith("+++"):
                added += 1
            elif line.startswith("-") and not line.startswith("---"):
                deleted += 1

        if change_type is ChangeType.ADDED:
            path = after_path or ""
        elif change_type is ChangeType.DELETED:
            path = before_path or ""
        elif change_type is ChangeType.RENAMED:
            path = rename_to or after_path or ""
        else:
            path = after_path or before_path or ""

        if not path:
            continue

        diff_hash = _sha256(block)
        changes.append(ChangeRecord(
            change_id=_change_id(run_id, change_type.value, path, diff_hash),
            project_id=project_id,
            run_id=run_id,
            node_id=node_id_for(snapshot_id, path),
            change_type=change_type,
            diff_ref=diff_ref,
            diff_hash=diff_hash,
            lines_added=added,
            lines_deleted=deleted,
            detected_by=DetectedBy.GIT_DIFF,
            observed_at=observed_at,
        ))

    return changes
