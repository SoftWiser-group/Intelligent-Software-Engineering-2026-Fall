More-Itertools
==============

More-Itertools extends Python's iterator toolkit with helpers for chunking,
lookahead, sliding windows, combinatorics, and stream processing. The package
requires Python 3.9 or later and uses only the standard library at runtime.

Install from the project directory with ``python -m pip install .``.

Chunking and windows
--------------------

``chunked`` groups records into lists. With ``strict=True``, a short final
chunk raises ``ValueError`` as the iterator is consumed.

>>> from more_itertools import chunked, windowed
>>> list(chunked('ABCDEF', 3))
[['A', 'B', 'C'], ['D', 'E', 'F']]

``windowed`` yields tuples. Use ``step`` to set the distance between windows
and ``fillvalue`` to pad a short window.

>>> list(windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2))
[(1, 2, 3), (3, 4, 5), (5, 6, '!')]

The functions can be combined without materializing the input first.

>>> chunk_totals = map(sum, chunked(iter(range(8)), 2))
>>> list(windowed(chunk_totals, 2))
[(1, 5), (5, 9), (9, 13)]

Lookahead and replay
--------------------

>>> from more_itertools import peekable, seekable, spy
>>> p = peekable(iter('abc'))
>>> p.peek(), p[1]
('a', 'b')
>>> p.prepend('!')
>>> ''.join(p)
'!abc'
>>> preview, source = spy(iter('abc'), 2)
>>> preview, ''.join(source)
(['a', 'b'], 'abc')
>>> source = seekable(iter('abc'))
>>> next(source), next(source)
('a', 'b')
>>> source.seek(0)
>>> ''.join(source)
'abc'

A ``seekable`` caches the items it reads. Pass ``maxlen`` to bound that cache.
Negative indexing on a ``peekable`` consumes and caches the remaining source.
``ichunked`` keeps chunks lazy and buffers unread items when the outer iterator
advances ahead of them.

Tests and examples
------------------

Run the test suite and the executable example from the project directory.

.. code-block:: console

   python -m unittest discover -s tests -v
   python -m doctest README.rst
   python -m examples.chunking_and_windows

Use ``tox`` to run these checks across installed Python 3.9–3.13 interpreters.
The documentation can be built with Sphinx and the ``docs`` extra on Python
3.11 or later.
