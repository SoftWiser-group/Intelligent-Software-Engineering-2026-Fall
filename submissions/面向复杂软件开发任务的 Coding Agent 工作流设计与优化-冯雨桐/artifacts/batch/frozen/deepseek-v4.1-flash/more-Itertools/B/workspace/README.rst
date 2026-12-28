More Itertools
==============

``more-itertools`` is a library of iterator building blocks.  It extends
Python's standard :mod:`itertools` module with chunking, lookahead,
windowing, grouping, combinatoric, numeric, and stream-processing helpers.

Quick start
-----------

.. code-block:: python

   import more_itertools as mi

   list(mi.chunked('ABCDEF', 3))
   # [['A', 'B', 'C'], ['D', 'E', 'F']]

   list(mi.windowed([1, 2, 3, 4, 5], 3))
   # [(1, 2, 3), (2, 3, 4), (3, 4, 5)]

   peek = mi.peekable(['a', 'b'])
   peek.peek()       # 'a'
   next(peek)        # 'a'

All public helpers are available directly from ``more_itertools``:

.. code-block:: python

   from more_itertools import chunked, distinct_permutations, running_median

The companion :mod:`more_itertools.recipes` module contains the smaller,
stateless recipes.

Installation
------------

.. code-block:: console

   pip install .

The package supports Python 3.9 through 3.13.

License
-------

MIT
