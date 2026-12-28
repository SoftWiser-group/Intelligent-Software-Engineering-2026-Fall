"""Typed data models for Spec-or-Vibe live runs and evaluations."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float = 0.0

    def add(self, other: Usage) -> None:
        self.prompt_tokens += other.prompt_tokens
        self.completion_tokens += other.completion_tokens
        self.total_tokens += other.total_tokens
        self.reasoning_tokens += other.reasoning_tokens
        self.cost_usd = round(self.cost_usd + other.cost_usd, 8)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TurnTrace:
    stage: str
    role: str
    round_index: int
    wall_clock_sec: float
    prompt_excerpt: str
    response_text: str
    usage: Usage
    structured_output: Any = None
    error: str | None = None
    finish_reason: str | None = None
    max_tokens: int | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["usage"] = self.usage.to_dict()
        return d


@dataclass
class EvalResult:
    task_passed: bool
    passed_tests: int
    total_tests: int
    pass_rate: float
    failure_category: str
    failed_test_details: list[str] = field(default_factory=list)
    wall_clock_sec: float = 0.0
    case_results: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
