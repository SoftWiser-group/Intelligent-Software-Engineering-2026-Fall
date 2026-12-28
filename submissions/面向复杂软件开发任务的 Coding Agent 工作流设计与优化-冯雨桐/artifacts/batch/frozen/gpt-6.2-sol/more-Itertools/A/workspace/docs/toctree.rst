Using the toolkit
=================

Combine chunking and windowing to compare neighboring groups of data.

.. doctest::

   >>> from more_itertools import chunked, windowed
   >>> totals = map(sum, chunked(range(6), 2))
   >>> list(windowed(totals, 2))
   [(1, 5), (5, 9)]

Use ``peekable`` to preview or prepend data and ``seekable`` to replay
previously read data. Use ``spy`` to obtain a preview alongside an iterator
that includes the previewed items. A bounded ``seekable`` indexes from the
oldest cached item.

``windowed`` pads a short initial window or a partial final step. Use
``sliding_window`` when only complete windows are needed.
