# Issue: receipt rendering raises TypeError after a signature change

`faultlib.money.format_price(value, *, currency=...)` now takes `currency` as a
keyword-only argument. The three call sites in `faultlib/receipt.py` still pass
the currency positionally, so `line_item`, `receipt_total` and `discount_line`
raise TypeError.

Synchronise the call sites. Do not change the tests. Keep the fix minimal.
