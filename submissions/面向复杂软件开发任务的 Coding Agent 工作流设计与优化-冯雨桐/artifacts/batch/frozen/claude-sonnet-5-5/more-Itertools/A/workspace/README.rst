============
More Itertools
============

Python's ``itertools`` library is a gem - you can compose elegant solutions
for a variety of problems with the functions it provides. ``more-itertools``
extends it with more than 100 additional building blocks.

Getting started
===============

.. code-block:: shell

    pip install more-itertools

.. code-block:: python

    >>> from more_itertools import chunked, windowed, peekable
    >>> list(chunked('ABCDEF', 3))
    [['A', 'B', 'C'], ['D', 'E', 'F']]
    >>> list(windowed([1, 2, 3, 4, 5], 3))
    [(1, 2, 3), (2, 3, 4), (3, 4, 5)]
    >>> p = peekable(['a', 'b'])
    >>> p.peek()
    'a'

Functions are grouped by purpose: grouping (``chunked``, ``ichunked``,
``sliced``, ``split_at``), lookahead and lookbehind (``peekable``,
``seekable``, ``spy``), windowing (``windowed``, ``pairwise``,
``triplewise``), augmenting, combining, summarizing, selecting,
combinatorics, wrapping and math (see ``docs/api.rst``).

Testing
=======

.. code-block:: shell

    python -m unittest discover -s tests
    python -m doctest more_itertools/more.py more_itertools/recipes.py
