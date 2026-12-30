# Issue: mean() crashes on an empty sequence

`faultlib.calc.mean([])` raises `ZeroDivisionError`, but the documented contract
(and the existing test suite) says an empty sequence has mean `0.0`.

Fix the implementation. Do not change the tests. Keep the fix minimal.
