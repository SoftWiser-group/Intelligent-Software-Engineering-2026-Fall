"""L2 SQLite 数据库：连接、PRAGMA 与 V1 schema。

schema 即《开发文档》§5.8.5 冻结的 V1 契约（八张表 + 索引）。SQLite 是 L2
的结构化索引与分析结果存储，L1 原始行为证据仍由 Evidence Manager 独立保存，
本模块不复制原始证据内容。
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

# V1 schema：八张表 + 索引，逐字对齐 §5.8.5。
SCHEMA = """
-- 1. Projects
CREATE TABLE IF NOT EXISTS projects (
    project_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    workspace_root TEXT NOT NULL,
    repository_uri TEXT,
    default_branch TEXT,
    current_snapshot_id TEXT,
    baseline_snapshot_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'ARCHIVED')),
    metadata_json TEXT
);

-- 2. Agent Runs
CREATE TABLE IF NOT EXISTS agent_runs (
    run_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    agent_type TEXT,
    adapter_type TEXT NOT NULL,
    adapter_version TEXT,
    external_run_id TEXT,
    session_id TEXT,
    base_snapshot_id TEXT,
    final_snapshot_id TEXT,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    status TEXT NOT NULL
        CHECK (status IN ('RUNNING', 'COMPLETED', 'FAILED', 'INTERRUPTED')),
    capabilities_json TEXT,
    metadata_json TEXT,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT
);

-- 3. Project Nodes
CREATE TABLE IF NOT EXISTS project_nodes (
    node_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    snapshot_id TEXT NOT NULL,
    parent_node_id TEXT,
    node_type TEXT NOT NULL
        CHECK (node_type IN ('ROOT', 'DIRECTORY', 'PACKAGE', 'MODULE', 'FILE')),
    name TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    language TEXT,
    content_hash TEXT,
    parser_status TEXT,
    is_deleted INTEGER NOT NULL DEFAULT 0 CHECK (is_deleted IN (0, 1)),
    metadata_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT,
    FOREIGN KEY (parent_node_id) REFERENCES project_nodes(node_id) ON DELETE RESTRICT,
    UNIQUE (project_id, snapshot_id, relative_path)
);

-- 4. Project Symbols
CREATE TABLE IF NOT EXISTS project_symbols (
    symbol_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    snapshot_id TEXT NOT NULL,
    file_node_id TEXT NOT NULL,
    parent_symbol_id TEXT,
    symbol_type TEXT NOT NULL
        CHECK (symbol_type IN ('CLASS', 'FUNCTION', 'METHOD')),
    name TEXT NOT NULL,
    qualified_name TEXT NOT NULL,
    signature TEXT,
    start_line INTEGER,
    end_line INTEGER,
    start_column INTEGER,
    end_column INTEGER,
    content_hash TEXT,
    parser_name TEXT,
    is_deleted INTEGER NOT NULL DEFAULT 0 CHECK (is_deleted IN (0, 1)),
    metadata_json TEXT,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT,
    FOREIGN KEY (file_node_id) REFERENCES project_nodes(node_id) ON DELETE RESTRICT,
    FOREIGN KEY (parent_symbol_id) REFERENCES project_symbols(symbol_id) ON DELETE RESTRICT
);

-- 5. Behavior Events
CREATE TABLE IF NOT EXISTS behavior_events (
    event_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    external_event_id TEXT,
    parent_event_id TEXT,
    operation_id TEXT,
    event_type TEXT NOT NULL,
    source_channel TEXT NOT NULL,
    actor TEXT,
    target_path TEXT,
    command TEXT,
    exit_code INTEGER,
    occurred_at TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    sequence_no INTEGER,
    raw_event_ref TEXT NOT NULL,
    payload_hash TEXT,
    trust_level TEXT,
    payload_json TEXT,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id) ON DELETE RESTRICT,
    FOREIGN KEY (parent_event_id) REFERENCES behavior_events(event_id) ON DELETE RESTRICT
);

