"""P0 项目扫描器：把目录读成 :class:`WorkspaceSnapshot` + 项目信息 + 扫描限制。

独立于 Coding Agent：用户接入一个**已有项目**时先做目录扫描，不要求项目能跑、
不要求存在被监察的 Agent（§5.13.2 阶段 A）。扫描 best-effort 遵守根目录
``.gitignore`` + 默认排除规则，并对超大文件 / 无法读取 / 符号链接 / 权限不足
**显式**记录扫描限制，不静默忽略。
"""

from __future__ import annotations

import fnmatch
import hashlib
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ies.modules.project_understanding.snapshot import WorkspaceSnapshot

DEFAULT_EXCLUDE = {
    ".git", "node_modules", "venv", ".venv", "env", "__pycache__",
    "build", "dist", "target", ".idea", ".vscode", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", ".tox", ".eggs",
}

CODE_EXTENSIONS = {
    ".py": "python",
    ".java": "java",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".rb": "ruby",
    ".php": "php",
    ".cs": "csharp",
    ".kt": "kotlin",
    ".swift": "swift",
    ".scala": "scala",
}

BUILD_SYSTEM_FILES = {
    "pyproject.toml": "pyproject",
    "setup.py": "setuptools",
    "requirements.txt": "pip",
    "package.json": "npm",
    "pom.xml": "maven",
    "build.gradle": "gradle",
    "build.gradle.kts": "gradle",
    "go.mod": "go",
    "Cargo.toml": "cargo",
    "Makefile": "make",
    "CMakeLists.txt": "cmake",
}

DEFAULT_MAX_FILE_BYTES = 1 << 20  # 1 MiB


class ScanLimit(BaseModel):
    """一条扫描限制记录（无法纳入快照的文件/目录及其原因）。"""

    model_config = ConfigDict(extra="forbid")

    path: str
    reason: str  # TOO_LARGE / UNREADABLE / SYMLINK / PERMISSION_DENIED
    detail: str = ""


class ProjectInfo(BaseModel):
    """目录扫描得到的基本项目画像（阶段 A 快速识别）。"""

    model_config = ConfigDict(extra="forbid")

    project_id: str
    workspace_path: str
    name: str
    languages: list[str] = Field(default_factory=list)
    file_count: int = 0
    code_file_count: int = 0
    directory_count: int = 0
    build_systems: list[str] = Field(default_factory=list)
    git_commit: str | None = None
    git_dirty: bool | None = None
    excludes: list[str] = Field(default_factory=list)


@dataclass
class ScanResult:
    """一次目录扫描的完整结果。"""

    snapshot: WorkspaceSnapshot
    info: ProjectInfo
    limits: list[ScanLimit] = field(default_factory=list)


class GitignoreMatcher:
    """best-effort ``.gitignore`` 匹配（根 .gitignore，常见模式子集）。

    支持注释/空行、``*.ext``、``name``、``dir/``、``/rooted``、``!`` 取反
    （顺序敏感，最后一个命中决定）。不实现完整 gitignore 语义（转义、嵌套
    ``.gitignore``、``**`` 与 fnmatch ``*`` 视为等价）。
    """

    def __init__(self, patterns: list[str]) -> None:
        self._rules: list[tuple[bool, bool, str]] = []  # (negated, anchored, pattern)
        for raw in patterns:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            negated = line.startswith("!")
            if negated:
                line = line[1:].lstrip()
            if not line:
                continue
            pat = line.rstrip("/")
            anchored = pat.startswith("/")
            if anchored:
                pat = pat[1:]
            self._rules.append((negated, anchored, pat))

    def is_ignored(self, rel_path: str) -> bool:
        ignored = False
        for negated, anchored, pat in self._rules:
            if self._match(rel_path, anchored, pat):
                ignored = not negated
        return ignored

    @staticmethod
    def _match(rel_path: str, anchored: bool, pat: str) -> bool:
        if not pat:
            return False
        if anchored or "/" in pat:
            # 相对根匹配：前缀语义（同时覆盖 ``dir/`` 与其下所有内容）
            return rel_path == pat or rel_path.startswith(pat + "/")
        # 无斜杠：任意层级，匹配任一路径段
        return any(fnmatch.fnmatch(seg, pat) for seg in rel_path.split("/"))


