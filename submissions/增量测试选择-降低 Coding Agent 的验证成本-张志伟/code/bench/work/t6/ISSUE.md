# Issue: member discount is far too large

`faultlib.invoice.line_total()` applies the member benefit through
`faultlib.tax.apply_discount(..., member=True)`. The documented benefit is an
extra 5 percentage points off, but member invoices come out much cheaper than
that. Non-member totals are correct.

Fix the implementation. Do not change the tests. Keep the fix minimal.