-- 6. Change Records
CREATE TABLE IF NOT EXISTS change_records (
    change_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    node_id TEXT NOT NULL,
    event_id TEXT,
    change_type TEXT NOT NULL
        CHECK (change_type IN ('ADDED', 'MODIFIED', 'DELETED', 'RENAMED')),
    before_hash TEXT,
    after_hash TEXT,
    diff_ref TEXT,
    diff_hash TEXT,
    lines_added INTEGER NOT NULL DEFAULT 0,
    lines_deleted INTEGER NOT NULL DEFAULT 0,
    detected_by TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    fact_status TEXT NOT NULL
        CHECK (fact_status IN ('CONFIRMED', 'INCOMPLETE', 'UNRESOLVED')),
    metadata_json TEXT,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id) ON DELETE RESTRICT,
    FOREIGN KEY (node_id) REFERENCES project_nodes(node_id) ON DELETE RESTRICT,
    FOREIGN KEY (event_id) REFERENCES behavior_events(event_id) ON DELETE RESTRICT
);

-- 7. Mapping Records
CREATE TABLE IF NOT EXISTS mapping_records (
    mapping_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    source_event_id TEXT,
    source_change_id TEXT,
    source_symbol_id TEXT,
    target_node_id TEXT,
    target_symbol_id TEXT,
    mapping_type TEXT NOT NULL
        CHECK (mapping_type IN ('PHYSICAL', 'SEMANTIC', 'IMPACT')),
    relation_type TEXT NOT NULL,
    mapping_status TEXT NOT NULL
        CHECK (mapping_status IN ('CONFIRMED', 'INFERRED', 'UNRESOLVED', 'REJECTED')),
    confidence REAL CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    method TEXT NOT NULL CHECK (method IN ('AST', 'DIFF', 'RULE', 'LLM', 'HYBRID')),
    rationale TEXT,
    evidence_refs_json TEXT,
    model_version TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT,
    FOREIGN KEY (source_event_id) REFERENCES behavior_events(event_id) ON DELETE RESTRICT,
    FOREIGN KEY (source_change_id) REFERENCES change_records(change_id) ON DELETE RESTRICT,
    FOREIGN KEY (source_symbol_id) REFERENCES project_symbols(symbol_id) ON DELETE RESTRICT,
    FOREIGN KEY (target_node_id) REFERENCES project_nodes(node_id) ON DELETE RESTRICT,
    FOREIGN KEY (target_symbol_id) REFERENCES project_symbols(symbol_id) ON DELETE RESTRICT,
    CHECK ((source_event_id IS NOT NULL) + (source_change_id IS NOT NULL) + (source_symbol_id IS NOT NULL) = 1),
    CHECK ((target_node_id IS NOT NULL) + (target_symbol_id IS NOT NULL) = 1)
);

