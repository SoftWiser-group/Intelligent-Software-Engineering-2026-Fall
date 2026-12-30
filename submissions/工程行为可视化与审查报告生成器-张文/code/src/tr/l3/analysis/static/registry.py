"""静态规则注册表：rule_id → 检测器（§8.3）。

只做登记与按规则 ID 取用，不做检测逻辑。引擎通过 ``enabled`` 按启用清单筛出检测器；
用于独立验证「规则目录与检测器一一对应」（验收：规则有正负例）。
"""

from __future__ import annotations

from tr.l3.analysis.static.base import StaticDetector


class StaticRuleRegistry:
    def __init__(self) -> None:
        self._detectors: dict[str, StaticDetector] = {}

    def register(self, detector: StaticDetector) -> StaticDetector:
        self._detectors[detector.rule_id] = detector
        return detector

    def get(self, rule_id: str) -> StaticDetector | None:
        return self._detectors.get(rule_id)

    def rule_ids(self) -> list[str]:
        return sorted(self._detectors)

    def detectors(self) -> list[StaticDetector]:
        return list(self._detectors.values())

    def enabled(self, rule_ids: set[str]) -> list[StaticDetector]:
        return [d for d in self._detectors.values() if d.rule_id in rule_ids]
