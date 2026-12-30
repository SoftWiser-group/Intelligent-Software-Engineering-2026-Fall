# Issue: month_range() drops the last month

`faultlib.dates.month_range(start, end)` is documented as returning the first day
of every month touched by `[start, end]`, inclusive. For example
`month_range(date(2024, 11, 15), date(2025, 2, 3))` must include
`2025-02-01`, but the last month is missing.

Fix the implementation. Do not change the tests. Keep the fix minimal.