-- 8. Risk Records
CREATE TABLE IF NOT EXISTS risk_records (
    risk_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    run_id TEXT,
    change_id TEXT,
    node_id TEXT,
    symbol_id TEXT,
    risk_category TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('R1', 'R2', 'R3', 'R4')),
    status TEXT NOT NULL
        CHECK (status IN ('SUSPECTED', 'CONFIRMED', 'UNRESOLVED', 'REJECTED')),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    detection_method TEXT NOT NULL CHECK (detection_method IN ('RULE', 'LLM', 'HYBRID')),
    rule_id TEXT,
    confidence REAL CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    evidence_refs_json TEXT NOT NULL,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    resolved_at TEXT,
    review_note TEXT,
    dedup_key TEXT,
    metadata_json TEXT,
    FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id) ON DELETE RESTRICT,
    FOREIGN KEY (change_id) REFERENCES change_records(change_id) ON DELETE RESTRICT,
    FOREIGN KEY (node_id) REFERENCES project_nodes(node_id) ON DELETE RESTRICT,
    FOREIGN KEY (symbol_id) REFERENCES project_symbols(symbol_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_runs_project ON agent_runs(project_id, started_at);
CREATE INDEX IF NOT EXISTS idx_nodes_project_snapshot ON project_nodes(project_id, snapshot_id);
CREATE INDEX IF NOT EXISTS idx_symbols_file ON project_symbols(file_node_id, snapshot_id);
CREATE INDEX IF NOT EXISTS idx_events_run_time ON behavior_events(run_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_events_operation ON behavior_events(operation_id);
CREATE INDEX IF NOT EXISTS idx_changes_run ON change_records(run_id, observed_at);
CREATE INDEX IF NOT EXISTS idx_changes_node ON change_records(node_id);
CREATE INDEX IF NOT EXISTS idx_mapping_source_event ON mapping_records(source_event_id);
CREATE INDEX IF NOT EXISTS idx_mapping_source_change ON mapping_records(source_change_id);
CREATE INDEX IF NOT EXISTS idx_mapping_target_node ON mapping_records(target_node_id);
CREATE INDEX IF NOT EXISTS idx_mapping_target_symbol ON mapping_records(target_symbol_id);
CREATE INDEX IF NOT EXISTS idx_risks_project_status ON risk_records(project_id, status, severity);
CREATE INDEX IF NOT EXISTS idx_risks_dedup ON risk_records(project_id, dedup_key);
"""


class L2Database:
    """L2 SQLite 数据库：负责连接、PRAGMA 与 schema 初始化。

    连接模型（线程安全）：SQLite 连接对象不可跨线程共享——即便设
    ``check_same_thread=False``，同一连接被多线程交错使用仍会读到半成品事务
    （表现为偶发 ``None`` 行、状态枚举解析失败）。FastAPI 同步端点在线程池里
    并发执行，故改为每个线程各持一份连接，共享同一 WAL 数据库文件：写由
    ``busy_timeout`` 串行化，读在 WAL 下各自快照隔离，互不干扰。schema（含
    V1.1 迁移）只在首次连接时执行一次，用锁串行化。

    用法：:

        db = L2Database("data/l2/ies.sqlite")
        conn = db.connect()
        ...  # 读写（每个线程各自一份连接）
        db.close()
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._conns: dict[int, sqlite3.Connection] = {}
        self._lock = threading.Lock()
        self._initialized = False

    def _open(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # check_same_thread=False：连接由创建它的线程独占使用，关掉 Python 层的
        # 线程归属校验；真正的一致性靠“每线程一连接”保证，而非此开关。
        conn = sqlite3.connect(str(self.path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        # WAL：读写并发（前端读结构、后台持续记事件）。
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA synchronous = NORMAL")
        return conn

    def _init_schema(self, conn: sqlite3.Connection) -> None:
        conn.executescript(SCHEMA)
        # V1.1 迁移：老库的 projects 表缺 baseline_snapshot_id（§5.14），
        # ``CREATE TABLE IF NOT EXISTS`` 不会补列，这里按 PRAGMA table_info 判断
        # 后 ALTER 补列；新库由 SCHEMA 直接建出该列。
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(projects)")}
        if "baseline_snapshot_id" not in cols:
            conn.execute(
                "ALTER TABLE projects ADD COLUMN baseline_snapshot_id TEXT")
        conn.commit()

    def connect(self) -> sqlite3.Connection:
        """返回当前线程的连接（惰性建立）；首次连接时初始化 schema。"""
        tid = threading.get_ident()
        with self._lock:
            conn = self._conns.get(tid)
            if conn is None:
                conn = self._open()
                self._conns[tid] = conn
                if not self._initialized:
                    self._init_schema(conn)
                    self._initialized = True
            return conn

    def close(self) -> None:
        with self._lock:
            conns = list(self._conns.values())
            self._conns.clear()
        for conn in conns:
            conn.close()

    def __enter__(self) -> "L2Database":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
