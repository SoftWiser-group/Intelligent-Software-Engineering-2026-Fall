==============
More Itertools
==============

More routines for operating on iterables, beyond ``itertools``.

    >>> from more_itertools import chunked, windowed
    >>> list(chunked('ABCDEF', 3))
    [['A', 'B', 'C'], ['D', 'E', 'F']]
    >>> list(windowed([1, 2, 3, 4, 5], 3))
    [(1, 2, 3), (2, 3, 4), (3, 4, 5)]
