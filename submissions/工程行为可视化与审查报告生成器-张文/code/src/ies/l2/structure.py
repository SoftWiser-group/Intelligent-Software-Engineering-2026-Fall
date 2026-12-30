"""把工作区快照转成 L2 结构实体（节点 + 符号）。

输入 :class:`~ies.modules.project_understanding.snapshot.WorkspaceSnapshot`，
输出 :class:`ProjectNode` 与 :class:`ProjectSymbol` 列表，供仓储层落库。
路径统一使用正斜杠（快照约定），因此用 ``posixpath`` 处理。
"""

from __future__ import annotations

import hashlib
import posixpath
from dataclasses import asdict

from ies.l2.enums import NodeType, SymbolType
from ies.l2.models import ProjectNode, ProjectSymbol, utcnow_iso
from ies.modules.project_understanding.ast_utils import (
    SymbolInfo,
    parse_symbols,
    syntax_error,
)
from ies.modules.project_understanding.parsers import get_parser, language_for
from ies.modules.project_understanding.snapshot import WorkspaceSnapshot


def _node_id(snapshot_id: str, relative_path: str) -> str:
    return f"node:{snapshot_id}:{relative_path}"


def node_id_for(snapshot_id: str, relative_path: str) -> str:
    """节点 ID 的确定性构造（供 ``change_records`` 锚定文件节点复用）。"""
    return _node_id(snapshot_id, relative_path)


def _split_node_id(node_id: str) -> tuple[str, str]:
    """把 ``node:<snapshot_id>:<relative_path>`` 反解为 (snapshot_id, relative_path)。

    约定 ``snapshot_id`` 不含冒号；``relative_path`` 可含冒号，取第一个冒号后
    的第二段起全部内容。
    """
    if not node_id.startswith("node:"):
        raise ValueError(f"不是节点 ID：{node_id!r}")
    _, snapshot_id, relative_path = node_id.split(":", 2)
    return snapshot_id, relative_path


def snapshot_id_from_node_id(node_id: str) -> str:
    """从节点 ID 反解 snapshot_id。"""
    return _split_node_id(node_id)[0]


def relative_path_from_node_id(node_id: str) -> str:
    """从节点 ID 反解 relative_path。"""
    return _split_node_id(node_id)[1]


def run_snapshot_id(run_id: str, phase: str) -> str:
    """每次 Run 的 base/final 快照 ID（§5.14 Run 链式版本）。

    与早期的固定 ``snap-base``/``snap-final`` 不同，这里把 ``run_id`` 编入
    快照 ID，避免多轮实验复用同一 ``project_id`` 时 base/final 撞车（第二轮
    起 ``persist_snapshot`` 会因「快照已存在」抛 ValueError）。``phase`` 取值
    ``base`` / ``final``。
    """
    return f"snap-{run_id}-{phase}"


def live_snapshot_id(run_id: str) -> str:
    """运行中的 Live Structure 快照 ID（§5.14.3）。

    每次 Run 一个、内容随 Agent 写文件被反复覆盖（见
    ``L2Repository.replace_snapshot``），与 base/final 的不可变快照区分开，
    不进入基线 / 终态指针。
    """
    return f"snap-live-{run_id}"


def _symbol_id(snapshot_id: str, relative_path: str,
               qualified_name: str, start_line: int, start_col: int) -> str:
    """符号 ID 的确定性构造。

    必须带上 ``start_col``：同一文件同一行里出现同名符号（压缩/单行 JS、同一行
    多个箭头函数等）时，仅靠 ``start_line`` 会撞 UNIQUE 约束；列偏移保证每个
    命中位置唯一。``SymbolInfo.start_col`` 在 AST 与正则两条路径上都是 int。
    """
    return (f"sym:{snapshot_id}:{relative_path}:{qualified_name}:"
            f"{start_line}:{start_col}")


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _symbols_for_file(project_id: str, snapshot_id: str, relative_path: str,
                      file_node_id: str,
                      infos: list[SymbolInfo],
                      parser_name: str = "python_ast") -> list[ProjectSymbol]:
    """把单个代码文件的符号（SymbolInfo 列表）转为 L2 符号，方法挂到所属类的 symbol_id。"""
    symbols: list[ProjectSymbol] = []
    symbol_id_by_qname: dict[str, str] = {}
    for info in infos:
        sid = _symbol_id(snapshot_id, relative_path, info.qualified_name,
                         info.start_line, info.start_col)
        parent_sid = (symbol_id_by_qname.get(info.parent_qualified_name)
                      if info.parent_qualified_name else None)
        symbols.append(ProjectSymbol(
            symbol_id=sid,
            project_id=project_id,
            snapshot_id=snapshot_id,
            file_node_id=file_node_id,
            symbol_type=SymbolType(info.kind),
            name=info.name,
            qualified_name=info.qualified_name,
            parent_symbol_id=parent_sid,
            signature=info.signature,
            start_line=info.start_line,
            end_line=info.end_line,
            start_column=info.start_col,
            end_column=info.end_col,
            parser_name=parser_name,
        ))
        if info.kind == "CLASS":
            symbol_id_by_qname[info.qualified_name] = sid
    return symbols


