"""验证证据适用性数据模型（开发文档 §10，★ P5）。

验证分析器与普通测试 PASS/FAIL 分离（§10）：一次测试的运行结果（``outcome``）与
「该结果当前是否仍适用」（``applicability``）是两件事。``applicability`` 四态见
§10.2，``VALID`` **不等于**「测试覆盖充分 / 代码无缺陷」，仅表示当前可见证据未发现
该结果已过期。
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from tr.l3.models.finding import EvidenceRef


class TestOutcome(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    ERROR = "ERROR"
    UNKNOWN = "UNKNOWN"


class Applicability(StrEnum):
    """测试结果适用性四态（§10.2）。"""

    VALID = "VALID"
    STALE = "STALE"
    UNCERTAIN = "UNCERTAIN"
    UNAVAILABLE = "UNAVAILABLE"


class TestResult(BaseModel):
    """一次测试执行的结果及其适用性判定（§10.1）。"""

    model_config = ConfigDict(extra="forbid")

    test_id: str
    run_id: str

    command: str | None = None
    started_at: str | None = None
    finished_at: str | None = None

    outcome: TestOutcome
    exit_code: int | None = None

    affected_files: list[str] = Field(default_factory=list)
    snapshot_binding: str | None = None

    applicability: Applicability
    applicability_reason: str

    evidence_refs: list[EvidenceRef] = Field(default_factory=list)
