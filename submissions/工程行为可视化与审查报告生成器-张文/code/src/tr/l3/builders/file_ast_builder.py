"""FileAst Builder：为每个源文件独立解析一棵结构 AST（开发文档 §26）。

只读、确定性：从 ``RunContext.project.workspace_root`` 读最终快照里的文件源码，
按扩展名分派到无第三方依赖的结构解析器（JS/TS → ``js_ast``，Python → ``python_ast``）。
不解析、不构造任何 LLM 输入；与 ``ProjectBuilder`` 的模块/功能/实体结构图完全独立。

失败隔离（§5.2）：单文件读取 / 解析失败不阻断整份报告，该文件 ``root=None``、
``status="source_unavailable"``、``error`` 记原因。
"""

from __future__ import annotations

from pathlib import Path

from ies.l2.enums import NodeType
from tr.l3.ast import parse_source, source_language
from tr.l3.builders.project_builder import ProjectBuilder
from tr.l3.models.project_model import FileAst

# 单文件源码上限（字节），超过则跳过并标记 source_unavailable，避免报告体量失控。
_MAX_SOURCE_BYTES = 512 * 1024

_STATUS_ADDED = "added"
_STATUS_MODIFIED = "modified"
_STATUS_UNCHANGED = "unchanged"
_STATUS_UNAVAILABLE = "source_unavailable"

# 参与「类 / 函数是修改还是新增」判定的声明节点类型（与 AST 图展示的框一致）。
_DECL_TYPES = ("class", "method", "function", "arrow")


def count_nodes(root: dict) -> int:
    """递归统计 AST 树节点数（含根）。"""
    total = 1
    for child in root.get("children", []):
        total += count_nodes(child)
    return total


def _annotate_status(root: dict, file_status: str, by_key: dict,
                     modified_syms: set, related_syms: set) -> None:
    """给每个 AST 节点标注五态 ``status``（供 AST 图按「增/改/相关/未改动」着色）。

    声明节点（类 / 方法 / 函数 / 箭头）通过与 IES 符号表的 ``(start_line, name)``
    匹配，判定是否为本轮修改 / 相关；其余节点继承文件级状态（新增文件全部 added，
    否则 unchanged）。
    """

    def status_of(n: dict) -> str:
        typ = n["type"]
        if typ == "program":
            return file_status
        if file_status == _STATUS_ADDED:
            return _STATUS_ADDED
        if typ in _DECL_TYPES:
            sid = by_key.get((n["line"], n["name"]))
            if sid is not None:
                if sid in modified_syms:
                    return _STATUS_MODIFIED
                if sid in related_syms:
                    return "related"
        return _STATUS_UNCHANGED

    def walk(n: dict) -> None:
        n["status"] = status_of(n)
        for c in n.get("children", []):
            walk(c)

    walk(root)


class FileAstBuilder:
    """逐文件解析结构 AST，产出 ``list[FileAst]``。"""

    def build(self, ctx) -> list[FileAst]:
        nodes = ctx.final.nodes if ctx.final is not None else []
        # 注意：IES 的 node_id 内嵌快照 id（base/final 同文件 node_id 不同），
        # 故用相对路径比较「是否新增 / 是否修改」，而不是 node_id。
        base_paths = {n.relative_path for n in ctx.base.nodes} if ctx.base is not None else set()
        node_by_id = {n.node_id: n for n in nodes}
        changed_paths = {
            node_by_id[c.node_id].relative_path
            for c in ctx.changes
            if c.node_id in node_by_id
        }

        # 符号级修改状态（复用 ProjectBuilder 的映射判定），供 AST 图按「增/改/相关」着色。
        modified_syms, related_syms = ProjectBuilder._symbol_status(ctx)
        symbols = ctx.final.symbols if ctx.final is not None else []
        symbol_index: dict[str, dict[tuple, str]] = {}
        for s in symbols:
            symbol_index.setdefault(s.file_node_id, {})[(s.start_line, s.name)] = s.symbol_id

        workspace = Path(ctx.project.workspace_root)
        try:
            workspace = workspace.resolve()
        except OSError:
            workspace = Path(ctx.project.workspace_root)

        result: list[FileAst] = []
        for node in nodes:
            if node.node_type not in (NodeType.FILE, NodeType.MODULE):
                continue
            rel = node.relative_path
            language = source_language(rel)
            if language is None:
                continue  # 非可解析语言（如 JSON / Markdown / 资源文件），跳过

            status = (
                _STATUS_ADDED if rel not in base_paths
                else _STATUS_MODIFIED if rel in changed_paths
                else _STATUS_UNCHANGED
            )

            file_path = workspace / rel
            try:
                resolved = file_path.resolve()
                if not resolved.is_relative_to(workspace):
                    result.append(_unavailable(rel, language, "path escapes workspace"))
                    continue
                if not resolved.is_file():
                    result.append(_unavailable(rel, language, "file missing"))
                    continue
                if resolved.stat().st_size > _MAX_SOURCE_BYTES:
                    result.append(_unavailable(rel, language, "file too large"))
                    continue
                source = resolved.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                result.append(_unavailable(rel, language, f"read failed: {exc}"))
                continue

            try:
                root = parse_source(rel, source)
            except Exception as exc:  # 解析失败隔离
                result.append(_unavailable(rel, language, f"parse failed: {exc}"))
                continue

            if root is None:
                result.append(_unavailable(rel, language, "unsupported language"))
                continue

            _annotate_status(root, status, symbol_index.get(node.node_id, {}),
                             modified_syms, related_syms)

            result.append(FileAst(
                relative_path=rel,
                language=language,
                status=status,
                node_count=count_nodes(root),
                root=root,
                error=None,
            ))

        # 稳定的文件顺序（按路径），便于报告复现。
        result.sort(key=lambda f: f.relative_path)
        return result


def _unavailable(rel: str, language: str, reason: str) -> FileAst:
    return FileAst(
        relative_path=rel,
        language=language,
        status=_STATUS_UNAVAILABLE,
        node_count=0,
        root=None,
        error=reason,
    )
