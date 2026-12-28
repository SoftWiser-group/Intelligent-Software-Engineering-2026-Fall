More-Itertools
==============

More-Itertools provides composable iterator helpers for chunking, splitting,
lookahead, replay, and sliding windows. It also includes selection, sampling,
combinatorics, and numerical recipes. It requires Python 3.9 or newer and
uses only the standard library at runtime.

Install from the project directory with ``python -m pip install .``.

Examples
--------

``chunked`` yields lists. ``windowed`` yields tuples. Both accept iterators,
so you can pass the output of one directly to the other.

>>> from more_itertools import chunked, windowed
>>> list(chunked('ABCDEF', 3))
[['A', 'B', 'C'], ['D', 'E', 'F']]
>>> list(windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2))
[(1, 2, 3), (3, 4, 5), (5, 6, '!')]
>>> list(windowed(map(sum, chunked(range(6), 2)), 2))
[(1, 5), (5, 9)]

Use ``ichunked`` to get child iterators and ``sliding_window`` to get only
complete windows. Use ``peekable`` to preview the next item and ``seekable``
to replay cached items. Setting ``maxlen`` bounds the replay cache.

Tests
-----

Run ``python -m unittest discover -s tests`` from the project directory.
