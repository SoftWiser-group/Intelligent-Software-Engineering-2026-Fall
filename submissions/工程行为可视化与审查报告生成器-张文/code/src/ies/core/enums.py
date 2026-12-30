"""IES 核心数据协议的共享枚举与受控词表。

这些枚举定义了六个核心数据对象（Event / Context / Evidence / Finding /
Decision / Operation）以及 Span / Artifact 中使用的**封闭取值集**。集中定义
的目的：让 ``Finding.recommendation`` 与 ``Decision.action`` 等复用同一套
取值，避免各处各自硬编码字符串。

.. note::
    ``EventType`` 与 ``OperationType`` 例外：``event_type`` 与
    ``operation_type`` 字段设计为开放的 ``str``（见 events.Event 与
    operations.Operation），以支持未来扩展而不破坏协议结构。这两个枚举仅
    作为已知取值的参考表，用于示例数据与测试，不在模型中强制校验。
"""

from enum import StrEnum


class Module(StrEnum):
    """监督模块标识。

    IES 采用双核心监督架构：

    - ``OPERATIONAL_MONITORING``：M1 行为监督，基于独立采集的真实行为事实。
    - ``PROJECT_UNDERSTANDING``：M2 项目结构理解，基于工作区快照的静态事实。
    """

    OPERATIONAL_MONITORING = "operational_monitoring"
    PROJECT_UNDERSTANDING = "project_understanding"


class Severity(StrEnum):
    """Finding 严重程度。"""

    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class FindingStatus(StrEnum):
    """Finding 生命周期状态。"""

    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"


class Action(StrEnum):
    """监督动作（Decision.action 与 Finding.recommendation 共用）。"""

    CONTINUE = "CONTINUE"
    NOTIFY = "NOTIFY"
    REQUEST_EVIDENCE = "REQUEST_EVIDENCE"
    REQUEST_REVISION = "REQUEST_REVISION"
    REQUEST_APPROVAL = "REQUEST_APPROVAL"
    BLOCK = "BLOCK"
    ESCALATE = "ESCALATE"


class DecisionStatus(StrEnum):
    """Decision 生命周期状态。"""

    PENDING = "PENDING"
    DELIVERED = "DELIVERED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    EXECUTED = "EXECUTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    FAILED = "FAILED"


class SpanType(StrEnum):
    """Span 类型（执行单元的种类）。"""

    AGENT_TASK = "AGENT_TASK"
    LLM_CALL = "LLM_CALL"
    TOOL_CALL = "TOOL_CALL"
    PLANNING = "PLANNING"
    CODE_EDIT = "CODE_EDIT"
    TEST_EXECUTION = "TEST_EXECUTION"


class SpanStatus(StrEnum):
    """Span 状态。"""

    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class EvidenceType(StrEnum):
    """证据类型。"""

    CODE = "CODE"
    DIFF = "DIFF"
    EVENT = "EVENT"
    COMMAND_RESULT = "COMMAND_RESULT"
    TEST_RESULT = "TEST_RESULT"
    MODEL_OUTPUT = "MODEL_OUTPUT"
    PROJECT_STRUCTURE = "PROJECT_STRUCTURE"
    EXTERNAL_REFERENCE = "EXTERNAL_REFERENCE"


class EvidenceSourceType(StrEnum):
    """证据来源类型（谁提供的证据）。"""

    HOST = "HOST"
    AGENT = "AGENT"
    IES = "IES"
    EXTERNAL = "EXTERNAL"


class TrustLevel(StrEnum):
    """证据可信等级（表达来源与验证程度，而非「谁一定可信」）。

    - ``DIRECT``：直接执行证据（如 Host 实际运行测试得到的退出码）。
    - ``DERIVED``：派生证据（静态分析 / Diff 计算产生）。
    - ``TRANSCRIBED``：转述证据（Host/Agent 转述他人结果，非独立验证）。
    - ``CLAIM``：声明（Agent 自称成功，未独立验证）。
    """

    DIRECT = "DIRECT"
    DERIVED = "DERIVED"
    TRANSCRIBED = "TRANSCRIBED"
    CLAIM = "CLAIM"


