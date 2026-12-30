# Issue: moving_average() returns wrong means

`faultlib.stats.moving_average(values, window)` is documented as the mean of
every full window over `values`. For `moving_average([1, 2, 3, 4, 5], 2)` the
returned numbers are not the window means: the window sum is rebuilt and is
divided by the wrong count.

Fix the implementation. Do not change the tests. Keep the fix minimal.
