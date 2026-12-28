More-Itertools
==============

Iterator tools for Python 3.9 and later. Install from this directory with
``python -m pip install .``.

Chunk a stream into lists, or slide overlapping tuples across it.

>>> from more_itertools import chunked, windowed
>>> list(chunked('ABCDEF', 3))
[['A', 'B', 'C'], ['D', 'E', 'F']]
>>> list(windowed(range(1, 7), 3, fillvalue='!', step=2))
[(1, 2, 3), (3, 4, 5), (5, 6, '!')]

Compose the operations directly over a one-shot source.

>>> sums = map(sum, chunked(iter(range(1, 7)), 2))
>>> list(windowed(sums, 2))
[(3, 7), (7, 11)]

Merge streams of different lengths and keep the first spelling of each key.

>>> from more_itertools import interleave_longest, unique_everseen
>>> list(unique_everseen(interleave_longest('AbcD', 'aE'), str.lower))
['A', 'b', 'E', 'c', 'D']

Use ``python tools/regress.py`` to build a wheel in ``dist``, install it into a
temporary directory, and run the unittest and README examples against that
installation. The script uses local build tools and disables package indexes.
For a source-only test run, use ``python -m unittest discover -s tests``.

See ``docs/api.rst`` for a guide to the interfaces and their memory behavior.
