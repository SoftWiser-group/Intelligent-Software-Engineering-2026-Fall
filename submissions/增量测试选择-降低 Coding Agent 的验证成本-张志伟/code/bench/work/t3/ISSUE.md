# Issue: truncate() mangles strings of exactly `limit` length

`faultlib.text.truncate("abcdef", 6)` returns `"abc..."` instead of `"abcdef"`.
The contract says a string whose length equals `limit` is returned unchanged.

Fix the implementation. Do not change the tests. Keep the fix minimal.
