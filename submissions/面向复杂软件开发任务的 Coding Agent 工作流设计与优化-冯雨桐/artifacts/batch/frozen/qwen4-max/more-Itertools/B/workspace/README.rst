==============
More-Itertools
==============

More-Itertools is a Python library aimed at enhancing Python iterators. It
extends the standard library's ``itertools`` module with powerful iterator
utility functions for grouping and chunking, lookahead and lookbehind,
sliding windows, selection, combinatorial mathematics, and more.

Installation
============

.. code-block:: sh

    pip install .

Usage
=====

Chunking large datasets:

.. code-block:: python

    >>> from more_itertools import chunked
    >>> list(chunked('ABCDEF', 3))
    [['A', 'B', 'C'], ['D', 'E', 'F']]

Sliding windows:

.. code-block:: python

    >>> from more_itertools import windowed
    >>> list(windowed([1, 2, 3, 4, 5], 3))
    [(1, 2, 3), (2, 3, 4), (3, 4, 5)]

Previewing iterators without consuming them:

.. code-block:: python

    >>> from more_itertools import peekable
    >>> p = peekable(['a', 'b'])
    >>> p.peek()
    'a'
    >>> next(p)
    'a'

All major functions are available from the unified API entry point:

.. code-block:: python

    import more_itertools as mi
    from more_itertools import recipes

Running the tests
=================

.. code-block:: sh

    python -m unittest discover -s tests -v