def _default_project_id(root: Path) -> str:
    digest = hashlib.sha1(str(root).encode("utf-8")).hexdigest()[:8]
    return f"proj-{digest}"


def _is_code_file(name: str) -> bool:
    return Path(name).suffix in CODE_EXTENSIONS


def _read_gitignore(root: Path) -> list[str]:
    try:
        return (root / ".gitignore").read_text(
            encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _git_status(root: Path) -> tuple[str | None, bool | None]:
    """best-effort 读取 HEAD commit 与工作区是否脏；非仓库/无 HEAD/git 缺失返回 (None, None)。"""
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip() or None
    except Exception:
        return None, None
    if commit is None:
        return None, None
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        dirty = bool(out)
    except Exception:
        dirty = None
    return commit, dirty


def scan_directory(
    root: str | Path,
    *,
    project_id: str | None = None,
    exclude: set[str] | None = None,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> ScanResult:
    """扫描 ``root`` 目录，返回快照、项目画像与扫描限制。

    默认排除规则始终生效；``exclude`` 追加额外排除目录名。``max_file_bytes``
    之上的文件记为 TOO_LARGE 扫描限制（不读入快照）。
    """
    root = Path(root).resolve()
    root_str = str(root)
    excludes = set(DEFAULT_EXCLUDE) | (exclude or set())
    matcher = GitignoreMatcher(_read_gitignore(root))

    files: dict[str, str] = {}
    limits: list[ScanLimit] = []
    languages: set[str] = set()
    build_systems: list[str] = []
    dirs_seen: set[str] = set()
    file_count = 0
    code_file_count = 0

    for dirpath, dirnames, filenames in os.walk(root_str):
        rel_dir = os.path.relpath(dirpath, root_str).replace(os.sep, "/")
        if rel_dir == ".":
            rel_dir = ""

        kept: list[str] = []
        for d in dirnames:
            rel = f"{rel_dir}/{d}" if rel_dir else d
            if d in excludes or matcher.is_ignored(rel):
                continue
            full = os.path.join(dirpath, d)
            if os.path.islink(full):
                limits.append(ScanLimit(path=rel, reason="SYMLINK",
                                        detail="目录符号链接不展开"))
                continue
            kept.append(d)
        dirnames[:] = kept
        if rel_dir:
            dirs_seen.add(rel_dir)

        for f in filenames:
            rel = f"{rel_dir}/{f}" if rel_dir else f
            if f in excludes or matcher.is_ignored(rel):
                continue
            full = os.path.join(dirpath, f)
            file_count += 1
            if _is_code_file(f):
                code_file_count += 1
                languages.add(CODE_EXTENSIONS[Path(f).suffix])
            if f in BUILD_SYSTEM_FILES:
                build_systems.append(BUILD_SYSTEM_FILES[f])
            if os.path.islink(full):
                limits.append(ScanLimit(path=rel, reason="SYMLINK",
                                        detail="文件符号链接跳过"))
                continue
            try:
                st = os.stat(full)
            except OSError as e:
                limits.append(ScanLimit(path=rel, reason="UNREADABLE", detail=str(e)))
                continue
            if st.st_size > max_file_bytes:
                limits.append(ScanLimit(
                    path=rel, reason="TOO_LARGE",
                    detail=f"{st.st_size} bytes > {max_file_bytes}"))
                continue
            try:
                data = Path(full).read_bytes()
            except OSError as e:
                limits.append(ScanLimit(path=rel, reason="PERMISSION_DENIED",
                                        detail=str(e)))
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                continue  # 二进制/非 UTF-8 文本：可读但不进文本快照
            files[rel] = text

    git_commit, git_dirty = _git_status(root)
    info = ProjectInfo(
        project_id=project_id or _default_project_id(root),
        workspace_path=root_str,
        name=root.name,
        languages=sorted(languages),
        file_count=file_count,
        code_file_count=code_file_count,
        directory_count=len(dirs_seen),
        build_systems=build_systems,
        git_commit=git_commit,
        git_dirty=git_dirty,
        excludes=sorted(excludes),
    )
    snapshot = WorkspaceSnapshot(root=root_str, files=files)
    return ScanResult(snapshot=snapshot, info=info, limits=limits)
