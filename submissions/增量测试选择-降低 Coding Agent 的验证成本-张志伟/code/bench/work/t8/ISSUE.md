# Issue: cached durations ignore the unit

`faultlib.cache.parse_duration("5", "m")` returns `5.0` instead of `300.0` when
`parse_duration("5", "s")` ran earlier in the same process. The module-level
cache treats the unit as irrelevant; a cold call returns the right number.

Fix the implementation so cached values respect the unit. Do not change the
tests. Keep the fix minimal.
