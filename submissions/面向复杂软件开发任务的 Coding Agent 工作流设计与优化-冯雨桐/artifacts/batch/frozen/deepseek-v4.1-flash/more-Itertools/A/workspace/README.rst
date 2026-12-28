More-Itertools
==============

``more-itertools`` is a Python library that enhances the standard-library
``itertools`` module with more than one hundred iterator utilities.  It offers
memory-efficient tools for chunking, lookahead, sliding windows, grouping,
combinatorics, numerical operations, and much more.

Installation
------------

.. code-block:: console

   python -m pip install .

Quick start
-----------

.. code-block:: python

   import more_itertools as mi
   from more_itertools import recipes

   assert list(mi.chunked('ABCDEF', 3)) == [
       ['A', 'B', 'C'],
       ['D', 'E', 'F'],
   ]

   assert list(mi.windowed([1, 2, 3, 4, 5], 3)) == [
       (1, 2, 3),
       (2, 3, 4),
       (3, 4, 5),
   ]

   p = mi.peekable(['a', 'b'])
   assert p.peek() == 'a'
   assert next(p) == 'a'

   it = mi.seekable('abc')
   assert next(it) == 'a'
   it.seek(0)
   assert list(it) == ['a', 'b', 'c']

The package is split into two implementation modules:

* ``more_itertools.more`` contains stateful utilities and classes such as
  :class:`peekable`, :class:`seekable`, :func:`chunked`, and
  :func:`windowed`.
* ``more_itertools.recipes`` contains compact building blocks such as
  :func:`take`, :func:`pairwise`, :func:`sliding_window`, and
  :func:`grouper`.

Both namespaces are re-exported from ``more_itertools``.

Testing
-------

.. code-block:: console

   python -m unittest discover -s tests -v

License
-------

MIT.  See ``LICENSE``.
