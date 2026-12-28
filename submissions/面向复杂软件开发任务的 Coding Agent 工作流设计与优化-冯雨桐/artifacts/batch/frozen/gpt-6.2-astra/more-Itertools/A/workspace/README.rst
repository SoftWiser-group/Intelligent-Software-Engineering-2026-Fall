More-Itertools
==============

More-Itertools 10.8.0 provides composable utilities for ordinary Python
iterables. It requires Python 3.9 or newer and uses the standard library at
runtime. Install the project with ``python -m pip install .``.

Chunking and windows
--------------------

>>> from more_itertools import chunked, windowed
>>> list(chunked('ABCDEF', 3))
[['A', 'B', 'C'], ['D', 'E', 'F']]
>>> list(windowed(range(1, 7), 3, fillvalue='!', step=2))
[(1, 2, 3), (3, 4, 5), (5, 6, '!')]
>>> list(windowed(map(sum, chunked(range(6), 2)), 2))
[(1, 5), (5, 9)]

``chunked`` reads one group per request. With ``strict=True``, requesting an
incomplete final group raises ``ValueError``. ``ichunked`` returns an iterator
for each group and caches its unread items when you request the next group.
``sliced`` preserves the input sequence's slice type. ``sliding_window``
emits only full windows, while ``windowed`` also supports padding and strides.

Preview and replay
------------------

>>> from more_itertools import peekable, seekable, spy
>>> p = peekable('BC')
>>> p.prepend('A')
>>> p.peek(), list(p)
('A', ['A', 'B', 'C'])
>>> head, replay = spy(iter('ABC'), 2)
>>> head, ''.join(replay)
(['A', 'B'], 'ABC')
>>> stream = seekable(range(5), maxlen=2)
>>> [next(stream) for _ in range(3)]
[0, 1, 2]
>>> stream.seek(0)
>>> next(stream)
1

A bounded ``seekable`` numbers positions from the oldest cached item.
Negative indexing of a ``peekable`` needs the remaining length and therefore
requires a finite source. Splitting a stream with ``unzip`` or ``distribute``
can buffer items when one output advances faster than the others.

Verification
------------

Run ``python -m unittest discover -s tests`` and ``python -m doctest README.rst``
from this directory. Run ``python -m examples.pipeline`` for a small working
pipeline. The optional ``dev`` extra includes the tools for building,
coverage, type checking and documentation. Build a distribution with
``flit build`` and the documentation with ``make -C docs html``.
