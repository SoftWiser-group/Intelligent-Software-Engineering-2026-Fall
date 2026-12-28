API guide
=========

Import public operations from ``more_itertools``. The ``more`` and ``recipes``
modules provide the two aggregate interfaces. Public typing stubs ship in the
wheel. Most transformations accept a one-shot iterable and return an iterator.

Grouping and lookahead
----------------------

``chunked`` produces lists and ``sliced`` returns slices in the input sequence's
own type. Both support strict tail validation. ``ichunked`` assigns each item
to one child iterator. Reading children in order limits buffering. Reading the
parent ahead buffers the unread portions of earlier children.

``peekable`` retains items previewed by peek or indexing. A negative index
may require reading to the end. ``seekable`` keeps a live cache view and
accepts ``maxlen`` to bound history. After eviction, index zero identifies
the oldest retained item. ``spy`` returns both a preview list and a replay
iterator.

Windows and enhancement
-----------------------

``windowed`` produces stepped tuples with optional padding. ``sliding_window``,
``pairwise``, and ``triplewise`` produce full windows. ``adjacent`` annotates
values near predicate matches. ``padded`` and ``repeat_last`` can extend a
finite source indefinitely. Use ``take`` to bound the output.

Combining, selecting, and summarizing
-------------------------------------

``interleave_longest`` visits the sources in turns until all are exhausted.
``unique_everseen`` retains the first item for each key. ``first``, ``last``,
and ``nth_or_last`` accept a default for empty input. ``groupby_transform``
works on adjacent runs. ``map_reduce`` gathers all values by category before
performing its reduction.

Combinatorics and mathematics
-----------------------------

``nth_combination`` and ``combination_index`` translate between tuples and
positions in itertools order. Product, permutation, and replacement-combination
variants follow the same convention. ``derangements`` uses input positions to
identify fixed points. ``distinct_permutations`` accounts for repeated values.

``running_median`` maintains heaps for an unbounded prefix and a sorted window
for bounded history. Other numeric recipes include prime factorization,
polynomial arithmetic, matrix multiplication, and discrete Fourier transforms.

Wrapping and cleanup
--------------------

``with_iter`` enters a resource's context when iteration begins. Exhaust the
iterator or call its ``close()`` method to release the resource. ``callback_iter``
runs the producer in a thread and yields its callback arguments. Read ``result``
after completion for the return value or producer exception. Context exit stops
a producer cooperatively at its next callback and joins the worker.

Reference
---------

.. automodule:: more_itertools.more
   :members:
   :imported-members:
   :undoc-members:

.. automodule:: more_itertools.recipes
   :members:
   :imported-members:
   :undoc-members:
