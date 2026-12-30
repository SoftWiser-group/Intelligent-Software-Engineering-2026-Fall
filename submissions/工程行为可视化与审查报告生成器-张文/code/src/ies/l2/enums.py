"""L2 持久化层的受控词表。

取值与《开发文档》§5.8 的 DDL ``CHECK`` 约束一一对应，作为应用层校验；
数据库层的 ``CHECK`` 是最终兜底，应用层枚举用于在写入前尽早发现非法值。
"""

from enum import StrEnum


class ProjectStatus(StrEnum):
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


class RunStatus(StrEnum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    INTERRUPTED = "INTERRUPTED"


class NodeType(StrEnum):
    """项目结构节点类型（文件系统层：根/目录/包/模块/文件）。"""

    ROOT = "ROOT"
    DIRECTORY = "DIRECTORY"
    PACKAGE = "PACKAGE"
    MODULE = "MODULE"
    FILE = "FILE"


class SymbolType(StrEnum):
    """代码符号类型（语义层：类/函数/方法）。"""

    CLASS = "CLASS"
    FUNCTION = "FUNCTION"
    METHOD = "METHOD"


class SourceChannel(StrEnum):
    """行为事件来源通道（对应 §5.8 的 ``source_channel``）。

    与 :class:`ies.core.enums.EventSourceType` 一一对应，另加 ``AGENT``
    （Agent 自报，仅经 Agent Adapter 摄入；L1 独立采集不会标记为该通道）。
    这条通道维度是「事实由谁观测」，必须保留，不能把 Agent 自报与 IES
    独立观察混为一谈。
    """

    HOST = "HOST"
    TOOL_RUNTIME = "TOOL_RUNTIME"
    FILESYSTEM = "FILESYSTEM"
    GIT = "GIT"
    PROCESS = "PROCESS"
    TEST_RUNNER = "TEST_RUNNER"
    AGENT = "AGENT"


class ChangeType(StrEnum):
    """文件修改类型（对应 §5.8 ``change_records.change_type``）。"""

    ADDED = "ADDED"
    MODIFIED = "MODIFIED"
    DELETED = "DELETED"
    RENAMED = "RENAMED"


class DetectedBy(StrEnum):
    """修改事实的检测通道（谁观察到这次修改）。"""

    GIT_DIFF = "GIT_DIFF"
    FILESYSTEM = "FILESYSTEM"
    SNAPSHOT_COMPARE = "SNAPSHOT_COMPARE"


class FactStatus(StrEnum):
    """修改事实的状态（对应 §5.8 ``change_records.fact_status``）。

    快照差分 / Git diff 能确定的修改标 CONFIRMED；仅凭部分证据或需进一步
    核实的标 INCOMPLETE / UNRESOLVED。
    """

    CONFIRMED = "CONFIRMED"
    INCOMPLETE = "INCOMPLETE"
    UNRESOLVED = "UNRESOLVED"


class MappingType(StrEnum):
    """关联类型（对应 §5.8 ``mapping_records.mapping_type``）。

    - ``PHYSICAL``：程序依据 Diff / AST / 文件路径确定的实际修改关系。
    - ``SEMANTIC``：LLM 推断的业务归属 / 修改目的。
    - ``IMPACT``：静态依赖 + 语义推断的潜在影响。
    """

    PHYSICAL = "PHYSICAL"
    SEMANTIC = "SEMANTIC"
    IMPACT = "IMPACT"


class MappingStatus(StrEnum):
    """关联状态（对应 §5.8 ``mapping_records.mapping_status``）。

    ``CONFIRMED`` 与 ``INFERRED`` 必须区分；``confidence`` 不能替代证据。
    """

    CONFIRMED = "CONFIRMED"
    INFERRED = "INFERRED"
    UNRESOLVED = "UNRESOLVED"
    REJECTED = "REJECTED"


class MappingMethod(StrEnum):
    """关联判定方法（对应 §5.8 ``mapping_records.method``）。"""

    AST = "AST"
    DIFF = "DIFF"
    RULE = "RULE"
    LLM = "LLM"
    HYBRID = "HYBRID"


class RiskSeverity(StrEnum):
    """风险等级（对应 §5.6 四级风险标记与 §5.8 ``risk_records.severity``）。

    R1 信息级（最轻）→ R4 严重风险（最重）。与 M1 的 ``ies.core.enums.Severity``
    （``INFO / LOW / MEDIUM / HIGH / CRITICAL``）是**两套独立枚举、不共用**：前者
    描述单条行为或采集发现的严重程度，后者描述工程风险等级，二者不做一一对应。
    后续需要跨层联动时，通过独立的 Severity Mapping / Adapter 按风险规则、证据与
    影响范围转换。
    """

    R1 = "R1"
    R2 = "R2"
    R3 = "R3"
    R4 = "R4"


class RiskStatus(StrEnum):
    """风险状态（对应 §5.8 ``risk_records.status``）。"""

    SUSPECTED = "SUSPECTED"
    CONFIRMED = "CONFIRMED"
    UNRESOLVED = "UNRESOLVED"
    REJECTED = "REJECTED"


class RiskCategory(StrEnum):
    """风险类别（对应 §5.6 定义的六类风险，DDL 未加 CHECK，此处作应用层校验）。

    决策（暂不扩展）：当前 L2 只实现文件级 / 行为级规则，尚未实现符号级语义
    风险分析，故**维持六类**、不新增第七类 ``DATA_INTEGRITY``（如「删除
    ``delete_task`` 后遗留关联数据」暂不承诺为独立类别）。待实现符号级语义分析
    后，先检查现有六类是否已覆盖，再决定归入哪类或新增类别——避免过早扩充枚举。
    """

    WRONG_TARGET = "WRONG_TARGET"
    OVER_SCOPE = "OVER_SCOPE"
    DESTRUCTIVE_ACTION = "DESTRUCTIVE_ACTION"
    PERMISSION_VIOLATION = "PERMISSION_VIOLATION"
    ABNORMAL_BEHAVIOR = "ABNORMAL_BEHAVIOR"
    ENVIRONMENT_RISK = "ENVIRONMENT_RISK"


class DetectionMethod(StrEnum):
    """风险检测方法（对应 §5.8 ``risk_records.detection_method``）。"""

    RULE = "RULE"
    LLM = "LLM"
    HYBRID = "HYBRID"
