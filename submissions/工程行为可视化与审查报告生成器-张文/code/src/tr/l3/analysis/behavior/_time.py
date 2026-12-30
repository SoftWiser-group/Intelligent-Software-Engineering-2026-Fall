"""时间解析与滑动窗口计数（§9.5）。

事件 ``occurred_at`` / ``observed_at`` 为 ISO-8601 字符串；阈值检测需按时间窗口
统计。解析失败（格式异常）按时间轴最前处理，不抛异常、不影响其它规则。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Callable, Iterable


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _ts(ts_fn: Callable[[Any], str | None], item: Any) -> datetime:
    return parse_ts(ts_fn(item)) or datetime.min


def max_window_count(
    items: Iterable[Any],
    ts_fn: Callable[[Any], str | None],
    window_seconds: int,
) -> int:
    """返回任一时间窗口（window_seconds）内落入的最大条目数（§9.5 滑动窗口）。

    时间轴排序后双指针扫描，O(n log n)。窗口为左闭右开 ``[t, t + window)``。
    """
    times = sorted(_ts(ts_fn, x) for x in items)
    left = 0
    best = 0
    window = timedelta(seconds=window_seconds)
    for right, t in enumerate(times):
        while t - times[left] >= window:
            left += 1
        best = max(best, right - left + 1)
    return best