def _parse_file(content: str, cache=None) -> tuple[str | None, dict | None, list[SymbolInfo]]:
    """解析单个 .py 文件，返回 (parser_status, metadata, symbols)。

    缓存非空时按 content_hash 复用上次解析结果（§5.13.4 Hash 缓存），跳过重复
    ``ast.parse``。缓存值形如 ``{"parser_status": …, "metadata": …, "symbols": [SymbolInfo 字典]}``。
    """
    content_hash = _sha256(content)
    if cache is not None:
        cached = cache.get(content_hash)
        if cached is not None:
            symbols = [SymbolInfo(**s) for s in cached.get("symbols", [])]
            return cached.get("parser_status"), cached.get("metadata"), symbols

    issue = syntax_error(content)
    if issue is not None:
        parser_status = "FAILED"
        metadata = {"syntax_error": {
            "line": issue.line, "col": issue.col, "msg": issue.msg,
        }}
        symbols: list[SymbolInfo] = []
    else:
        parser_status = "OK"
        metadata = None
        symbols = parse_symbols(content)

    if cache is not None:
        cache.put(content_hash, {
            "parser_status": parser_status,
            "metadata": metadata,
            "symbols": [asdict(s) for s in symbols],
        })
    return parser_status, metadata, symbols


def build_nodes_and_symbols(
    project_id: str,
    snapshot_id: str,
    workspace: WorkspaceSnapshot,
    root_name: str = "",
    cache=None,
) -> tuple[list[ProjectNode], list[ProjectSymbol]]:
    """把工作区快照展开为节点树 + 符号列表。

    节点树：ROOT → 目录（含 ``__init__.py`` 的标为 PACKAGE）→ 文件（代码文件标为
    MODULE，非代码文件标为 FILE）。符号来自各语言解析器的提取（Python 走 AST，
    其余语言走正则 best-effort）。返回 ``(nodes, symbols)``。
    """
    files = workspace.files
    now = utcnow_iso()

    # 含 __init__.py 的目录视为 Python 包
    package_dirs = {posixpath.dirname(p) for p in files
                    if posixpath.basename(p) == "__init__.py"}
    dirs: set[str] = set()
    for path in files:
        parts = path.split("/")
        for i in range(1, len(parts)):
            dirs.add("/".join(parts[:i]))

    root_id = _node_id(snapshot_id, "")
    nodes: list[ProjectNode] = [ProjectNode(
        node_id=root_id,
        project_id=project_id,
        snapshot_id=snapshot_id,
        node_type=NodeType.ROOT,
        name=root_name,
        relative_path="",
        created_at=now,
        updated_at=now,
    )]
    node_id_by_path: dict[str, str] = {"": root_id}

    for d in sorted(dirs):
        parent_path = posixpath.dirname(d)
        nid = _node_id(snapshot_id, d)
        nodes.append(ProjectNode(
            node_id=nid,
            project_id=project_id,
            snapshot_id=snapshot_id,
            node_type=NodeType.PACKAGE if d in package_dirs else NodeType.DIRECTORY,
            name=posixpath.basename(d),
            relative_path=d,
            parent_node_id=node_id_by_path[parent_path],
            created_at=now,
            updated_at=now,
        ))
        node_id_by_path[d] = nid

    symbols: list[ProjectSymbol] = []
    for path in sorted(files):
        content = files[path]
        parent_path = posixpath.dirname(path)
        parser = get_parser(path)
        language = language_for(path)
        parser_status: str | None = None
        metadata: dict | None = None
        file_symbols: list[SymbolInfo] = []
        parser_name: str | None = None
        if parser is not None:
            parser_name = parser.name
            if parser.name == "python_ast":
                # 阶段 C：语法错误显式记录（不吞掉解析失败，让有错误的文件仍留在结构里）。
                parser_status, metadata, file_symbols = _parse_file(content, cache)
            else:
                file_symbols = parser.parse(content).symbols
                parser_status = "OK"
        elif language is not None:
            # 代码文件但尚无解析器 → 显式标注，不误认为「没有结构」。
            parser_status = "UNSUPPORTED"
            metadata = {"unsupported_language": language}
        fnode = ProjectNode(
            node_id=_node_id(snapshot_id, path),
            project_id=project_id,
            snapshot_id=snapshot_id,
            node_type=NodeType.MODULE if language is not None else NodeType.FILE,
            name=posixpath.basename(path),
            relative_path=path,
            parent_node_id=node_id_by_path.get(parent_path, root_id),
            language=language,
            content_hash=_sha256(content),
            parser_status=parser_status,
            metadata=metadata,
            created_at=now,
            updated_at=now,
        )
        nodes.append(fnode)
        if file_symbols:
            symbols.extend(_symbols_for_file(
                project_id, snapshot_id, path, fnode.node_id, file_symbols,
                parser_name))

    return nodes, symbols