class EventSourceType(StrEnum):
    """事件采集通道（均为 IES 独立采集，不依赖被监督项目的自我报告）。

    对应《开发文档》§4.3 的采集通道：文件系统 / Git / 进程 / 宿主·工具运行时 /
    测试运行器。事件来源必须由实际采集通道标记，不能相信被监督项目自报的来源。
    """

    HOST = "HOST"
    TOOL_RUNTIME = "TOOL_RUNTIME"
    FILESYSTEM = "FILESYSTEM"
    GIT = "GIT"
    PROCESS = "PROCESS"
    TEST_RUNNER = "TEST_RUNNER"


class OperationStatus(StrEnum):
    """Operation 生命周期状态（proposed → approved / executed / rejected / expired）。"""

    PROPOSED = "proposed"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ArtifactType(StrEnum):
    """分析产物类型（M2 Project Understanding 输出）。"""

    PROJECT_STRUCTURE = "PROJECT_STRUCTURE"
    DEPENDENCY_GRAPH = "DEPENDENCY_GRAPH"
    CALL_GRAPH = "CALL_GRAPH"
    UML_DIAGRAM = "UML_DIAGRAM"
    CODE_SNIPPET = "CODE_SNIPPET"
    CHANGE_SUMMARY = "CHANGE_SUMMARY"


class OperationType(StrEnum):
    """操作类型参考表（Operation.operation_type 为开放的 str，本枚举仅作参考）。"""

    FILE_READ = "file_read"
    FILE_WRITE = "file_write"
    FILE_DELETE = "file_delete"
    COMMAND_EXEC = "command_exec"
    TOOL_CALL = "tool_call"
    GIT_OPERATION = "git_operation"
    NETWORK_REQUEST = "network_request"


class EventType(StrEnum):
    """事件类型参考表（两级分类：lifecycle / behavior）。"""

    # Lifecycle
    TASK_STARTED = "task.started"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"
    AGENT_STARTED = "agent.started"
    AGENT_STOPPED = "agent.stopped"
    AGENT_STATE_CHANGED = "agent.state_changed"

    # Behavior（行为事实）
    FILE_READ = "file.read"
    FILE_CREATED = "file.created"
    FILE_MODIFIED = "file.modified"
    FILE_DELETED = "file.deleted"
    FILE_MOVED = "file.moved"
    COMMAND_REQUESTED = "command.requested"
    COMMAND_EXECUTED = "command.executed"
    COMMAND_FAILED = "command.failed"
    TOOL_CALLED = "tool.called"
    TOOL_COMPLETED = "tool.completed"
    TOOL_FAILED = "tool.failed"
    TOOL_CALL_STARTED = "tool.call_started"
    TOOL_CALL_COMPLETED = "tool.call_completed"
    TEST_COMPLETED = "test.completed"
    GIT_CHANGED = "git.changed"
    GIT_COMMIT_CREATED = "git.commit_created"
    GIT_BRANCH_CHANGED = "git.branch_changed"
    GIT_STATUS_CHANGED = "git.status_changed"
    NETWORK_REQUESTED = "network.requested"
    PROCESS_STARTED = "process.started"
    PROCESS_EXITED = "process.exited"
    ENVIRONMENT_CHANGED = "environment.changed"


class GapType(StrEnum):
    """证据缺口类别：采集通道无法观测或只能推断的情况。

    - ``TRANSIENT_EVENT``：创建后又删除等瞬时操作，最终状态不可见。
    - ``UNOBSERVABLE``：采集通道看不到（如无监听能力的进程级事件）。
    - ``PLATFORM_GAP``：当前平台不支持（Windows 无 /proc 等）。
    - ``STATE_INFERRED``：只能从前/后快照差分推导，非直接观察。
    - ``SOURCE_MISSING``：通道应可用但未返回数据。
    """

    TRANSIENT_EVENT = "transient_event"
    UNOBSERVABLE = "unobservable"
    PLATFORM_GAP = "platform_gap"
    STATE_INFERRED = "state_inferred"
    SOURCE_MISSING = "source_missing"
