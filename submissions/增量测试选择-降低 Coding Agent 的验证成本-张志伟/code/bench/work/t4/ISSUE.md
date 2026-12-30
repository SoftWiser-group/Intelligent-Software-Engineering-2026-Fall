# Issue: summarize() counts skipped tests as passed

`faultlib.report.summarize` is used by the release dashboard. For a run with one
passed and one skipped test it reports `passed=2, skipped=1`, but the three
counts must partition `total` and skipped tests are not passes.

Fix the implementation. Do not change the tests. Keep the fix minimal.
