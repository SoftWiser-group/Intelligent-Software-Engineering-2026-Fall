"""行为规则注册表：rule_id → 检测器（§9.3）。"""

from __future__ import annotations

from tr.l3.analysis.behavior.base import BehaviorDetector


class BehaviorRuleRegistry:
    def __init__(self) -> None:
        self._detectors: dict[str, BehaviorDetector] = {}

    def register(self, detector: BehaviorDetector) -> BehaviorDetector:
        self._detectors[detector.rule_id] = detector
        return detector

    def get(self, rule_id: str) -> BehaviorDetector | None:
        return self._detectors.get(rule_id)

    def rule_ids(self) -> list[str]:
        return sorted(self._detectors)

    def detectors(self) -> list[BehaviorDetector]:
        return list(self._detectors.values())

    def enabled(self, rule_ids: set[str]) -> list[BehaviorDetector]:
        return [d for d in self._detectors.values() if d.rule_id in rule_ids]
