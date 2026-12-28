"""Extensions of the standard library's itertools module: grouping and
chunking, lookahead and lookbehind, windows, splitting, grouping helpers,
and selection utilities.
"""

import cmath
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from functools import partial, reduce, wraps
from heapq import heappush, heapreplace
from itertools import (
    chain,
    combinations,
    count,
    groupby,
    islice,
    repeat,
    tee,
    zip_longest,
)
from math import ceil, comb, exp, floor, fsum, log, perm, pi
from operator import itemgetter, mul
from queue import Empty, Queue
from random import random, randrange, shuffle
from time import monotonic
from typing import (
    Any,
    Callable,
    Iterator,
    Protocol,
    TypeVar,
    Union,
)

from .recipes import (
    _primes_below_211,
    all_equal,
    consume,
    is_prime,
    sieve,
    take,
)

__version__ = '10.8.0'

__all__ = [
    'AbortThread',
    'SequenceView',
    'adjacent',
    'all_unique',
    'always_iterable',
    'always_reversible',
    'argmax',
    'argmin',
    'bucket',
    'callback_iter',
    'chunked',
    'chunked_even',
    'circular_shifts',
    'classify_unique',
    'collapse',
    'consecutive_groups',
    'constrained_batches',
    'consumer',
    'count_cycle',
    'countable',
    'derangements',
    'distinct_combinations',
    'distinct_permutations',
    'distribute',
    'divide',
    'dft',
    'doublestarmap',
    'duplicates_everseen',
    'duplicates_justseen',
    'exactly_n',
    'extract',
    'filter_except',
    'filter_map',
    'first',
    'gray_product',
    'groupby_transform',
    'ichunked',
    'idft',
    'iequals',
    'ilen',
    'interleave',
    'interleave_evenly',
    'interleave_longest',
    'interleave_randomly',
    'intersperse',
    'is_sorted',
    'islice_extended',
    'iter_suppress',
    'join_mappings',
    'last',
    'locate',
    'longest_common_prefix',
    'lstrip',
    'make_decorator',
    'map_except',
    'map_if',
    'map_reduce',
    'mark_ends',
    'minmax',
    'nth_or_last',
    'nth_permutation',
    'nth_prime',
    'nth_product',
    'nth_combination_with_replacement',
    'numeric_range',
    'one',
    'outer_product',
    'padded',
    'partial_product',
    'partitions',
    'peekable',
    'permutation_index',
    'powerset_of_sets',
    'product_index',
    'raise_',
    'repeat_each',
    'repeat_last',
    'rlocate',
    'rstrip',
    'run_length',
    'sample',
    'seekable',
    'set_partitions',
    'set_partitions_helper',
    'side_effect',
    'sliced',
    'sort_together',
    'split_after',
    'split_at',
    'split_before',
    'split_into',
    'split_when',
    'spy',
    'stagger',
    'strictly_n',
    'strip',
    'substrings',
    'substrings_indexes',
    'takewhile_inclusive',
    'time_limited',
    'unique_in_window',
    'unique_to_each',
    'unzip',
    'value_chain',
    'windowed',
    'windowed_complete',
    'with_iter',
    'zip_broadcast',
    'zip_offset',
    'combination_index',
    'combination_with_replacement_index',
]

_marker = object()

_T = TypeVar('_T')
_T1 = TypeVar('_T1')
_T2 = TypeVar('_T2')
_U = TypeVar('_U')
_V = TypeVar('_V')
_W = TypeVar('_W')
_T_co = TypeVar('_T_co', covariant=True)
_GenFn = TypeVar('_GenFn', bound=Callable[..., Iterator[Any]])
_Raisable = Union[type, BaseException]


class _SizedIterable(Protocol[_T_co]):
    def __len__(self): ...

    def __iter__(self): ...


class _SizedReversible(Protocol[_T_co]):
    def __len__(self): ...

    def __reversed__(self): ...


class _SupportsSlicing(Protocol[_T_co]):
    def __getitem__(self, __k: slice) -> _T_co: ...


class _SupportsLessThan(Protocol):
    def __lt__(self, __other: Any) -> bool: ...


_SupportsLessThanT = TypeVar('_SupportsLessThanT', bound=_SupportsLessThan)


def chunked(iterable, n, strict=False):
    """Break *iterable* into lists of length *n*:

        >>> list(chunked([1, 2, 3, 4, 5, 6], 3))
        [[1, 2, 3], [4, 5, 6]]

    By the default, the last yielded list will have fewer than *n* elements
    if the length of *iterable* is not divisible by *n*:

        >>> list(chunked([1, 2, 3, 4, 5, 6, 7, 8], 3))
        [[1, 2, 3], [4, 5, 6], [7, 8]]

    To use a fill-in value instead, see the :func:`grouper` recipe.

    If the length of *iterable* is not divisible by *n* and *strict* is
    ``True``, then ``ValueError`` will be raised before the last
    list is yielded.
    """
    iterator = iter(partial(take, n, iter(iterable)), [])
    if strict:
        if n is None:
            raise ValueError('n must not be None when using strict mode.')

        def ret():
            for chunk in iterator:
                if len(chunk) != n:
                    raise ValueError('iterable is not divisible by n.')
                yield chunk

        return ret()
    else:
        return iterator


def first(iterable, default=_marker):
    """Return the first item of *iterable*, or *default* if *iterable* is
    empty.

        >>> first([0, 1, 2, 3])
        0
        >>> first([], 'some default')
        'some default'

    If *default* is not provided and there are no items in the iterable,
    raise ``ValueError``.
    """
    try:
        return next(iter(iterable))
    except StopIteration as e:
        if default is _marker:
            raise ValueError(
                'first() was called on an empty iterable, and no '
                'default value was provided.'
            ) from e
        return default


def last(iterable, default=_marker):
    """Return the last item of *iterable*, or *default* if *iterable* is
    empty.

        >>> last([0, 1, 2, 3])
        3
        >>> last([], 'some default')
        'some default'

    If *default* is not provided and there are no items in the iterable,
    raise ``ValueError``.
    """
    try:
        if isinstance(iterable, Sequence):
            return iterable[-1]
        # Work around https://bugs.python.org/issue38525
        return deque(iterable, maxlen=1)[0]
    except (IndexError, StopIteration, TypeError):
        if default is _marker:
            raise ValueError(
                'last() was called on an empty iterable, and no default '
                'value was provided.'
            )
        return default


def nth_or_last(iterable, n, default=_marker):
    """Return the nth or the last item of *iterable*,
    or *default* if *iterable* is empty.

        >>> nth_or_last([0, 1, 2, 3], 2)
        2
        >>> nth_or_last([0, 1], 2)
        1
        >>> nth_or_last([], 0, 'some default')
        'some default'

    If *default* is not provided and there are no items in the iterable,
    raise ``ValueError``.
    """
    return last(islice(iterable, n + 1), default=default)


def one(iterable, too_short=None, too_long=None):
    """Return the first item from *iterable*, which is expected to contain
    only that item. Raise an exception if *iterable* is empty or has more
    than one item.

        >>> one([42])
        42

    If *iterable* is empty, ``ValueError`` will be raised. You may specify a
    different exception with the *too_short* keyword. Similarly, if
    *iterable* contains more than one item, ``ValueError`` will be raised,
    or *too_long* may be supplied.

    Note that :func:`one` attempts to advance *iterable* twice to ensure
    there is only one item. See :func:`spy` or :func:`peekable` to check
    iterable contents less destructively.
    """
    it = iter(iterable)
    try:
        first_value = next(it)
    except StopIteration:
        exc = too_short or ValueError('too few items in iterable (expected 1)')
        raise exc

    try:
        second_value = next(it)
    except StopIteration:
        pass
    else:
        msg = (
            'Expected exactly one item in iterable, but got {!r}, {!r}, '
            'and perhaps more.'.format(first_value, second_value)
        )
        if too_long is None:
            raise ValueError(msg)
        if isinstance(too_long, type):
            raise too_long(msg)
        raise too_long

    return first_value


def raise_(exception, *args):
    raise exception(*args)


def strictly_n(iterable, n, too_short=None, too_long=None):
    """Validate that *iterable* has exactly *n* items and return them if
    it does. If it has fewer than *n* items, call function *too_short*
    with the actual number of items. If it has more than *n* items, call
    function *too_long* with the number ``n + 1``.

        >>> iterable = ['a', 'b', 'c', 'd']
        >>> n = 4
        >>> list(strictly_n(iterable, n))
        ['a', 'b', 'c', 'd']

    Note that the returned iterable must be consumed in order for the check
    to be made.

    By default, *too_short* and *too_long* are functions that raise
    ``ValueError``. You can instead supply functions that do something else.
    """
    if too_short is None:
        too_short = lambda item_count: raise_(
            ValueError,
            'too few items in iterable (got {})'.format(item_count),
        )

    if too_long is None:
        too_long = lambda item_count: raise_(
            ValueError,
            'too many items in iterable (got at least {})'.format(item_count),
        )

    it = iter(iterable)
    for i in range(n):
        try:
            item = next(it)
        except StopIteration:
            too_short(i)
            return
        else:
            yield item

    try:
        next(it)
    except StopIteration:
        pass
    else:
        too_long(n + 1)


def _ichunk(iterator, n):
    """Internal chunk loader used by :func:`ichunked`.

    Returns a 2-tuple ``(chunk_iter, materialize_next)``: the iterator
    yields up to *n* cached values from *iterator*, and the callback
    preloads elements from the shared iterator into the cache.
    """
    cache = deque()
    chunk = islice(iterator, n)

    def generator():
        while cache:
            yield cache.popleft()
        yield from chunk

    def materialize_next(count=1):
        # Materialize *count* items into the cache (all of them if *count*
        # is None). Return the number of items materialized.
        if count is None:
            cache.extend(chunk)
            return len(cache)
        materialized = 0
        while materialized < count:
            try:
                cache.append(next(chunk))
            except StopIteration:
                break
            materialized += 1
        return materialized

    return generator(), materialize_next


def ichunked(iterable, n):
    """Break *iterable* into sub-iterables with *n* elements each.

        >>> from itertools import count
        >>> all_chunks = ichunked(count(), 4)
        >>> c_1, c_2, c_3 = next(all_chunks), next(all_chunks), next(all_chunks)
        >>> list(c_2)  # c_1's elements have been cached; c_3's haven't been
        [4, 5, 6, 7]
        >>> list(c_1)
        [0, 1, 2, 3]
        >>> list(c_3)
        [8, 9, 10, 11]
    """
    iterator = iter(iterable)
    while True:
        chunk, materialize_next = _ichunk(iterator, n)
        # Check to see whether we're at the end of the source iterable
        if not materialize_next():
            return
        yield chunk
        # Fill the cache so the next chunk starts at the right position
        materialize_next(None)


def sliced(seq, n, strict=False):
    """Yield slices of length *n* from the sequence *seq*.

        >>> list(sliced((1, 2, 3, 4, 5, 6), 3))
        [(1, 2, 3), (4, 5, 6)]

    By the default, the last yielded slice will have fewer than *n* elements
    if the length of *seq* is not divisible by *n*:

        >>> list(sliced((1, 2, 3, 4, 5, 6, 7, 8), 3))
        [(1, 2, 3), (4, 5, 6), (7, 8)]

    If the length of *seq* is not divisible by *n* and *strict* is
    ``True``, then ``ValueError`` will be raised before the last
    slice is yielded.

    This function will only work for iterables that support slicing.
    For non-sliceable iterables, see :func:`chunked`.
    """
    if n < 1:
        raise ValueError('n must be at least 1')
    for i in range(0, len(seq), n):
        chunk = seq[i : i + n]
        if strict and len(chunk) != n:
            raise ValueError('seq is not divisible by n.')
        yield chunk


def split_at(iterable, pred, maxsplit=-1, keep_separator=False):
    """Yield lists of items from *iterable*, where each list is delimited by
    an item where callable *pred* returns ``True``.

        >>> list(split_at('abcdcba', lambda x: x == 'b'))
        [['a'], ['c', 'd', 'c'], ['a']]

        >>> list(split_at(range(10), lambda n: n % 2 == 1))
        [[0], [2], [4], [6], [8], []]

    At most *maxsplit* splits are done. If *maxsplit* is not specified or -1,
    then there is no limit on the number of splits:

        >>> list(split_at(range(10), lambda n: n % 2 == 1, maxsplit=2))
        [[0], [2], [4, 5, 6, 7, 8, 9]]

    By default, the delimiting items are not included in the output.
    To include them, set *keep_separator* to ``True``.

        >>> list(split_at('abcdcba', lambda x: x == 'b', keep_separator=True))
        [['a'], ['b'], ['c', 'd', 'c'], ['b'], ['a']]
    """
    buf = []
    it = iter(iterable)
    for item in it:
        if pred(item) and maxsplit != 0:
            yield buf
            if keep_separator:
                yield [item]
            buf = []
            if maxsplit > 0:
                maxsplit -= 1
        else:
            buf.append(item)
    yield buf


def split_before(iterable, pred, maxsplit=-1):
    """Yield lists of items from *iterable*, where each list ends just before
    an item for which callable *pred* returns ``True``:

        >>> list(split_before('OneTwo', lambda s: s.isupper()))
        [['O', 'n', 'e'], ['T', 'w', 'o']]

        >>> list(split_before(range(10), lambda n: n % 3 == 0))
        [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9]]

    At most *maxsplit* splits are done. If *maxsplit* is not specified or -1,
    then there is no limit on the number of splits:

        >>> list(split_before(range(10), lambda n: n % 3 == 0, maxsplit=2))
        [[0, 1, 2], [3, 4, 5], [6, 7, 8, 9]]
    """
    buf = []
    it = iter(iterable)
    for item in it:
        if pred(item) and buf and maxsplit != 0:
            yield buf
            if maxsplit > 0:
                maxsplit -= 1
            buf = []
        buf.append(item)
    if buf:
        yield buf


def split_after(iterable, pred, maxsplit=-1):
    """Yield lists of items from *iterable*, where each list ends with an
    item where callable *pred* returns ``True``:

        >>> list(split_after('one1two2', lambda s: s.isdigit()))
        [['o', 'n', 'e', '1'], ['t', 'w', 'o', '2']]

        >>> list(split_after(range(10), lambda n: n % 3 == 0))
        [[0], [1, 2, 3], [4, 5, 6], [7, 8, 9]]

    At most *maxsplit* splits are done. If *maxsplit* is not specified or -1,
    then there is no limit on the number of splits:

        >>> list(split_after(range(10), lambda n: n % 3 == 0, maxsplit=2))
        [[0], [1, 2, 3], [4, 5, 6, 7, 8, 9]]
    """
    buf = []
    it = iter(iterable)
    for item in it:
        buf.append(item)
        if pred(item) and maxsplit != 0:
            yield buf
            if maxsplit > 0:
                maxsplit -= 1
            buf = []
    if buf:
        yield buf


def split_when(iterable, pred, maxsplit=-1):
    """Split *iterable* into pieces based on the output of *pred*.
    *pred* should be a function that takes successive pairs of items and
    returns ``True`` if the iterable should be split in between them.

    For example, to find runs of increasing numbers, split the iterable
    when element ``i`` is larger than element ``i + 1``:

        >>> list(split_when([1, 2, 3, 3, 2, 5, 2, 4, 2], lambda x, y: x > y))
        [[1, 2, 3, 3], [2, 5], [2, 4], [2]]

    At most *maxsplit* splits are done. If *maxsplit* is not specified or -1,
    then there is no limit on the number of splits:

        >>> list(split_when([1, 2, 3, 3, 2, 5, 2, 4, 2],
        ...                 lambda x, y: x > y, maxsplit=2))
        [[1, 2, 3, 3], [2, 5], [2, 4, 2]]
    """
    it = iter(iterable)
    head = next(it, _marker)
    if head is _marker:
        return
    buf = [head]
    for item in it:
        if pred(buf[-1], item) and maxsplit != 0:
            yield buf
            if maxsplit > 0:
                maxsplit -= 1
            buf = []
        buf.append(item)
    yield buf


def split_into(iterable, sizes):
    """Yield a list of sequential items from *iterable* of length 'n' for each
    integer 'n' in *sizes*.

        >>> list(split_into([1, 2, 3, 4, 5, 6], [1, 2, 3]))
        [[1], [2, 3], [4, 5, 6]]

    If the sum of *sizes* is smaller than the length of *iterable*, then the
    remaining items of *iterable* will not be returned.

        >>> list(split_into([1, 2, 3, 4, 5, 6], [2, 3]))
        [[1, 2], [3, 4, 5]]

    If the sum of *sizes* is larger than the length of *iterable*, fewer items
    will be returned in the iteration that overruns the *iterable* and further
    lists will be empty:

        >>> list(split_into([1, 2, 3, 4], [1, 2, 3, 4]))
        [[1], [2, 3], [4], []]

    When a ``None`` object is encountered in *sizes*, the returned list will
    contain items up to the end of *iterable*:

        >>> list(split_into([1, 2, 3, 4, 5, 6, 7, 8, 9, 0], [2, 3, None]))
        [[1, 2], [3, 4, 5], [6, 7, 8, 9, 0]]
    """
    # convert the iterable argument into an iterator so its contents can
    # be consumed by islice in case it is a generator
    it = iter(iterable)
    for size in sizes:
        if size is None:
            yield list(it)
            return
        elif size < 0:
            raise ValueError('size must be at least 0')
        else:
            yield list(islice(it, size))


def padded(iterable, fillvalue=None, n=None, next_multiple=False):
    """Yield the elements from *iterable*, followed by *fillvalue*, such that
    at least *n* items are emitted.

        >>> list(padded([1, 2, 3], '?', 5))
        [1, 2, 3, '?', '?']

    If *next_multiple* is ``True``, *fillvalue* will be emitted until the
    number of items emitted is a multiple of *n*:

        >>> list(padded([1, 2, 3, 4], n=3, next_multiple=True))
        [1, 2, 3, 4, None, None]

    If *n* is ``None``, *fillvalue* will be emitted indefinitely.
    """
    iterable = iter(iterable)
    iterable_with_repeat = chain(iterable, repeat(fillvalue))

    if n is None:
        return iterable_with_repeat
    elif n < 1:
        raise ValueError('n must be at least 1')
    elif next_multiple:

        def slice_generator():
            for first in iterable:
                yield (first,)
                yield islice(iterable_with_repeat, n - 1)

        return chain.from_iterable(slice_generator())
    else:
        return islice(iterable_with_repeat, n)


def repeat_each(iterable, n=2):
    """Repeat each element in *iterable* *n* times.

        >>> list(repeat_each('ABC', 3))
        ['A', 'A', 'A', 'B', 'B', 'B', 'C', 'C', 'C']
    """
    return chain.from_iterable(map(repeat, iterable, repeat(n)))


def distribute(n, iterable):
    """Distribute the items from *iterable* among *n* smaller iterables.

        >>> group_1, group_2 = distribute(2, [1, 2, 3, 4, 5, 6])
        >>> list(group_1)
        [1, 3, 5]
        >>> list(group_2)
        [2, 4, 6]

    If the length of *iterable* is not evenly divisible by *n*, then the
    length of the returned iterables will not be identical:

        >>> children = distribute(3, [1, 2, 3, 4, 5, 6, 7])
        >>> [list(c) for c in children]
        [[1, 4, 7], [2, 5], [3, 6]]

    If the length of *iterable* is smaller than *n*, then the last returned
    iterables will be empty:

        >>> children = distribute(5, [1, 2, 3])
        >>> [list(c) for c in children]
        [[1], [2], [3], [], []]

    This function uses :func:`itertools.tee` and may require significant
    storage. If you need the order items in the smaller iterables to match
    the original iterable, see :func:`divide`.
    """
    if n < 1:
        raise ValueError('n must be at least 1')

    children = tee(iterable, n)
    return [islice(it, index, None, n) for index, it in enumerate(children)]


def divide(n, iterable):
    """Divide the elements from *iterable* into *n* parts, maintaining
    order.

        >>> group_1, group_2 = divide(2, [1, 2, 3, 4, 5, 6])
        >>> list(group_1)
        [1, 2, 3]
        >>> list(group_2)
        [4, 5, 6]

    If the length of *iterable* is not evenly divisible by *n*, then the
    length of the returned iterables will not be identical:

        >>> children = divide(3, [1, 2, 3, 4, 5, 6, 7])
        >>> [list(c) for c in children]
        [[1, 2, 3], [4, 5], [6, 7]]

    If the length of the iterable is smaller than n, then the last returned
    iterables will be empty:

        >>> children = divide(5, [1, 2, 3])
        >>> [list(c) for c in children]
        [[1], [2], [3], [], []]

    This function will exhaust the iterable before returning.
    If order is not important, see :func:`distribute`, which does not first
    pull the iterable into memory.
    """
    if n < 1:
        raise ValueError('n must be at least 1')

    try:
        iterable[:0]
    except TypeError:
        seq = tuple(iterable)
    else:
        seq = iterable

    q, r = divmod(len(seq), n)

    ret = []
    stop = 0
    for i in range(1, n + 1):
        start = stop
        stop += q + 1 if i <= r else q
        ret.append(iter(seq[start:stop]))

    return ret


def spy(iterable, n=1):
    """Return a 2-tuple with a list containing the first *n* elements of
    *iterable*, and an iterator with the same items as *iterable*.
    This allows you to "look ahead" at the items in the iterable without
    advancing it.

    There is one item in the list by default:

        >>> iterable = 'abcdefg'
        >>> head, iterable = spy(iterable)
        >>> head
        ['a']
        >>> list(iterable)
        ['a', 'b', 'c', 'd', 'e', 'f', 'g']

    You may use unpacking to retrieve items instead of lists:

        >>> (head,), iterable = spy('abcdefg')
        >>> head
        'a'
        >>> (first, second), iterable = spy('abcdefg', 2)
        >>> first
        'a'
        >>> second
        'b'

    The number of items requested can be larger than the number of items in
    the iterable:

        >>> iterable = [1, 2, 3, 4, 5]
        >>> head, iterable = spy(iterable, 10)
        >>> head
        [1, 2, 3, 4, 5]
        >>> list(iterable)
        [1, 2, 3, 4, 5]
    """
    p = peekable(iterable)
    return p[:n], p


def interleave(*iterables):
    """Return a new iterable yielding from each iterable in turn,
    until the shortest is exhausted.

        >>> list(interleave([1, 2, 3], [4, 5], [6, 7, 8]))
        [1, 4, 6, 2, 5, 7]

    For a version that doesn't terminate after the shortest iterable is
    exhausted, see :func:`interleave_longest`.
    """
    return chain.from_iterable(zip(*iterables))


def interleave_longest(*iterables):
    """Return a new iterable yielding from each iterable in turn,
    skipping any that are exhausted.

        >>> list(interleave_longest([1, 2, 3], [4, 5], [6, 7, 8]))
        [1, 4, 6, 2, 5, 7, 3, 8]

    This function produces the same output as :func:`roundrobin`, but may
    perform better for some inputs (in particular when the number of
    iterables is large).
    """
    i = chain.from_iterable(zip_longest(*iterables, fillvalue=_marker))
    return (x for x in i if x is not _marker)


def interleave_evenly(iterables, lengths=None):
    """Interleave multiple iterables so that their elements are evenly
    distributed throughout the output sequence.

        >>> iterables = [1, 2, 3, 4, 5], ['a', 'b']
        >>> list(interleave_evenly(iterables))
        [1, 2, 'a', 3, 4, 'b', 5]

        >>> iterables = [[1, 2, 3], [4, 5], [6, 7, 8]]
        >>> list(interleave_evenly(iterables))
        [1, 6, 4, 2, 7, 3, 8, 5]

    This function requires iterables of known length. Iterables without
    ``__len__()`` can be used by manually specifying lengths with *lengths*.

    Based on Bresenham's algorithm.
    """
    if lengths is None:
        lengths = [len(it) for it in iterables]

    # Bresenham-style scheduling: the longest iterable acts as the
    # reference line. The j-th item of a shorter iterable of length m is
    # emitted just after reference item number (2j + 1) * M // (2m) + 1,
    # which distributes its items evenly along the output. Items due at
    # the same slot are emitted longest-iterable-first.
    if not lengths or max(lengths) == 0:
        return
    iters = [iter(it) for it in iterables]
    base = lengths.index(max(lengths))
    m_longest = lengths[base]

    schedule = defaultdict(list)
    for i, m in enumerate(lengths):
        if i == base or m == 0:
            continue
        for j in range(m):
            slot = (2 * j + 1) * m_longest // (2 * m) + 1
            schedule[slot].append((-m, i))
    for groups in schedule.values():
        groups.sort()

    for g in range(1, m_longest + 1):
        yield next(iters[base])
        for _, i in schedule.get(g, ()):
            yield next(iters[i])


def chunked_even(iterable, n):
    """Break *iterable* into lists of approximately length *n*.
    Items are distributed such the lengths of the lists differ by at most
    1 item.

        >>> iterable = [1, 2, 3, 4, 5, 6, 7]
        >>> n = 3
        >>> list(chunked_even(iterable, n))
        [[1, 2, 3], [4, 5], [6, 7]]
    """
    if n < 1:
        raise ValueError('n must be at least 1')

    seq = list(iterable)
    total = len(seq)
    if total == 0:
        return
    num_lists = (total + n - 1) // n
    size, extra = divmod(total, num_lists)
    pos = 0
    for i in range(num_lists):
        length = size + (1 if i < extra else 0)
        yield seq[pos : pos + length]
        pos += length


def windowed(seq, n, fillvalue=None, step=1):
    """Return a sliding window of width *n* over the given iterable.

        >>> all_windows = windowed([1, 2, 3, 4, 5], 3)
        >>> list(all_windows)
        [(1, 2, 3), (2, 3, 4), (3, 4, 5)]

    When the window is larger than the iterable, *fillvalue* is used in place
    of missing values:

        >>> list(windowed([1, 2, 3], 4))
        [(1, 2, 3, None)]

    Each window will advance in increments of *step*:

        >>> list(windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2))
        [(1, 2, 3), (3, 4, 5), (5, 6, '!')]

    To slide into the iterable's items, use :func:`chain` to add filler items
    to the left:

        >>> iterable = [1, 2, 3, 4]
        >>> n = 3
        >>> padding = [None] * (n - 1)
        >>> list(windowed(chain(padding, iterable), 3))
        [(None, None, 1), (None, 1, 2), (1, 2, 3), (2, 3, 4)]
    """
    if n < 0:
        raise ValueError('n must be >= 0')
    if n == 0:
        yield tuple()
        return
    if step < 1:
        raise ValueError('step must be >= 1')

    window = deque(maxlen=n)
    i = n
    for _ in map(window.append, seq):
        i -= 1
        if not i:
            i = step
            yield tuple(window)

    size = len(window)
    if size == 0:
        return
    elif 0 < i < min(step, n):
        window += (fillvalue,) * i
        yield tuple(window)
    elif size < n:
        window += (fillvalue,) * (n - size)
        yield tuple(window)


class SequenceView(Sequence):
    """Return a read-only view of the sequence object *target*.

        >>> view = SequenceView([1, 2, 3])
        >>> view
        SequenceView([1, 2, 3])
        >>> view[1]
        2

    :class:`SequenceView` objects are analogous to Python's built-in
    "dictionary view" types. They provide a view of a sequence's items,
    updating automatically when the underlying sequence changes.
    """

    def __init__(self, target):
        if not isinstance(target, Sequence):
            raise TypeError
        self._target = target

    def __getitem__(self, index):
        return self._target[index]

    def __len__(self):
        return len(self._target)

    def __repr__(self):
        return '{}({})'.format(self.__class__.__name__, repr(self._target))


class peekable:
    """Wrap an iterator to allow lookahead and prepending elements.

    Call :meth:`peek` on the result to get the value that will be returned
    by :func:`next`. This won't advance the iterator:

        >>> p = peekable(['a', 'b'])
        >>> p.peek()
        'a'
        >>> next(p)
        'a'

    Pass :meth:`peek` a default value to return that instead of raising
    ``StopIteration`` when the iterator is exhausted.

        >>> p = peekable([])
        >>> p.peek('hi')
        'hi'

    peekables also offer a :meth:`prepend` method, which "inserts" items
    at the head of the iterable:

        >>> p = peekable([1, 2, 3])
        >>> p.prepend(10, 11, 12)
        >>> next(p)
        10
        >>> p.peek()
        11
        >>> list(p)
        [11, 12, 1, 2, 3]

    peekables can be indexed. Index 0 is the item that will be returned by
    :func:`next`, index 1 is the item after that, and so on. The values up
    to the given index will be cached.

        >>> p = peekable(['a', 'b', 'c', 'd'])
        >>> p[0]
        'a'
        >>> p[1]
        'b'
        >>> next(p)
        'a'

    Negative indexes are supported, but be aware that they will cache the
    remaining items in the source iterator, which may require significant
    storage.

    To check whether a peekable is exhausted, check its truth value:

        >>> p = peekable(['a', 'b'])
        >>> if p:  # peekable has items
        ...     list(p)
        ['a', 'b']
        >>> if not p:  # peekable is exhausted
        ...     list(p)
        []
    """

    def __init__(self, iterable):
        self._it = iter(iterable)
        self._cache = deque()

    def __iter__(self):
        return self

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def peek(self, default=_marker):
        """Return the item that will be next returned from ``next()``.

        Return ``default`` if there are no items left. If ``default`` is not
        provided, raise ``StopIteration``.
        """
        if not self._cache:
            try:
                self._cache.append(next(self._it))
            except StopIteration:
                if default is _marker:
                    raise
                return default
        return self._cache[0]

    def prepend(self, *items):
        """Stack up items to be the next ones returned from ``next()`` or
        ``self.peek()``. The items will be returned in first in, first out
        order.
        """
        self._cache.extendleft(reversed(items))

    def __next__(self):
        if self._cache:
            return self._cache.popleft()
        return next(self._it)

    def _get_cache(self, index):
        cache_len = len(self._cache)
        if index is None or index < 0:
            self._cache.extend(self._it)
        elif index >= cache_len:
            self._cache.extend(islice(self._it, index + 1 - cache_len))
        return list(self._cache)

    def __getitem__(self, index):
        if isinstance(index, slice):
            if (index.step is not None and index.step < 0) or (
                index.start is not None and index.start < 0
            ):
                cache = self._get_cache(None)
            elif index.stop is not None and index.stop > 0:
                cache = self._get_cache(index.stop - 1)
            elif index.stop is not None and index.stop >= 0:
                cache = list(self._cache)
            else:
                cache = self._get_cache(None)
            return cache[index]
        result = self._get_cache(index)
        return result[index]


class seekable:
    """Wrap an iterator to allow for seeking backward and forward. This
    progressively caches the items in the source iterable so they can be
    re-visited.

    Call :meth:`seek` with an index to seek to that position in the source
    iterable. To "reset" an iterator, seek to ``0``:

        >>> from itertools import count
        >>> it = seekable((str(n) for n in count()))
        >>> next(it), next(it), next(it)
        ('0', '1', '2')
        >>> it.seek(0)
        >>> next(it), next(it), next(it)
        ('0', '1', '2')

    You can also seek forward:

        >>> it = seekable((str(n) for n in range(20)))
        >>> it.seek(10)
        >>> next(it)
        '10'
        >>> it.seek(20)  # Seeking past the end of the source isn't a problem
        >>> list(it)
        []
        >>> it.seek(0)  # Resetting works even after hitting the end
        >>> next(it)
        '0'

    Call :meth:`relative_seek` to seek relative to the source iterator's
    current position.

        >>> it = seekable((str(n) for n in range(20)))
        >>> next(it), next(it), next(it)
        ('0', '1', '2')
        >>> it.relative_seek(2)
        >>> next(it)
        '5'
        >>> it.relative_seek(-3)  # Source is at '6', we move back to '3'
        >>> next(it)
        '3'

    Call :meth:`peek` to look ahead one item without advancing the iterator:

        >>> it = seekable('1234')
        >>> it.peek()
        '1'
        >>> list(it)
        ['1', '2', '3', '4']
        >>> it.peek(default='empty')
        'empty'

    You may view the contents of the cache with the :meth:`elements` method.
    That returns a :class:`SequenceView`, a view that updates automatically:

        >>> it = seekable((str(n) for n in range(10)))
        >>> next(it), next(it), next(it)
        ('0', '1', '2')
        >>> elements = it.elements()
        >>> elements
        SequenceView(['0', '1', '2'])
        >>> next(it)
        '3'
        >>> elements
        SequenceView(['0', '1', '2', '3'])

    By default, the cache grows as the source iterable progresses, so beware
    of wrapping very large or infinite iterables. Supply *maxlen* to limit
    the size of the cache (this of course limits how far back you can seek).

        >>> from itertools import count
        >>> it = seekable((str(n) for n in count()), maxlen=2)
        >>> next(it), next(it), next(it), next(it)
        ('0', '1', '2', '3')
        >>> list(it.elements())
        ['2', '3']
        >>> it.seek(0)
        >>> next(it), next(it), next(it), next(it)
        ('2', '3', '4', '5')
        >>> next(it)
        '6'
    """

    def __init__(self, iterable, maxlen=None):
        self._source = iter(iterable)
        if maxlen is None:
            self._cache = []
        else:
            self._cache = deque([], maxlen)
        self._index = None

    def __iter__(self):
        return self

    def __next__(self):
        if self._index is not None:
            try:
                item = self._cache[self._index]
            except IndexError:
                self._index = None
            else:
                self._index += 1
                return item

        item = next(self._source)
        self._cache.append(item)
        return item

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def peek(self, default=_marker):
        try:
            item = next(self)
        except StopIteration:
            if default is _marker:
                raise
            return default
        else:
            if self._index is None:
                self._index = len(self._cache)
            self._index -= 1
            return item

    def elements(self):
        """Return a view of all the elements seen so far.

        The returned :class:`SequenceView` updates automatically as more
        elements are consumed.
        """
        return SequenceView(self._cache)

    def seek(self, index):
        """Seek to the supplied *index* in the source iterable."""
        self._index = index
        remainder = index - len(self._cache)
        if remainder > 0:
            # Consume through *self* so skipped items are cached and can
            # be re-visited by a later backward seek.
            consume(islice(self, remainder), remainder)

    def relative_seek(self, count):
        """Seek relative to the current position by *count* items."""
        index = len(self._cache)
        if self._index is not None:
            index = self._index
        self.seek(max(index + count, 0))


def _islice_helper(it, s):
    """Helper that normalizes slicing semantics for :class:`islice_extended`.

    Translates the arbitrary slice *s* (including negative indices) into
    iteration over the wrapped iterator *it*.
    """
    start = s.start
    stop = s.stop
    if s.step == 0:
        raise ValueError('step argument must be a non-zero integer or None.')
    step = s.step or 1

    if step > 0:
        start = 0 if (start is None) else start

        if start < 0:
            # Negative start: the whole remainder must be cached.
            seq = list(it)
            yield from seq[s]
            return

        it = islice(it, start, None)

        if stop is not None and stop < 0:
            # Negative stop: keep a trailing buffer so the last ``-stop``
            # items are dropped, without caching the whole iterable.
            keep = -stop
            window = deque(maxlen=keep + 1)
            i = 0
            for item in it:
                window.append(item)
                if len(window) > keep:
                    out = window.popleft()
                    if i % step == 0:
                        yield out
                    i += 1
            return

        if stop is not None:
            it = islice(it, stop - start)
        yield from islice(it, None, None, step)
        return

    # Negative step
    if start is not None and start >= 0 and stop is not None and stop >= 0:
        # Bounded slice: works even for infinite iterators.
        seq = list(islice(it, start + 1))
        yield from seq[s]
        return

    seq = list(it)
    yield from seq[s]


class islice_extended:
    """An extension of :func:`itertools.islice` that supports negative values
    for *stop*, *start*, and *step*.

        >>> iterator = iter('abcdefgh')
        >>> list(islice_extended(iterator, -4, -1))
        ['e', 'f', 'g']

    Slices with negative values require some caching of *iterable*, but this
    function takes care to minimize the amount of memory required.

    For example, you can use a negative step with an infinite iterator:

        >>> from itertools import count
        >>> list(islice_extended(count(), 110, 99, -2))
        [110, 108, 106, 104, 102, 100]

    You can also use slice notation directly:

        >>> iterator = map(str, count())
        >>> it = islice_extended(iterator)[10:20:2]
        >>> list(it)
        ['10', '12', '14', '16', '18']
    """

    def __init__(self, iterable, *args):
        it = iter(iterable)
        if len(args) == 1 and isinstance(args[0], slice):
            s = args[0]
        elif args:
            s = slice(*args)
        else:
            s = None
        if s is not None:
            start = s.start
            stop = s.stop
            step = s.step
            try:
                if start is not None:
                    start + 1
                if stop is not None:
                    stop + 1
                if step is not None:
                    step + 1
            except TypeError:
                raise ValueError(
                    'Indices for islice_extended must be integers or None.'
                )
            if step == 0:
                raise ValueError('Step for islice_extended must be non-zero.')
        else:
            s = slice(None)

        self._it = it
        self._slice = s

    def __getitem__(self, index):
        if not isinstance(index, slice):
            raise TypeError
        return islice_extended(self._it, index)

    def __iter__(self):
        self._iterator = _islice_helper(self._it, self._slice)
        return self

    def __next__(self):
        return next(self._iterator)


class bucket:
    """Wrap *iterable* and return an object that buckets the iterable into
    child iterables based on a *key* function.

        >>> iterable = ['a1', 'b1', 'c1', 'a2', 'b2', 'c2', 'b3']
        >>> s = bucket(iterable, key=lambda x: x[0])  # Bucket by 1st character
        >>> sorted(list(s))  # Get the keys
        ['a', 'b', 'c']
        >>> a_iterable = s['a']
        >>> next(a_iterable)
        'a1'
        >>> next(a_iterable)
        'a2'
        >>> list(s['b'])
        ['b1', 'b2', 'b3']

    The original iterable will be advanced and its items will be cached until
    they are used by the child iterables. This may require significant
    storage.

    By default, attempting to select a bucket to which no items belong will
    exhaust the iterable and cache all values. If you specify a *validator*
    function, selected buckets will instead be checked against it.

        >>> from itertools import count
        >>> it = count(1, 2)  # Infinite sequence of odd numbers
        >>> key = lambda x: x % 10  # Bucket by last digit
        >>> validator = lambda x: x in {1, 3, 5, 7, 9}  # Odd digits only
        >>> s = bucket(it, key=key, validator=validator)
        >>> 2 in s
        False
        >>> list(s[2])
        []
    """

    def __init__(self, iterable, key, validator=None):
        self._it = iter(iterable)
        self._key = key
        self._cache = defaultdict(deque)
        self._validator = validator or (lambda x: True)

    def __contains__(self, value):
        if not self._validator(value):
            return False
        try:
            next(self[value])
        except StopIteration:
            return False
        else:
            return True

    def __iter__(self):
        for item in self._it:
            key = self._key(item)
            if self._validator(key) and key not in self._cache:
                yield key
            self._cache[key].append(item)

    def __getitem__(self, value):
        if not self._validator(value):
            return iter(())
        return self._get_values(value)

    def _get_values(self, value):
        """Retrieve the items from the source iterable that belong to the
        bucket keyed by *value*, yielding cached items first.
        """
        while True:
            try:
                item = self._cache[value].popleft()
            except IndexError:
                item = None
            if item is None:
                try:
                    new_item = next(self._it)
                except StopIteration:
                    return
                new_value = self._key(new_item)
                self._cache[new_value].append(new_item)
                continue
            yield item


def groupby_transform(iterable, keyfunc=None, valuefunc=None, reducefunc=None):
    """An extension of :func:`itertools.groupby` that can apply
    transformations to the grouped data.

    * *keyfunc* is a function computing a key value for each item in
      *iterable*
    * *valuefunc* is a function that transforms the individual items from
      *iterable* after grouping
    * *reducefunc* is a function that transforms each group of items

        >>> iterable = 'aAAbBBcCC'
        >>> keyfunc = lambda k: k.upper()
        >>> valuefunc = lambda v: v.lower()
        >>> reducefunc = lambda g: ''.join(g)
        >>> list(groupby_transform(iterable, keyfunc, valuefunc, reducefunc))
        [('A', 'aaa'), ('B', 'bbb'), ('C', 'ccc')]

    Each optional argument defaults to an identity function if not
    specified.

    Note that the order of items in the iterable is significant.
    Only adjacent items are grouped together, so if you don't want any
    duplicate groups, you should sort the iterable by the key function.
    """
    ret = groupby(iterable, keyfunc)
    if valuefunc:
        ret = ((k, map(valuefunc, g)) for k, g in ret)
    if reducefunc:
        ret = ((k, reducefunc(g)) for k, g in ret)
    return ret


def map_reduce(iterable, keyfunc, valuefunc=None, reducefunc=None):
    """Return a dictionary that maps the items in *iterable* to categories
    defined by *keyfunc*, transforms them with *valuefunc*, and
    then summarizes them by category with *reducefunc*.

    *valuefunc* defaults to the identity function if it is unspecified.
    If *reducefunc* is unspecified, no summarization takes place:

        >>> keyfunc = lambda x: x.upper()
        >>> result = map_reduce('abbccc', keyfunc)
        >>> sorted(result.items())
        [('A', ['a']), ('B', ['b', 'b']), ('C', ['c', 'c', 'c'])]

    Specifying *valuefunc* transforms the categorized items:

        >>> keyfunc = lambda x: x.upper()
        >>> valuefunc = lambda x: 1
        >>> result = map_reduce('abbccc', keyfunc, valuefunc)
        >>> sorted(result.items())
        [('A', [1]), ('B', [1, 1]), ('C', [1, 1, 1])]

    Specifying *reducefunc* summarizes the categorized items:

        >>> keyfunc = lambda x: x.upper()
        >>> valuefunc = lambda x: 1
        >>> reducefunc = sum
        >>> result = map_reduce('abbccc', keyfunc, valuefunc, reducefunc)
        >>> sorted(result.items())
        [('A', 1), ('B', 2), ('C', 3)]

    The returned object is a :obj:`collections.defaultdict` with the
    ``default_factory`` set to ``None``, such that it behaves like a normal
    dictionary.
    """
    ret = defaultdict(list)
    if valuefunc is None:
        valuefunc = lambda x: x
    for item in iterable:
        key = keyfunc(item)
        value = valuefunc(item)
        ret[key].append(value)
    if reducefunc is not None:
        for key, value_list in ret.items():
            ret[key] = reducefunc(value_list)
    ret.default_factory = None
    return ret


def adjacent(predicate, iterable, distance=1):
    """Return an iterable over `(bool, item)` tuples where the `item` is
    drawn from *iterable* and the `bool` indicates whether
    that item satisfies the *predicate* or is adjacent to an item that does.

    For example, to find whether items are adjacent to a ``3``::

        >>> list(adjacent(lambda x: x == 3, range(6)))
        [(False, 0), (False, 1), (True, 2), (True, 3), (True, 4), (False, 5)]

    Set *distance* to change what counts as adjacent. For example, to find
    whether items are two places away from a ``3``:

        >>> list(adjacent(lambda x: x == 3, range(6), distance=2))
        [(False, 0), (True, 1), (True, 2), (True, 3), (True, 4), (True, 5)]

    The predicate function will only be called once for each item in the
    iterable.

    See also :func:`groupby_transform`, which can be used with this function
    to group ranges of items with the same `bool` value.
    """
    if distance < 0:
        raise ValueError('distance must be at least 0')
    # Allow distance=0 mainly for testing that it reproduces results with
    # map().
    it_items, it_flags = tee(iterable)
    flags = map(predicate, it_flags)
    padded_flags = chain(repeat(False, distance), flags, repeat(False, distance))
    windows = windowed(padded_flags, 2 * distance + 1, fillvalue=False)
    return ((any(w), item) for w, item in zip(windows, it_items))


def ilen(iterable):
    """Return the number of items in *iterable*.

        >>> ilen(x for x in range(1000000) if x % 3 == 0)
        333334

    This consumes the iterable, so handle with care.
    """
    counter = count()
    deque(zip(iterable, counter), maxlen=0)
    return next(counter)


def iequals(*iterables):
    """Return ``True`` if all given *iterables* are equal to each other,
    which means that they contain the same elements in the same order.

        >>> iequals("abc", ['a', 'b', 'c'], ('a', 'b', 'c'), iter("abc"))
        True
        >>> iequals("abc", "acb")
        False

    Not to be confused with :func:`all_equal`, which checks whether all
    elements of iterable are equal to each other.
    """
    return all(map(all_equal, zip_longest(*iterables, fillvalue=_marker)))


def duplicates_everseen(iterable, key=None):
    """Yield duplicate elements after their first appearance.

        >>> list(duplicates_everseen('mississippi'))
        ['s', 'i', 's', 's', 'i', 'p', 'i']
        >>> list(duplicates_everseen('AaaBbbCccAaa', str.lower))
        ['a', 'a', 'b', 'b', 'c', 'c', 'A', 'a', 'a']

    This function is analogous to :func:`unique_everseen` and is subject to
    the same performance considerations.
    """
    seen_set = set()
    seen_list = []
    use_key = key is not None

    for element in iterable:
        k = key(element) if use_key else element
        try:
            if k not in seen_set:
                seen_set.add(k)
            else:
                yield element
        except TypeError:
            if k not in seen_list:
                seen_list.append(k)
            else:
                yield element


def duplicates_justseen(iterable, key=None):
    """Yields serially-duplicate elements after their first appearance.

        >>> list(duplicates_justseen('mississippi'))
        ['s', 's', 'p']
        >>> list(duplicates_justseen('AaaBbbCccAaa', str.lower))
        ['a', 'a', 'b', 'b', 'c', 'c', 'a', 'a']

    This function is analogous to :func:`unique_justseen`.
    """
    return chain.from_iterable(
        map(lambda kg: islice(kg[1], 1, None), groupby(iterable, key))
    )


def classify_unique(iterable, key=None):
    """Classify each element in terms of its uniqueness.

    For each element in the input iterable, return a 3-tuple consisting of:

    1. The element itself
    2. ``False`` if the element is equal to the one preceding it in the
       input, ``True`` otherwise (i.e. the equivalent of
       :func:`unique_justseen`)
    3. ``False`` if this element has been seen anywhere in the input before,
       ``True`` otherwise (i.e. the equivalent of :func:`unique_everseen`)

        >>> list(classify_unique('otto'))
        [('o', True, True), ('t', True, True), ('t', False, False), ('o', True, False)]

    This function is analogous to :func:`unique_everseen` and is subject to
    the same performance considerations.
    """
    seen_set = set()
    seen_list = []
    use_key = key is not None
    previous = None

    for i, element in enumerate(iterable):
        k = key(element) if use_key else element
        is_unique_justseen = not i or previous != k
        previous = k
        try:
            if k not in seen_set:
                seen_set.add(k)
                is_unique_everseen = True
            else:
                is_unique_everseen = False
        except TypeError:
            if k not in seen_list:
                seen_list.append(k)
                is_unique_everseen = True
            else:
                is_unique_everseen = False
        yield element, is_unique_justseen, is_unique_everseen


def unique_in_window(iterable, n, key=None):
    """Yield the items from *iterable* that haven't been seen recently.
    *n* is the size of the sliding window.

        >>> iterable = [0, 1, 0, 2, 3, 0]
        >>> n = 3
        >>> list(unique_in_window(iterable, n))
        [0, 1, 2, 3, 0]

    The *key* function, if provided, will be used to determine uniqueness:

        >>> list(unique_in_window('abAcda', 3, key=lambda x: x.lower()))
        ['a', 'b', 'c', 'd', 'a']

    The items in *iterable* must be hashable.
    """
    if n <= 0:
        raise ValueError('n must be greater than 0')

    window = deque(maxlen=n)
    counts = defaultdict(int)
    use_key = key is not None

    for item in iterable:
        k = key(item) if use_key else item
        if len(window) == n:
            oldest = window.popleft()
            counts[oldest] -= 1
            if not counts[oldest]:
                del counts[oldest]
        if k not in counts:
            yield item
        counts[k] += 1
        window.append(k)


def filter_except(validator, iterable, *exceptions):
    """Yield the items from *iterable* for which the *validator* function
    does not raise one of the specified *exceptions*.

    *validator* is called for each item in *iterable*.
    It should be a function that accepts one argument and raises an
    exception if that item is not valid.

        >>> iterable = ['1', '2', 'three', '4', None]
        >>> list(filter_except(int, iterable, ValueError, TypeError))
        ['1', '2', '4']

    If an exception other than one given by *exceptions* is raised by
    *validator*, it is raised like normal.
    """
    for item in iterable:
        try:
            validator(item)
        except exceptions:
            pass
        else:
            yield item


def map_except(function, iterable, *exceptions):
    """Transform each item from *iterable* with *function* and yield the
    result, unless *function* raises one of the specified *exceptions*.

    *function* is called to transform each item in *iterable*.
    It should accept one argument.

        >>> iterable = ['1', '2', 'three', '4', None]
        >>> list(map_except(int, iterable, ValueError, TypeError))
        [1, 2, 4]

    If an exception other than one given by *exceptions* is raised by
    *function*, it is raised like normal.
    """
    for item in iterable:
        try:
            yield function(item)
        except exceptions:
            pass


def map_if(iterable, pred, func, func_else=None):
    """Evaluate each item from *iterable* using *pred*. If the result is
    equivalent to ``True``, transform the item with *func* and yield it.
    Otherwise, transform the item with *func_else* and yield it.

    *pred*, *func*, and *func_else* should each be functions that accept
    one argument. By default, *func_else* is the identity function.

        >>> from math import sqrt
        >>> iterable = list(range(-5, 5))
        >>> list(map_if(iterable, lambda x: x > 3, lambda x: 'toobig'))
        [-5, -4, -3, -2, -1, 0, 1, 2, 3, 'toobig']
        >>> list(map_if(iterable, lambda x: x >= 0,
        ... lambda x: f'{sqrt(x):.2f}', lambda x: None))
        [None, None, None, None, None, '0.00', '1.00', '1.41', '1.73', '2.00']
    """
    if func_else is None:
        func_else = lambda x: x

    for item in iterable:
        yield func(item) if pred(item) else func_else(item)


class run_length:
    """
    :func:`run_length.encode` compresses an iterable with run-length
    encoding. It yields groups of repeated items with the count of how many
    times they were repeated:

        >>> uncompressed = 'abbcccdddd'
        >>> list(run_length.encode(uncompressed))
        [('a', 1), ('b', 2), ('c', 3), ('d', 4)]

    :func:`run_length.decode` decompresses an iterable that was previously
    compressed with run-length encoding. It yields the items of the
    decompressed iterable:

        >>> compressed = [('a', 1), ('b', 2), ('c', 3), ('d', 4)]
        >>> list(run_length.decode(compressed))
        ['a', 'b', 'b', 'c', 'c', 'c', 'd', 'd', 'd', 'd']
    """

    @staticmethod
    def encode(iterable):
        return ((k, ilen(g)) for k, g in groupby(iterable))

    @staticmethod
    def decode(iterable):
        return chain.from_iterable(repeat(k, n) for k, n in iterable)


def consumer(func):
    """Decorator that automatically advances a PEP-342-style "reverse
    iterator" to its first yield point so you don't have to call ``next()``
    on it manually.

        >>> @consumer
        ... def tally():
        ...     i = 0
        ...     while True:
        ...         print('Thing number %s is %s.' % (i, (yield)))
        ...         i += 1
        ...
        >>> t = tally()
        >>> t.send('red')
        Thing number 0 is red.
        >>> t.send('fish')
        Thing number 1 is fish.

    Without the decorator, you would have to call ``next(t)`` before
    ``t.send()`` could be used.
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        gen = func(*args, **kwargs)
        next(gen)
        return gen

    return wrapper


def make_decorator(wrapping_func, result_index=0):
    """Return a decorator version of *wrapping_func*, which is a function
    that modifies an iterable. *result_index* is the position in that
    function's signature where the iterable goes.

    This lets you use itertools on the "production end," i.e. at function
    definition. This can augment what the function returns without changing
    the function's code.

    For example, to produce a decorator version of :func:`chunked`:

        >>> chunker = make_decorator(chunked, result_index=0)
        >>> @chunker(3)
        ... def iter_range(n):
        ...     return iter(range(n))
        ...
        >>> list(iter_range(9))
        [[0, 1, 2], [3, 4, 5], [6, 7, 8]]

    To only allow truthy items to be returned:

        >>> truth_serum = make_decorator(filter, result_index=1)
        >>> @truth_serum(bool)
        ... def boolean_test():
        ...     return [0, 1, '', ' ', False, True]
        ...
        >>> list(boolean_test())
        [1, ' ', True]
    """
    # Adapted from the PyDecorator package.
    def decorator(*dec_args, **dec_kwargs):
        def outer_wrapper(func):
            @wraps(func)
            def inner_wrapper(*args, **kwargs):
                result = func(*args, **kwargs)
                args = list(dec_args)
                args.insert(result_index, result)
                return wrapping_func(*args, **dec_kwargs)

            return inner_wrapper

        return outer_wrapper

    return decorator


class countable:
    """Wrap *iterable* and keep a count of how many items have been consumed.

    The ``items_seen`` attribute starts at ``0`` and increments as the
    iterable is consumed:

        >>> iterable = map(str, range(10))
        >>> it = countable(iterable)
        >>> it.items_seen
        0
        >>> next(it), next(it)
        ('0', '1')
        >>> list(it)
        ['2', '3', '4', '5', '6', '7', '8', '9']
        >>> it.items_seen
        10
    """

    def __init__(self, iterable):
        self._it = iter(iterable)
        self.items_seen = 0

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self._it)
        self.items_seen += 1
        return item


class AbortThread(BaseException):
    pass


def minmax(iterable_or_value, *others, key=None, default=_marker):
    """Returns both the smallest and largest items from an iterable
    or from two or more arguments.

        >>> minmax([3, 1, 5])
        (1, 5)

        >>> minmax(4, 2, 6)
        (2, 6)

    If a *key* function is provided, it will be used to transform the input
    items for comparison.

        >>> minmax([5, 30], key=str)  # '30' sorts before '5'
        (30, 5)

    If a *default* value is provided, it will be returned if there are no
    input items.

        >>> minmax([], default=(0, 0))
        (0, 0)

    Otherwise ``ValueError`` is raised.

    This function makes a single pass over the input elements and takes
    care to minimize the number of comparisons made during processing.

    Note that unlike the builtin ``max`` function, which always returns the
    first item with the maximum value, this function may return another
    item when there are ties.
    """
    it = (iterable_or_value,) + others if others else iterable_or_value
    it = iter(it)

    try:
        lo = hi = next(it)
    except StopIteration:
        if default is _marker:
            raise ValueError('minmax() arg is an empty sequence') from None
        return default

    if key is None:
        for x in it:
            if x < lo:
                lo = x
            elif x > hi:
                hi = x
    else:
        lo_key = hi_key = key(lo)
        for x in it:
            k = key(x)
            if k < lo_key:
                lo, lo_key = x, k
            elif k > hi_key:
                hi, hi_key = x, k

    return lo, hi


class numeric_range(Sequence):
    """An extension of the built-in ``range()`` function whose arguments can
    be any orderable numeric type.

    With only *stop* specified, *start* defaults to ``0`` and *step*
    defaults to ``1``. The output items will match the type of *stop*:

        >>> list(numeric_range(3.5))
        [0.0, 1.0, 2.0, 3.0]

    With only *start* and *stop* specified, *step* defaults to ``1``. The
    output items will match the type of *start*:

        >>> from decimal import Decimal
        >>> start = Decimal('2.1')
        >>> stop = Decimal('5.1')
        >>> list(numeric_range(start, stop))
        [Decimal('2.1'), Decimal('3.1'), Decimal('4.1')]

    With *start*, *stop*, and *step* specified the output items will match
    the type of ``start + step``:

        >>> from fractions import Fraction
        >>> start = Fraction(1, 2)  # Start at 1/2
        >>> stop = Fraction(5, 2)  # End at 5/2
        >>> step = Fraction(1, 2)  # Count by 1/2
        >>> list(numeric_range(start, stop, step))
        [Fraction(1, 2), Fraction(1, 1), Fraction(3, 2), Fraction(2, 1)]

    If *step* is zero, ``ValueError`` is raised. Negative steps are
    supported:

        >>> list(numeric_range(3, -1, -1.0))
        [3.0, 2.0, 1.0, 0.0]

    Be aware of the limitations of floating-point numbers; the
    representation of the yielded numbers may be surprising.

    ``datetime.datetime`` objects can be used for *start* and *stop*, if
    *step* is a ``datetime.timedelta`` object:

        >>> import datetime
        >>> start = datetime.datetime(2019, 1, 1)
        >>> stop = datetime.datetime(2019, 1, 3)
        >>> step = datetime.timedelta(days=1)
        >>> items = iter(numeric_range(start, stop, step))
        >>> next(items)
        datetime.datetime(2019, 1, 1, 0, 0)
        >>> next(items)
        datetime.datetime(2019, 1, 2, 0, 0)
    """

    def __init__(self, *args):
        if len(args) == 1:
            (stop,) = args
            zero = stop - stop
            self._start = zero
            self._stop = stop
            self._step = zero + 1
        elif len(args) == 2:
            start, stop = args
            zero = start - start
            self._start = start
            self._stop = stop
            self._step = zero + 1
        elif len(args) == 3:
            self._start, self._stop, self._step = args
        else:
            raise TypeError(
                'numeric_range expected at most 3 arguments, '
                'got {}'.format(len(args))
            )

        # A zero of the step's own type (supports timedelta, Decimal, ...)
        self._step_zero = self._step - self._step
        if self._step == self._step_zero:
            raise ValueError('numeric_range step must not be zero')

        if (self._step > self._step_zero and self._start < self._stop) or (
            self._step < self._step_zero and self._start > self._stop
        ):
            q, r = divmod(self._stop - self._start, self._step)
            self._len = int(q + (r != self._step_zero))
        else:
            self._len = 0

    def __bool__(self):
        return self._len > 0

    def __contains__(self, elem):
        if self._len == 0:
            return False
        try:
            if self._step > self._step_zero:
                if not (self._start <= elem < self._stop):
                    return False
            else:
                if not (self._stop < elem <= self._start):
                    return False
            q, r = divmod(elem - self._start, self._step)
        except TypeError:
            return False
        return r == self._step_zero

    def __eq__(self, other):
        if isinstance(other, numeric_range):
            if self._len != other._len:
                return False
            if self._len == 0:
                return True
            return (
                self._start == other._start and self._step == other._step
            )
        return NotImplemented

    def __hash__(self):
        if self._len == 0:
            return hash((None, None, 0))
        return hash((self._start, self._step, self._len))

    def __getitem__(self, key):
        if isinstance(key, slice):
            indices = range(self._len)[key]
            if len(indices) == 0:
                return numeric_range(self._start, self._start, self._step)
            return numeric_range(
                self._start + indices.start * self._step,
                self._start + indices.stop * self._step,
                indices.step * self._step,
            )
        if key < 0:
            key += self._len
        if not 0 <= key < self._len:
            raise IndexError('numeric_range index out of range')
        return self._start + key * self._step

    def __iter__(self):
        for i in range(self._len):
            yield self._start + i * self._step

    def __len__(self):
        return self._len

    def __reduce__(self):
        return type(self), (self._start, self._stop, self._step)

    def __repr__(self):
        if self._step == 1:
            return 'numeric_range({!r}, {!r})'.format(self._start, self._stop)
        return 'numeric_range({!r}, {!r}, {!r})'.format(
            self._start, self._stop, self._step
        )

    def __reversed__(self):
        for i in reversed(range(self._len)):
            yield self._start + i * self._step

    def count(self, value):
        return int(value in self)

    def index(self, value):
        if value not in self:
            raise ValueError('{!r} is not in numeric_range'.format(value))
        q, _ = divmod(value - self._start, self._step)
        return int(q)


class time_limited:
    """Yield items from *iterable* until *limit_seconds* have passed.
    If the time limit expires before all items have been yielded, the
    ``timed_out`` parameter will be set to ``True``.

        >>> from time import sleep
        >>> def generator():
        ...     yield 1
        ...     yield 2
        ...     sleep(0.2)
        ...     yield 3
        >>> iterable = time_limited(0.1, generator())
        >>> list(iterable)
        [1, 2]
        >>> iterable.timed_out
        True

    Note that the time is checked before each item is yielded, and
    iteration stops if the time elapsed is greater than *limit_seconds*.
    As a special case, when *limit_seconds* is zero, the iterator never
    returns anything.
    """

    def __init__(self, limit_seconds, iterable):
        if limit_seconds < 0:
            raise ValueError('limit_seconds must be positive')
        self.limit_seconds = limit_seconds
        self._iterator = iter(iterable)
        self._start_time = monotonic()
        self.timed_out = False

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self._iterator)
        if monotonic() - self._start_time > self.limit_seconds:
            self.timed_out = True
            raise StopIteration
        return item


class callback_iter:
    """Convert a function that uses callbacks to an iterator.

    Let *func* be a function that takes a `callback` keyword argument.
    For example:

        >>> def func(callback=None):
        ...     for i, c in [(1, 'a'), (2, 'b'), (3, 'c')]:
        ...         if callback:
        ...             callback(i, c)
        ...     return 4

    Use ``with callback_iter(func)`` to get an iterator over the parameters
    that are delivered to the callback.

        >>> with callback_iter(func) as it:
        ...     for args, kwargs in it:
        ...         print(args)
        (1, 'a')
        (2, 'b')
        (3, 'c')

    The function will be called in a background thread. The ``done``
    property indicates whether it has completed execution.

        >>> it.done
        True

    If it completes successfully, its return value will be available
    in the ``result`` property.

        >>> it.result
        4

    Notes:

    * If the function uses some keyword argument besides ``callback``,
      supply *callback_kwd*.
    * If it finished executing, but raised an exception, accessing the
      ``result`` property will raise the same exception.
    * If it hasn't finished executing, accessing the ``result`` property
      from within the ``with`` block will raise ``RuntimeError``.
    * If it hasn't finished executing, accessing the ``result`` property
      from outside the ``with`` block will raise an
      ``more_itertools.AbortThread`` exception.
    * Provide *wait_seconds* to adjust how frequently it is polled for
      output.
    """

    def __init__(self, func, callback_kwd='callback', wait_seconds=0.1):
        self._func = func
        self._callback_kwd = callback_kwd
        self._wait_seconds = wait_seconds
        self._aborted = False
        self._inside_with = False
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._queue = Queue()
        self._future = None
        self._result = _marker

    def __enter__(self):
        self._inside_with = True
        self._future = self._executor.submit(self._caller)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._inside_with = False
        self._aborted = True
        if self._future is not None:
            try:
                self._future.result()
            except AbortThread:
                pass
        self._executor.shutdown()
        return False

    def _caller(self):
        try:
            result = self._func(**{self._callback_kwd: self._callback})
        except Exception as e:
            self._result = e
        else:
            self._result = result
        finally:
            self._queue.put(_marker)

    def _callback(self, *args, **kwargs):
        if self._aborted:
            raise AbortThread('iterator was abandoned')
        self._queue.put((args, kwargs))

    @property
    def done(self):
        return self._future is not None and self._future.done()

    @property
    def result(self):
        if not self.done:
            if self._inside_with:
                raise RuntimeError('Function has not yet completed')
            raise AbortThread('Function has not yet completed')
        if isinstance(self._result, Exception):
            raise self._result
        if self._result is _marker:
            raise AbortThread('Function was aborted')
        return self._result

    def _reader(self):
        while True:
            try:
                item = self._queue.get(timeout=self._wait_seconds)
            except Empty:
                if self.done:
                    return
                continue
            if item is _marker:
                return
            yield item

    def __iter__(self):
        self._iterator = self._reader()
        return self

    def __next__(self):
        return next(self._iterator)


def _full(items):
    """Yield the distinct full-length permutations of *items*, treating
    equal (``==``) elements as interchangeable.
    """
    if not items:
        yield ()
        return
    seen = []
    for i, x in enumerate(items):
        if any(x == s for s in seen):
            continue
        seen.append(x)
        for tail in _full(items[:i] + items[i + 1 :]):
            yield (x,) + tail


def _partial(items, r):
    """Yield the distinct *r*-length permutations of *items*."""
    if r == 0:
        yield ()
        return
    if r > len(items):
        return
    seen = []
    for i, x in enumerate(items):
        if any(x == s for s in seen):
            continue
        seen.append(x)
        for tail in _partial(items[:i] + items[i + 1 :], r - 1):
            yield (x,) + tail


def distinct_permutations(iterable, r=None):
    """Yield successive distinct permutations of the elements in *iterable*.

        >>> sorted(distinct_permutations([1, 0, 1]))
        [(0, 1, 1), (1, 0, 1), (1, 1, 0)]

    Equivalent to yielding from ``set(permutations(iterable))``, except
    duplicates are not generated and thrown away. For larger input
    sequences this is much more efficient.

    Duplicate permutations arise when there are duplicated elements in the
    input iterable. The number of items returned is
    `n! / (x_1! * x_2! * ... * x_n!)`, where `n` is the total number of
    items input, and each `x_i` is the count of a distinct item in the input
    sequence. The function :func:`multinomial` computes this directly.

    If *r* is given, only the *r*-length permutations are yielded.

        >>> sorted(distinct_permutations([1, 0, 1], r=2))
        [(0, 1), (1, 0), (1, 1)]
        >>> sorted(distinct_permutations(range(3), r=2))
        [(0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1)]

    *iterable* need not be sortable, but note that using equal (``x == y``)
    but non-identical (``id(x) != id(y)``) elements may produce surprising
    behavior.
    """
    items = list(iterable)
    if r is None:
        yield from _full(items)
    else:
        if r < 0:
            raise ValueError('r must be non-negative')
        yield from _partial(items, r)


def distinct_combinations(iterable, r):
    """Yield the distinct combinations of *r* items taken from *iterable*.

        >>> list(distinct_combinations([0, 0, 1], 2))
        [(0, 0), (0, 1)]

    Equivalent to ``set(combinations(iterable))``, except duplicates are
    not generated and thrown away. For larger input sequences this is much
    more efficient.
    """
    if r < 0:
        raise ValueError('r must be non-negative')
    pool = tuple(iterable)
    if r == 0:
        yield ()
        return
    if r > len(pool):
        return
    seen = []
    for i, x in enumerate(pool):
        if any(x == s for s in seen):
            continue
        seen.append(x)
        for tail in distinct_combinations(pool[i + 1 :], r - 1):
            yield (x,) + tail


def derangements(iterable, r=None):
    """Yield successive derangements of the elements in *iterable*.

    A derangement is a permutation in which no element appears at its
    original index. In other words, a derangement is a permutation that
    has no fixed points.

        >>> sorted(derangements(range(3), 2))
        [(1, 0), (1, 2), (2, 0)]
        >>> sorted(derangements([0, 2, 3], 2))
        [(2, 0), (2, 3), (3, 0)]

    If *r* is given, only the *r*-length derangements are yielded.

    Elements are treated as unique based on their position, not on their
    value:

        >>> names = ['Alice', 'Bob', 'Bob']
        >>> list(derangements(names))
        [('Bob', 'Bob', 'Alice'), ('Bob', 'Alice', 'Bob')]

    The number of derangements of a set of size *n* is known as the
    "subfactorial of n". For n > 0, the subfactorial is:
    ``round(math.factorial(n) / math.e)``.
    """
    seq = tuple(iterable)
    n = len(seq)
    if r is None:
        r = n
    if r < 0:
        raise ValueError('r must be non-negative')
    if r > n:
        return
    used = [False] * n

    def recur(prefix, k):
        if k == r:
            yield tuple(seq[i] for i in prefix)
            return
        for i in range(n):
            if used[i] or i == k:
                continue
            used[i] = True
            prefix.append(i)
            yield from recur(prefix, k + 1)
            prefix.pop()
            used[i] = False

    yield from recur([], 0)


def nth_product(index, *args):
    """Equivalent to ``list(product(*args))[index]``.

    The products of *args* can be ordered lexicographically.
    :func:`nth_product` computes the product at sort position *index*
    without computing the previous products.

        >>> nth_product(8, range(2), range(2), range(2), range(2))
        (1, 0, 0, 0)

    ``IndexError`` will be raised if the given *index* is invalid.
    """
    pools = list(map(tuple, args))
    total = reduce(mul, map(len, pools), 1)
    if index < 0:
        index += total
    if not 0 <= index < total:
        raise IndexError('index out of range')
    result = []
    for pool in reversed(pools):
        index, i = divmod(index, len(pool))
        result.append(pool[i])
    return tuple(reversed(result))


def nth_permutation(iterable, r, index):
    """Equivalent to ``list(permutations(iterable, r))[index]``.

    The subsequences of *iterable* that are of length *r* where order is
    important can be ordered lexicographically. :func:`nth_permutation`
    computes the subsequence at sort position *index* directly, without
    computing the previous subsequences.

        >>> nth_permutation('ghijk', 2, 5)
        ('h', 'i')

    ``ValueError`` will be raised if *r* is negative or greater than the
    length of *iterable*. ``IndexError`` will be raised if the given
    *index* is invalid.
    """
    pool = tuple(iterable)
    n = len(pool)
    if r is None:
        r = n
    if r < 0 or r > n:
        raise ValueError('r must be between 0 and len(iterable)')
    total = perm(n, r)
    if index < 0:
        index += total
    if not 0 <= index < total:
        raise IndexError('index out of range')
    indices = list(range(n))
    result = []
    for k in range(r, 0, -1):
        per_choice = perm(n - 1, k - 1)
        q, index = divmod(index, per_choice)
        result.append(pool[indices.pop(q)])
        n -= 1
    return tuple(result)


def nth_combination_with_replacement(iterable, r, index):
    """Equivalent to
    ``list(combinations_with_replacement(iterable, r))[index]``.

    The subsequences with repetition of *iterable* that are of length *r*
    can be ordered lexicographically.
    :func:`nth_combination_with_replacement` computes the subsequence at
    sort position *index* directly, without computing the previous
    subsequences with replacement.

        >>> nth_combination_with_replacement(range(5), 3, 5)
        (0, 1, 1)

    ``ValueError`` will be raised if *r* is negative. ``IndexError`` will
    be raised if the given *index* is invalid.
    """
    pool = tuple(iterable)
    n = len(pool)
    if r < 0 or n == 0:
        raise ValueError('r must be non-negative and iterable non-empty')
    total = comb(n + r - 1, r)
    if index < 0:
        index += total
    if not 0 <= index < total:
        raise IndexError('index out of range')
    result = []
    i = 0
    while r:
        if r == 1:
            result.append(pool[i + index])
            break
        while True:
            count_here = comb(n - i + r - 2, r - 1)
            if index < count_here:
                break
            index -= count_here
            i += 1
        result.append(pool[i])
        r -= 1
    return tuple(result)


def product_index(element, *args):
    """Equivalent to ``list(product(*args)).index(element)``.

    The products of *args* can be ordered lexicographically.
    :func:`product_index` computes the first index of *element* without
    computing the previous products.

        >>> product_index([8, 2], range(10), range(5))
        42

    ``ValueError`` will be raised if the given *element* isn't in the
    product of *args*.
    """
    pools = list(map(tuple, args))
    element = tuple(element)
    if len(element) != len(pools):
        raise ValueError('element is not a product of the pools')
    index = 0
    for value, pool in zip(element, pools):
        try:
            i = pool.index(value)
        except ValueError:
            raise ValueError(
                'element is not a product of the pools'
            ) from None
        index = index * len(pool) + i
    return index


def combination_index(element, iterable):
    """Equivalent to ``list(combinations(iterable, r)).index(element)``.

    The subsequences of *iterable* that are of length *r* can be ordered
    lexicographically. :func:`combination_index` computes the index of the
    first *element*, without computing the previous combinations.

        >>> combination_index('adf', 'abcdefg')
        10

    ``ValueError`` will be raised if the given *element* isn't one of the
    combinations of *iterable*.
    """
    element = tuple(element)
    pool = tuple(iterable)
    n, r = len(pool), len(element)
    if r > n:
        raise ValueError('element is not a combination of iterable')
    index = comb(n, r) - 1
    start = 0
    for i, value in enumerate(element):
        try:
            p = pool.index(value, start)
        except ValueError:
            raise ValueError(
                'element is not a combination of iterable'
            ) from None
        index -= comb(n - 1 - p, r - i)
        start = p + 1
    return index


def combination_with_replacement_index(element, iterable):
    """Equivalent to
    ``list(combinations_with_replacement(iterable, r)).index(element)``.

    The subsequences with repetition of *iterable* that are of length *r*
    can be ordered lexicographically.
    :func:`combination_with_replacement_index` computes the index of the
    first *element*, without computing the previous combinations with
    replacement.

        >>> combination_with_replacement_index('adf', 'abcdefg')
        20

    ``ValueError`` will be raised if the given *element* isn't one of the
    combinations with replacement of *iterable*.
    """
    element = tuple(element)
    pool = tuple(iterable)
    n, r = len(pool), len(element)
    if r == 0:
        return 0
    index = comb(n + r - 1, r) - 1
    start = 0
    for i, value in enumerate(element):
        try:
            p = pool.index(value, start)
        except ValueError:
            raise ValueError(
                'element is not a combination with replacement of iterable'
            ) from None
        index -= comb(n - 1 - p + r - 1 - i, r - i)
        start = p
    return index


def permutation_index(element, iterable):
    """Equivalent to ``list(permutations(iterable, r)).index(element)``.

    The subsequences of *iterable* that are of length *r* where order is
    important can be ordered lexicographically. :func:`permutation_index`
    computes the index of the first *element* directly, without computing
    the previous permutations.

        >>> permutation_index([1, 3, 2], range(5))
        19

    ``ValueError`` will be raised if the given *element* isn't one of the
    permutations of *iterable*.
    """
    element = tuple(element)
    pool = list(iterable)
    n, r = len(pool), len(element)
    if r > n:
        raise ValueError('element is not a permutation of iterable')
    index = 0
    for i, value in enumerate(element):
        try:
            p = pool.index(value)
        except ValueError:
            raise ValueError(
                'element is not a permutation of iterable'
            ) from None
        index += p * perm(n - 1 - i, r - 1 - i)
        pool.pop(p)
    return index


def partitions(iterable):
    """Yield all possible order-preserving partitions of *iterable*.

        >>> iterable = 'abc'
        >>> for part in partitions(iterable):
        ...     print([''.join(p) for p in part])
        ['abc']
        ['a', 'bc']
        ['ab', 'c']
        ['a', 'b', 'c']

    This is unrelated to :func:`partition`.
    """
    seq = list(iterable)
    n = len(seq)
    if n == 0:
        yield []
        return
    for mask in range(1 << (n - 1)):
        parts = []
        start = 0
        for i in range(n - 1):
            if mask & (1 << i):
                parts.append(seq[start : i + 1])
                start = i + 1
        parts.append(seq[start:])
        yield parts


def set_partitions_helper(collection, k):
    """Recursive helper for :func:`set_partitions`: yield the partitions
    of *collection* (a list) into exactly *k* non-empty blocks.
    """
    n = len(collection)
    if k == 0:
        if n == 0:
            yield []
        return
    if k > n:
        return
    if k == 1:
        yield [collection]
        return
    first, *rest = collection
    for part in set_partitions_helper(rest, k - 1):
        yield [[first]] + part
    for part in set_partitions_helper(rest, k):
        for i in range(len(part)):
            yield part[:i] + [[first] + part[i]] + part[i + 1 :]


def set_partitions(iterable, k=None, min_size=None, max_size=None):
    """Yield the set partitions of *iterable* into *k* parts. Set partitions
    are not order-preserving.

        >>> iterable = 'abc'
        >>> for part in set_partitions(iterable, 2):
        ...     print([''.join(p) for p in part])
        ['a', 'bc']
        ['ab', 'c']
        ['b', 'ac']

    If *k* is not given, every set partition is generated.

        >>> iterable = 'abc'
        >>> for part in set_partitions(iterable):
        ...     print([''.join(p) for p in part])
        ['abc']
        ['a', 'bc']
        ['ab', 'c']
        ['b', 'ac']
        ['a', 'b', 'c']

    If *min_size* and/or *max_size* are given, the minimum and/or maximum
    size per block in partition is set.

        >>> iterable = 'abc'
        >>> for part in set_partitions(iterable, min_size=2):
        ...     print([''.join(p) for p in part])
        ['abc']
        >>> for part in set_partitions(iterable, max_size=2):
        ...     print([''.join(p) for p in part])
        ['a', 'bc']
        ['ab', 'c']
        ['b', 'ac']
        ['a', 'b', 'c']
    """
    collection = list(iterable)
    n = len(collection)
    if k is not None:
        sizes = [k]
    else:
        sizes = range(0, n + 1) if n == 0 else range(1, n + 1)
    for kk in sizes:
        for part in set_partitions_helper(collection, kk):
            if min_size is not None and any(
                len(block) < min_size for block in part
            ):
                continue
            if max_size is not None and any(
                len(block) > max_size for block in part
            ):
                continue
            yield part


def gray_product(*iterables):
    """Like :func:`itertools.product`, but return tuples in an order such
    that only one element in the generated tuple changes from one iteration
    to the next.

        >>> list(gray_product('AB', 'CD'))
        [('A', 'C'), ('B', 'C'), ('B', 'D'), ('A', 'D')]

    This function consumes all of the input iterables before producing
    output. If any of the input iterables have fewer than two items,
    ``ValueError`` is raised.

    For information on the algorithm, see Knuth's *The Art of Computer
    Programming*, fascicle 2a (loopless reflected mixed-radix Gray
    generation, algorithm H).
    """
    pools = tuple(map(tuple, iterables))
    n = len(pools)
    if any(len(pool) < 2 for pool in pools):
        raise ValueError('all iterables must have at least two items')
    a = [0] * n
    o = [1] * n
    f = list(range(n + 1))
    while True:
        yield tuple(pools[i][a[i]] for i in range(n))
        j = f[0]
        f[0] = 0
        if j == n:
            return
        a[j] += o[j]
        if a[j] == 0 or a[j] == len(pools[j]) - 1:
            o[j] = -o[j]
            f[j] = f[j + 1]
            f[j + 1] = j + 1


def partial_product(*iterables):
    """Yields tuples containing one item from each iterator, with subsequent
    tuples changing a single item at a time by advancing each iterator
    until it is exhausted. This sequence guarantees every value in each
    iterable is output at least once without generating all possible
    combinations.

    This may be useful, for example, when testing an expensive function.

        >>> list(partial_product('AB', 'C', 'DEF'))
        [('A', 'C', 'D'), ('B', 'C', 'D'), ('B', 'C', 'E'), ('B', 'C', 'F')]
    """
    iterators = [iter(it) for it in iterables]
    current = []
    for it in iterators:
        value = next(it, _marker)
        if value is _marker:
            return
        current.append(value)
    yield tuple(current)
    for i, it in enumerate(iterators):
        for value in it:
            current[i] = value
            yield tuple(current)


def circular_shifts(iterable, steps=1):
    """Yield the circular shifts of *iterable*.

        >>> list(circular_shifts(range(4)))
        [(0, 1, 2, 3), (1, 2, 3, 0), (2, 3, 0, 1), (3, 0, 1, 2)]

    Set *steps* to the number of places to rotate to the left
    (or to the right if negative). Defaults to 1.

        >>> list(circular_shifts(range(4), 2))
        [(0, 1, 2, 3), (2, 3, 0, 1)]

        >>> list(circular_shifts(range(4), -1))
        [(0, 1, 2, 3), (3, 0, 1, 2), (2, 3, 0, 1), (1, 2, 3, 0)]
    """
    lst = list(iterable)
    n = len(lst)
    if n == 0:
        return
    if steps == 0:
        raise ValueError('steps should not be zero')
    seen = set()
    shift = 0
    while shift not in seen:
        seen.add(shift)
        yield tuple(lst[shift:] + lst[:shift])
        shift = (shift + steps) % n


def substrings(iterable):
    """Yield all of the substrings of *iterable*.

        >>> [''.join(s) for s in substrings('more')]
        ['m', 'o', 'r', 'e', 'mo', 'or', 're', 'mor', 'ore', 'more']

    Note that non-string iterables can also be subdivided.

        >>> list(substrings([0, 1, 2]))
        [(0,), (1,), (2,), (0, 1), (1, 2), (0, 1, 2)]
    """
    seq = list(iterable)
    n = len(seq)
    for size in range(1, n + 1):
        for i in range(n - size + 1):
            yield tuple(seq[i : i + size])


def substrings_indexes(seq, reverse=False):
    """Yield all substrings and their positions in *seq*.

    The items yielded will be a tuple of the form ``(substr, i, j)``, where
    ``substr == seq[i:j]``.

    This function only works for iterables that support slicing, such as
    ``str`` objects.

        >>> for item in substrings_indexes('more'):
        ...     print(item)
        ('m', 0, 1)
        ('o', 1, 2)
        ('r', 2, 3)
        ('e', 3, 4)
        ('mo', 0, 2)
        ('or', 1, 3)
        ('re', 2, 4)
        ('mor', 0, 3)
        ('ore', 1, 4)
        ('more', 0, 4)

    Set *reverse* to ``True`` to yield the same items in the opposite
    order.
    """
    n = len(seq)
    items = [
        (seq[i : i + size], i, i + size)
        for size in range(1, n + 1)
        for i in range(n - size + 1)
    ]
    if reverse:
        items.reverse()
    yield from items


def stagger(iterable, offsets=(-1, 0, 1), longest=False, fillvalue=None):
    """Yield tuples whose elements are offset from *iterable*.
    The amount by which the `i`-th item in each tuple is offset is given by
    the `i`-th item in *offsets*.

        >>> list(stagger([0, 1, 2, 3]))
        [(None, 0, 1), (0, 1, 2), (1, 2, 3)]
        >>> list(stagger(range(8), offsets=(0, 2, 4)))
        [(0, 2, 4), (1, 3, 5), (2, 4, 6), (3, 5, 7)]

    By default, the sequence will end when the final element of a tuple is
    the last item in the iterable. To continue until the first element of a
    tuple is the last item in the iterable, set *longest* to ``True``::

        >>> list(stagger([0, 1, 2, 3], longest=True))
        [(None, 0, 1), (0, 1, 2), (1, 2, 3), (2, 3, None), (3, None, None)]

    By default, ``None`` will be used to replace offsets beyond the end of
    the sequence. Specify *fillvalue* to use some other value.
    """
    children = tee(iterable, len(offsets))
    return zip_offset(
        *children, offsets=offsets, longest=longest, fillvalue=fillvalue
    )


def zip_offset(*iterables, offsets, longest=False, fillvalue=None):
    """``zip`` the input *iterables* together, but offset the `i`-th
    iterable by the `i`-th item in *offsets*.

        >>> list(zip_offset('0123', 'abcdef', offsets=(0, 1)))
        [('0', 'b'), ('1', 'c'), ('2', 'd'), ('3', 'e')]

    This can be used as a lightweight alternative to SciPy or pandas to
    analyze data sets in which some series have a lead or lag relationship.

    By default, the sequence will end when the shortest iterable is
    exhausted. To continue until the longest iterable is exhausted, set
    *longest* to ``True``.

        >>> list(zip_offset('0123', 'abcdef', offsets=(0, 1), longest=True))
        [('0', 'b'), ('1', 'c'), ('2', 'd'), ('3', 'e'), (None, 'f')]

    By default, ``None`` will be used to replace offsets beyond the end of
    the sequence. Specify *fillvalue* to use some other value.
    """
    if len(iterables) != len(offsets):
        raise ValueError('Length of iterables and offsets must match')
    children = []
    for it, offset in zip(iterables, offsets):
        it = iter(it)
        if offset > 0:
            consume(it, offset)
        elif offset < 0:
            it = chain(repeat(fillvalue, -offset), it)
        children.append(it)
    if longest:
        return zip_longest(*children, fillvalue=fillvalue)
    return zip(*children)


def unzip(iterable):
    """The inverse of :func:`zip`, this function disaggregates the elements
    of the zipped *iterable*.

    The ``i``-th iterable contains the ``i``-th element from each element
    of the zipped iterable. The first element is used to determine the
    length of the remaining elements.

        >>> iterable = [('a', 1), ('b', 2), ('c', 3), ('d', 4)]
        >>> letters, numbers = unzip(iterable)
        >>> list(letters)
        ['a', 'b', 'c', 'd']
        >>> list(numbers)
        [1, 2, 3, 4]

    This is similar to using ``zip(*iterable)``, but it avoids reading
    *iterable* into memory. Note, however, that this function uses
    :func:`itertools.tee` and thus may require significant storage.
    """
    head, iterable = spy(iterable)
    if not head:
        return ()
    tees = tee(iterable, len(head[0]))
    return tuple(map(itemgetter(i), t) for i, t in enumerate(tees))


def sort_together(
    iterables, key_list=(0,), key=None, reverse=False, strict=False
):
    """Return the input iterables sorted together, with *key_list* as the
    priority for sorting. All iterables are trimmed to the length of the
    shortest one.

    This can be used like the sorting function in a spreadsheet. If each
    iterable represents a column of data, the key list determines which
    columns are used for sorting.

    By default, all iterables are sorted using the ``0``-th iterable::

        >>> iterables = [(4, 3, 2, 1), ('a', 'b', 'c', 'd')]
        >>> sort_together(iterables)
        [(1, 2, 3, 4), ('d', 'c', 'b', 'a')]

    Set a different key list to sort according to another iterable.
    Specifying multiple keys dictates how ties are broken::

        >>> iterables = [(3, 1, 2), (0, 1, 0), ('c', 'b', 'a')]
        >>> sort_together(iterables, key_list=(1, 2))
        [(2, 3, 1), (0, 0, 1), ('a', 'c', 'b')]

    To sort by a function of the elements of the iterable, pass a *key*
    function. Its arguments are the elements of the iterables corresponding
    to the key list::

        >>> names = ('a', 'b', 'c')
        >>> lengths = (1, 2, 3)
        >>> widths = (5, 2, 1)
        >>> def area(length, width):
        ...     return length * width
        >>> sort_together([names, lengths, widths], key_list=(1, 2), key=area)
        [('c', 'b', 'a'), (3, 2, 1), (1, 2, 5)]

    Set *reverse* to ``True`` to sort in descending order.

        >>> sort_together([(1, 2, 3), ('c', 'b', 'a')], reverse=True)
        [(3, 2, 1), ('a', 'b', 'c')]

    If the *strict* keyword argument is ``True``, then ``ValueError`` will
    be raised if any of the iterables have different lengths.
    """
    if key is None:
        key = lambda *vals: vals
    if strict:
        arrays = [list(it) for it in iterables]
        if len({len(a) for a in arrays}) > 1:
            raise ValueError('iterables must be of equal length')
        rows = list(zip(*arrays))
    else:
        rows = list(zip(*iterables))
    rows.sort(key=lambda row: key(*(row[i] for i in key_list)), reverse=reverse)
    return list(zip(*rows))


def always_iterable(obj, base_type=(str, bytes)):
    """If *obj* is iterable, return an iterator over its items::

        >>> obj = (1, 2, 3)
        >>> list(always_iterable(obj))
        [1, 2, 3]

    If *obj* is not iterable, return a one-item iterable containing *obj*::

        >>> obj = 1
        >>> list(always_iterable(obj))
        [1]

    If *obj* is ``None``, return an empty iterable:

        >>> obj = None
        >>> list(always_iterable(None))
        []

    By default, binary and text strings are not considered iterable::

        >>> obj = 'foo'
        >>> list(always_iterable(obj))
        ['foo']

    If *base_type* is set, objects for which ``isinstance(obj, base_type)``
    returns ``True`` won't be considered iterable.

        >>> obj = {'a': 1}
        >>> list(always_iterable(obj))  # Iterate over the dict's keys
        ['a']
        >>> list(always_iterable(obj, base_type=dict))  # Treat dicts as a unit
        [{'a': 1}]

    Set *base_type* to ``None`` to avoid any special handling and treat
    objects Python considers iterable as iterable:

        >>> obj = 'foo'
        >>> list(always_iterable(obj, base_type=None))
        ['f', 'o', 'o']
    """
    if obj is None:
        return iter(())
    if base_type is not None and isinstance(obj, base_type):
        return iter((obj,))
    try:
        return iter(obj)
    except TypeError:
        return iter((obj,))


def always_reversible(iterable):
    """An extension of :func:`reversed` that supports all iterables, not
    just those which implement the ``Reversible`` or ``Sequence``
    protocols.

        >>> print(*always_reversible(x for x in range(3)))
        2 1 0

    If the iterable is already reversible, this function returns the
    result of :func:`reversed()`. If the iterable is not reversible,
    this function will cache the remaining items in the iterable and
    yield them in reverse order, which may require significant storage.
    """
    try:
        return reversed(iterable)
    except TypeError:
        return reversed(list(iterable))


def collapse(iterable, base_type=None, levels=None):
    """Flatten an iterable with multiple levels of nesting (e.g., a list of
    lists of tuples) into non-iterable types.

        >>> iterable = [(1, 2), ([3, 4], [[5], [6]])]
        >>> list(collapse(iterable))
        [1, 2, 3, 4, 5, 6]

    Binary and text strings are not considered iterable and
    will not be collapsed.

    To avoid collapsing other types, specify *base_type*:

        >>> iterable = ['ab', ('cd', 'ef'), ['gh', 'ij']]
        >>> list(collapse(iterable, base_type=tuple))
        ['ab', ('cd', 'ef'), 'gh', 'ij']

    Specify *levels* to stop flattening after a certain level:

        >>> iterable = [('a', ['b']), ('c', ['d'])]
        >>> list(collapse(iterable))  # Fully flattened
        ['a', 'b', 'c', 'd']
        >>> list(collapse(iterable, levels=1))  # Only one level flattened
        ['a', ['b'], 'c', ['d']]
    """

    def walk(node, level):
        if (
            (levels is not None and level > levels)
            or isinstance(node, (str, bytes))
            or (base_type is not None and isinstance(node, base_type))
        ):
            yield node
            return
        try:
            tree = iter(node)
        except TypeError:
            yield node
            return
        for child in tree:
            yield from walk(child, level + 1)

    yield from walk(iterable, 0)


def side_effect(func, iterable, chunk_size=None, before=None, after=None):
    """Invoke *func* on each item in *iterable* (or on each *chunk_size*
    group of items) before yielding the item.

    `func` must be a function that takes a single argument. Its return
    value will be discarded.

    *before* and *after* are optional functions that take no arguments.
    They will be executed before iteration starts and after it ends,
    respectively.

    `side_effect` can be used for logging, updating progress bars, or
    anything that is not functionally "pure."

    Emitting a status message:

        >>> from more_itertools import consume
        >>> func = lambda item: print('Received {}'.format(item))
        >>> consume(side_effect(func, range(2)))
        Received 0
        Received 1

    Operating on chunks of items:

        >>> pair_sums = []
        >>> func = lambda chunk: pair_sums.append(sum(chunk))
        >>> list(side_effect(func, [0, 1, 2, 3, 4, 5], 2))
        [0, 1, 2, 3, 4, 5]
        >>> list(pair_sums)
        [1, 5, 9]

    Writing to a file-like object:

        >>> from io import StringIO
        >>> from more_itertools import consume
        >>> f = StringIO()
        >>> func = lambda x: print(x, file=f)
        >>> before = lambda: print(u'HEADER', file=f)
        >>> after = f.close
        >>> it = [u'a', u'b', u'c']
        >>> consume(side_effect(func, it, before=before, after=after))
        >>> f.closed
        True
    """
    if before is not None:
        before()
    try:
        if chunk_size is None:
            for item in iterable:
                func(item)
                yield item
        else:
            for chunk in chunked(iterable, chunk_size):
                func(chunk)
                yield from chunk
    finally:
        if after is not None:
            after()


def unique_to_each(*iterables):
    """Return the elements from each of the input iterables that aren't in
    the other input iterables.

    For example, suppose you have a set of packages, each with a set of
    dependencies::

        {'pkg_1': {'A', 'B'}, 'pkg_2': {'B', 'C'}, 'pkg_3': {'B', 'D'}}

    If you remove one package, which dependencies can also be removed?

    If ``pkg_1`` is removed, then ``A`` is no longer necessary - it is not
    associated with ``pkg_2`` or ``pkg_3``. Similarly, ``C`` is only needed
    for ``pkg_2``, and ``D`` is only needed for ``pkg_3``::

        >>> unique_to_each({'A', 'B'}, {'B', 'C'}, {'B', 'D'})
        [['A'], ['C'], ['D']]

    If there are duplicates in one input iterable that aren't in the others
    they will be duplicated in the output. Input order is preserved::

        >>> unique_to_each("mississippi", "missouri")
        [['p', 'p'], ['o', 'u', 'r']]

    It is assumed that the elements of each iterable are hashable.
    """
    pool = Counter(chain.from_iterable(map(set, iterables)))
    return [[x for x in it if pool[x] == 1] for it in iterables]


def repeat_last(iterable, default=None):
    """After the *iterable* is exhausted, keep yielding its last element.

        >>> from itertools import islice
        >>> list(islice(repeat_last(range(3)), 5))
        [0, 1, 2, 2, 2]

    If the iterable is empty, yield *default* forever::

        >>> list(islice(repeat_last(range(0), 42), 5))
        [42, 42, 42, 42, 42]
    """
    item = default
    for item in iterable:
        yield item
    yield from repeat(item)


def with_iter(context_manager):
    """Wrap an iterable in a ``with`` statement, so it closes once exhausted.

    For example, this will close the file when the iterator is exhausted::

        upper_lines = (line.upper() for line in with_iter(open('foo')))

    Any context manager which returns an iterable is a candidate for
    ``with_iter``.
    """
    with context_manager as iterable:
        yield from iterable


def intersperse(e, iterable, n=1):
    """Intersperse filler element *e* among the items in *iterable*, leaving
    *n* items between each filler element.

        >>> list(intersperse('!', [1, 2, 3, 4, 5]))
        [1, '!', 2, '!', 3, '!', 4, '!', 5]

        >>> list(intersperse(None, [1, 2, 3, 4, 5], n=2))
        [1, 2, None, 3, 4, None, 5]
    """
    if n < 1:
        raise ValueError('n must be > 0')
    it = iter(iterable)
    head = list(islice(it, n))
    while head:
        yield from head
        head = list(islice(it, n))
        if head:
            yield e


def count_cycle(iterable, n=None):
    """Cycle through the items from *iterable* up to *n* times, yielding
    the number of completed cycles along with each item. If *n* is omitted
    the process repeats indefinitely.

        >>> list(count_cycle('AB', 3))
        [(0, 'A'), (0, 'B'), (1, 'A'), (1, 'B'), (2, 'A'), (2, 'B')]
    """
    iterable = tuple(iterable)
    if not iterable:
        return iter(())
    counter = count() if n is None else range(n)
    return ((i, item) for i in counter for item in iterable)


def mark_ends(iterable):
    """Yield 3-tuples of the form ``(is_first, is_last, item)``.

        >>> list(mark_ends('ABC'))
        [(True, False, 'A'), (False, False, 'B'), (False, True, 'C')]

    Use this when looping over an iterable to take special action on its
    first and/or last items:

        >>> iterable = ['Header', 100, 200, 'Footer']
        >>> total = 0
        >>> for is_first, is_last, item in mark_ends(iterable):
        ...     if is_first:
        ...         continue  # Skip the header
        ...     if is_last:
        ...         continue  # Skip the footer
        ...     total += item
        >>> print(total)
        300
    """
    it = iter(iterable)
    head = next(it, _marker)
    if head is _marker:
        return
    item = head
    is_first = True
    for nxt in it:
        yield is_first, False, item
        is_first = False
        item = nxt
    yield is_first, True, item


def longest_common_prefix(iterables):
    """Yield elements of the longest common prefix among given *iterables*.

        >>> ''.join(longest_common_prefix(['abcd', 'abc', 'abf']))
        'ab'

    """
    for tup in zip(*iterables):
        if all_equal(tup):
            yield tup[0]
        else:
            return


def lstrip(iterable, pred):
    """Yield the items from *iterable*, but strip any from the beginning
    for which *pred* returns ``True``.

    For example, to remove a set of items from the start of an iterable:

        >>> iterable = (None, False, None, 1, 2, None, 3, False, None)
        >>> pred = lambda x: x in {None, False, ''}
        >>> list(lstrip(iterable, pred))
        [1, 2, None, 3, False, None]

    This function is analogous to :func:`str.lstrip`, and is essentially
    a wrapper for :func:`itertools.dropwhile`.
    """
    it = iter(iterable)
    for item in it:
        if not pred(item):
            yield item
            break
    yield from it


def rstrip(iterable, pred):
    """Yield the items from *iterable*, but strip any from the end
    for which *pred* returns ``True``.

    For example, to remove a set of items from the end of an iterable:

        >>> iterable = (None, False, None, 1, 2, None, 3, False, None)
        >>> pred = lambda x: x in {None, False, ''}
        >>> list(rstrip(iterable, pred))
        [None, False, None, 1, 2, None, 3]

    This function is analogous to :func:`str.rstrip`.
    """
    buffer = []
    for item in iterable:
        if pred(item):
            buffer.append(item)
        else:
            if buffer:
                yield from buffer
                buffer = []
            yield item


def strip(iterable, pred):
    """Yield the items from *iterable*, but strip any from the
    beginning and end for which *pred* returns ``True``.

    For example, to remove a set of items from both ends of an iterable:

        >>> iterable = (None, False, None, 1, 2, None, 3, False, None)
        >>> pred = lambda x: x in {None, False, ''}
        >>> list(strip(iterable, pred))
        [1, 2, None, 3]

    This function is analogous to :func:`str.strip`.
    """
    return rstrip(lstrip(iterable, pred), pred)


def locate(iterable, pred=bool, window_size=None):
    """Yield the index of each item in *iterable* for which *pred* returns
    ``True``.

    *pred* defaults to :func:`bool`, which will select truthy items:

        >>> list(locate([0, 1, 1, 0, 1, 0, 0]))
        [1, 2, 4]

    Set *pred* to a custom function to, e.g., find the indexes for a
    particular item:

        >>> list(locate(['a', 'b', 'c', 'b'], lambda x: x == 'b'))
        [1, 3]

    If *window_size* is given, then the *pred* function will be called with
    that many items. This enables searching for sub-sequences:

        >>> iterable = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
        >>> pred = lambda *args: args == (1, 2, 3)
        >>> list(locate(iterable, pred=pred, window_size=3))
        [1, 5, 9]

    Use with :func:`seekable` to find indexes and then retrieve the
    associated items.
    """
    if window_size is None:
        return (i for i, item in enumerate(iterable) if pred(item))
    if window_size < 1:
        raise ValueError('window_size must be at least 1')
    windows = windowed(iterable, window_size, fillvalue=_marker)
    return (
        i
        for i, w in enumerate(windows)
        if pred(*(x for x in w if x is not _marker))
    )


def rlocate(iterable, pred=bool, window_size=None):
    """Yield the index of each item in *iterable* for which *pred* returns
    ``True``, starting from the right and moving left.

    *pred* defaults to :func:`bool`, which will select truthy items:

        >>> list(rlocate([0, 1, 1, 0, 1, 0, 0]))  # Truthy at 1, 2, and 4
        [4, 2, 1]

    Set *pred* to a custom function to, e.g., find the indexes for a
    particular item:

        >>> iterator = iter('abcb')
        >>> pred = lambda x: x == 'b'
        >>> list(rlocate(iterator, pred))
        [3, 1]

    If *window_size* is given, then the *pred* function will be called with
    that many items. This enables searching for sub-sequences:

        >>> iterable = [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3]
        >>> pred = lambda *args: args == (1, 2, 3)
        >>> list(rlocate(iterable, pred=pred, window_size=3))
        [9, 5, 1]

    Beware, this function won't return anything for infinite iterables.
    If *iterable* is reversible, ``rlocate`` will reverse it and search
    from the right. Otherwise, it will search from the left and return
    the results in reverse order.

    See :func:`locate` for other example applications.
    """
    if window_size is None:
        try:
            len_iter = len(iterable)
            return (
                len_iter - 1 - i for i in locate(reversed(iterable), pred)
            )
        except TypeError:
            return reversed(list(locate(iterable, pred)))
    if isinstance(iterable, Sequence):
        n = len(iterable)
        return (
            n - i - window_size
            for i in locate(
                reversed(iterable),
                lambda *w: pred(*reversed(w)),
                window_size,
            )
        )
    return reversed(list(locate(iterable, pred, window_size)))


def windowed_complete(iterable, n):
    """Yield ``(beginning, middle, end)`` tuples, where:

    * Each ``middle`` has *n* items from *iterable*
    * Each ``beginning`` has the items before the ones in ``middle``
    * Each ``end`` has the items after the ones in ``middle``

        >>> iterable = range(7)
        >>> n = 3
        >>> for beginning, middle, end in windowed_complete(iterable, n):
        ...     print(beginning, middle, end)
        () (0, 1, 2) (3, 4, 5, 6)
        (0,) (1, 2, 3) (4, 5, 6)
        (0, 1) (2, 3, 4) (5, 6)
        (0, 1, 2) (3, 4, 5) (6,)
        (0, 1, 2, 3) (4, 5, 6) ()

    Note that *n* must be at least 0 and at most equal to the length of
    *iterable*.

    This function will exhaust the iterable and may require significant
    storage.
    """
    seq = tuple(iterable)
    size = len(seq)
    if n < 0 or n > size:
        raise ValueError('n must be between 0 and len(iterable)')
    for i in range(size - n + 1):
        yield seq[:i], seq[i : i + n], seq[i + n :]


def all_unique(iterable, key=None):
    """Returns ``True`` if all the elements of *iterable* are unique (no two
    elements are equal).

        >>> all_unique('ABCB')
        False

    If a *key* function is specified, it will be used to make comparisons.

        >>> all_unique('ABCb')
        True
        >>> all_unique('ABCb', str.lower)
        False

    The function returns as soon as the first non-unique element is
    encountered. Iterables with a mix of hashable and unhashable items can
    be used, but the function will be slower for unhashable items.
    """
    seen_set = set()
    seen_list = []
    use_key = key is not None
    for item in iterable:
        k = key(item) if use_key else item
        try:
            if k in seen_set:
                return False
            seen_set.add(k)
        except TypeError:
            if k in seen_list:
                return False
            seen_list.append(k)
    return True


def is_sorted(iterable, key=None, reverse=False, strict=False):
    """Returns ``True`` if the items of iterable are in sorted order, and
    ``False`` otherwise. *key* and *reverse* have the same meaning that they
    do in the built-in :func:`sorted` function.

        >>> is_sorted(['1', '2', '3', '4', '5'], key=int)
        True
        >>> is_sorted([5, 4, 3, 1, 2], reverse=True)
        False

    If *strict*, tests for strict sorting, that is, returns ``False`` if
    equal elements are found:

        >>> is_sorted([1, 2, 2])
        True
        >>> is_sorted([1, 2, 2], strict=True)
        False

    The function returns ``False`` after encountering the first out-of-order
    item, which means it may produce results that differ from the built-in
    :func:`sorted` function for objects with unusual comparison dynamics
    (like ``math.nan``). If there are no out-of-order items, the iterable is
    exhausted.
    """
    it = iterable if key is None else map(key, iterable)
    a, b = tee(it)
    next(b, None)
    if reverse:
        if strict:
            return all(y < x for x, y in zip(a, b))
        return all(y <= x for x, y in zip(a, b))
    if strict:
        return all(x < y for x, y in zip(a, b))
    return all(x <= y for x, y in zip(a, b))


def zip_broadcast(*objects, scalar_types=(str, bytes), strict=False):
    """A version of :func:`zip` that "broadcasts" any scalar
    (i.e., non-iterable) items into output tuples.

        >>> iterable_1 = [1, 2, 3]
        >>> iterable_2 = ['a', 'b', 'c']
        >>> scalar = '_'
        >>> list(zip_broadcast(iterable_1, iterable_2, scalar))
        [(1, 'a', '_'), (2, 'b', '_'), (3, 'c', '_')]

    The *scalar_types* keyword argument determines what types are
    considered scalar. It is set to ``(str, bytes)`` by default. Set it to
    ``None`` to treat strings and byte strings as iterable:

        >>> list(zip_broadcast('abc', 0, 'xyz', scalar_types=None))
        [('a', 0, 'x'), ('b', 0, 'y'), ('c', 0, 'z')]

    If the *strict* keyword argument is ``True``, then ``ValueError`` will
    be raised if any of the iterables have different lengths.
    """

    def is_scalar(obj):
        if scalar_types is not None and isinstance(obj, scalar_types):
            return True
        try:
            iter(obj)
        except TypeError:
            return True
        return False

    iterators = [
        repeat(obj) if is_scalar(obj) else iter(obj) for obj in objects
    ]
    if not strict:
        return zip(*iterators)
    marker = object()

    def strict_gen():
        for tup in zip_longest(*iterators, fillvalue=marker):
            if any(x is marker for x in tup):
                raise ValueError('iterables have different lengths')
            yield tup

    return strict_gen()


def value_chain(*args):
    """Yield all arguments passed to the function in the same order in which
    they were passed. If an argument itself is iterable then iterate over
    its values.

        >>> list(value_chain(1, 2, 3, [4, 5, 6]))
        [1, 2, 3, 4, 5, 6]

    Binary and text strings are not considered iterable and are emitted
    as-is:

        >>> list(value_chain('12', '34', ['56', '78']))
        ['12', '34', '56', '78']

    Pre- or postpend a single element to an iterable:

        >>> list(value_chain(1, [2, 3, 4, 5, 6]))
        [1, 2, 3, 4, 5, 6]
        >>> list(value_chain([1, 2, 3, 4, 5], 6))
        [1, 2, 3, 4, 5, 6]

    Multiple levels of nesting are not flattened.
    """
    for value in args:
        if isinstance(value, (str, bytes)):
            yield value
        else:
            try:
                yield from value
            except TypeError:
                yield value


def constrained_batches(
    iterable, max_size, max_count=None, get_len=len, strict=True
):
    """Yield batches of items from *iterable* with a combined size limited by
    *max_size*.

        >>> iterable = [b'12345', b'123', b'12345678', b'1', b'1', b'12', b'1']
        >>> list(constrained_batches(iterable, 10))
        [(b'12345', b'123'), (b'12345678', b'1', b'1'), (b'12', b'1')]

    If a *max_count* is supplied, the number of items per batch is also
    limited:

        >>> iterable = [b'12345', b'123', b'12345678', b'1', b'1', b'12', b'1']
        >>> list(constrained_batches(iterable, 10, max_count=2))
        [(b'12345', b'123'), (b'12345678', b'1'), (b'1', b'12'), (b'1',)]

    If a *get_len* function is supplied, use that instead of :func:`len` to
    determine item size.

    If *strict* is ``True``, raise ``ValueError`` if any single item is
    bigger than *max_size*. Otherwise, allow single items to exceed
    *max_size*.
    """
    batch = []
    size = 0
    count = 0
    for item in iterable:
        item_len = get_len(item)
        if strict and item_len > max_size:
            raise ValueError('item size exceeds max_size')
        if batch and (
            size + item_len > max_size
            or (max_count is not None and count >= max_count)
        ):
            yield tuple(batch)
            batch = []
            size = 0
            count = 0
        batch.append(item)
        size += item_len
        count += 1
    if batch:
        yield tuple(batch)


def takewhile_inclusive(predicate, iterable):
    """A variant of :func:`takewhile` that yields one additional element.

        >>> list(takewhile_inclusive(lambda x: x < 5, [1, 4, 6, 4, 1]))
        [1, 4, 6]

    :func:`takewhile` would return ``[1, 4]``.
    """
    for x in iterable:
        yield x
        if not predicate(x):
            return


def outer_product(func, xs, ys, *args, **kwargs):
    """A generalized outer product that applies a binary function to all
    pairs of items. Returns a 2D matrix with ``len(xs)`` rows and
    ``len(ys)`` columns.
    Also accepts ``*args`` and ``**kwargs`` that are passed to ``func``.

    Multiplication table:

        >>> from operator import mul
        >>> list(outer_product(mul, range(1, 4), range(1, 6)))
        [(1, 2, 3, 4, 5), (2, 4, 6, 8, 10), (3, 6, 9, 12, 15)]

    Cross tabulation:

        >>> from collections import Counter
        >>> xs = ['A', 'B', 'A', 'A', 'B', 'B', 'A', 'A', 'B', 'B']
        >>> ys = ['X', 'X', 'X', 'Y', 'Z', 'Z', 'Y', 'Y', 'Z', 'Z']
        >>> pair_counts = Counter(zip(xs, ys))
        >>> count_rows = lambda x, y: pair_counts[x, y]
        >>> list(outer_product(count_rows, sorted(set(xs)), sorted(set(ys))))
        [(2, 3, 0), (1, 0, 4)]

    Usage with ``*args`` and ``**kwargs``:

        >>> animals = ['cat', 'wolf', 'mouse']
        >>> list(outer_product(min, animals, animals, key=len))
        [('cat', 'cat', 'cat'), ('cat', 'wolf', 'wolf'), ('cat', 'wolf', 'mouse')]
    """
    xs = tuple(xs)
    ys = tuple(ys)
    return (
        tuple(func(x, y, *args, **kwargs) for y in ys) for x in xs
    )


def iter_suppress(iterable, *exceptions):
    """Yield each of the items from *iterable*. If the iteration raises one
    of the specified *exceptions*, that exception will be suppressed and
    iteration will stop.

        >>> from itertools import chain
        >>> def breaks_at_five(x):
        ...     while True:
        ...         if x >= 5:
        ...             raise RuntimeError
        ...         yield x
        ...         x += 1
        >>> it_1 = iter_suppress(breaks_at_five(1), RuntimeError)
        >>> it_2 = iter_suppress(breaks_at_five(2), RuntimeError)
        >>> list(chain(it_1, it_2))
        [1, 2, 3, 4, 2, 3, 4]
    """
    it = iter(iterable)
    while True:
        try:
            yield next(it)
        except StopIteration:
            return
        except exceptions:
            return


def filter_map(func, iterable):
    """Apply *func* to every element of *iterable*, yielding only those
    which are not ``None``.

        >>> elems = ['1', 'a', '2', 'b', '3']
        >>> list(filter_map(lambda s: int(s) if s.isnumeric() else None, elems))
        [1, 2, 3]
    """
    for x in iterable:
        result = func(x)
        if result is not None:
            yield result


def powerset_of_sets(iterable, *, baseset=set):
    """Yields all possible subsets of the iterable.

        >>> list(powerset_of_sets([1, 2, 3]))  # doctest: +SKIP
        [set(), {1}, {2}, {3}, {1, 2}, {1, 3}, {2, 3}, {1, 2, 3}]
        >>> list(powerset_of_sets([1, 1, 0]))  # doctest: +SKIP
        [set(), {1}, {0}, {0, 1}]

    :func:`powerset_of_sets` takes care to minimize the number
    of hash operations performed.

    The *baseset* parameter determines what kind of sets are
    constructed, either *set* or *frozenset*.
    """
    sets = tuple(baseset([x]) for x in dict.fromkeys(iterable))
    for r in range(len(sets) + 1):
        yield from map(
            lambda combo: baseset().union(*combo), combinations(sets, r)
        )


def join_mappings(**field_to_map):
    """Joins multiple mappings together using their common keys.

        >>> user_scores = {'elliot': 50, 'claris': 60}
        >>> user_times = {'elliot': 30, 'claris': 40}
        >>> join_mappings(score=user_scores, time=user_times)
        {'elliot': {'score': 50, 'time': 30}, 'claris': {'score': 60, 'time': 40}}
    """
    ret = {}
    for field, mapping in field_to_map.items():
        for key, value in mapping.items():
            ret.setdefault(key, {})[field] = value
    return ret


def argmin(iterable, *, key=None):
    """Index of the first occurrence of a minimum value in an iterable.

        >>> argmin('efghabcdijkl')
        4
        >>> argmin([3, 2, 1, 0, 4, 2, 1, 0])
        3

    For example, look up a label corresponding to the position
    of a value that minimizes a cost function::

        >>> def cost(x):
        ...     "Days for a wound to heal given a subject's age."
        ...     return x**2 - 20*x + 150
        ...
        >>> labels =  ['homer', 'marge', 'bart', 'lisa', 'maggie']
        >>> ages =    [  35,      30,      10,      9,      1    ]

        # Fastest healing family member
        >>> labels[argmin(ages, key=cost)]
        'bart'

        # Age with fastest healing
        >>> min(ages, key=cost)
        10
    """
    if key is not None:
        return min(enumerate(iterable), key=lambda t: key(t[1]))[0]
    return min(enumerate(iterable), key=itemgetter(1))[0]


def argmax(iterable, *, key=None):
    """Index of the first occurrence of a maximum value in an iterable.

        >>> argmax('abcdefghabcd')
        7
        >>> argmax([0, 1, 2, 3, 3, 2, 1, 0])
        3

    For example, identify the best machine learning model::

        >>> models =   ['svm', 'random forest', 'knn', 'naïve bayes']
        >>> accuracy = [  68,        61,          84,       72      ]

        # Most accurate model
        >>> models[argmax(accuracy)]
        'knn'

        # Best accuracy
        >>> max(accuracy)
        84
    """
    if key is not None:
        return max(enumerate(iterable), key=lambda t: key(t[1]))[0]
    return max(enumerate(iterable), key=itemgetter(1))[0]


def extract(iterable, indices):
    """Yield values at the specified indices.

    Example:

        >>> data = 'abcdefghijklmnopqrstuvwxyz'
        >>> list(extract(data, [7, 4, 11, 11, 14]))
        ['h', 'e', 'l', 'l', 'o']

    The *iterable* is consumed lazily and can be infinite.
    The *indices* are consumed immediately and must be finite.

    Raises ``IndexError`` if an index lies beyond the iterable.
    Raises ``ValueError`` for negative indices.
    """
    indices = tuple(indices)
    if any(i < 0 for i in indices):
        raise ValueError('indices must be non-negative')
    if not indices:
        return
    needed = set(indices)
    cache = {}
    for i, value in enumerate(iterable):
        if i in needed:
            cache[i] = value
            if len(cache) == len(needed):
                break
    if len(cache) != len(needed):
        raise IndexError('index out of range in extract()')
    for i in indices:
        yield cache[i]


def interleave_randomly(*iterables):
    """Repeatedly select one of the input *iterables* at random and yield
    the next item from it.

        >>> iterables = [1, 2, 3], 'abc', (True, False, None)
        >>> list(interleave_randomly(*iterables))  # doctest: +SKIP
        ['a', 'b', 1, 'c', True, False, None, 2, 3]

    The relative order of the items in each input iterable will be
    preserved. Note the sequences of items with this property are not
    equally likely to be generated.
    """
    iterators = [iter(it) for it in iterables]
    while iterators:
        i = randrange(len(iterators))
        try:
            yield next(iterators[i])
        except StopIteration:
            iterators.pop(i)


def exactly_n(iterable, n, predicate=bool):
    """Return ``True`` if exactly ``n`` items in the iterable are ``True``
    according to the *predicate* function.

        >>> exactly_n([True, True, False], 2)
        True
        >>> exactly_n([True, True, False], 1)
        False
        >>> exactly_n([0, 1, 2, 3, 4, 5], 3, lambda x: x < 3)
        True

    The iterable will be advanced until ``n + 1`` truthy items are
    encountered, so avoid calling it on infinite iterables.
    """
    return len(list(islice(filter(predicate, iterable), n + 1))) == n


def consecutive_groups(iterable, ordering=None):
    """Yield groups of consecutive items using :func:`itertools.groupby`.
    The *ordering* function determines whether two items are adjacent by
    returning their position.

    By default, the ordering function is the identity function. This is
    suitable for finding runs of numbers:

        >>> iterable = [1, 10, 11, 12, 20, 30, 31, 32, 33, 40]
        >>> for group in consecutive_groups(iterable):
        ...     print(list(group))
        [1]
        [10, 11, 12]
        [20]
        [30, 31, 32, 33]
        [40]

    For finding runs of adjacent letters, try using the :func:`ord`
    function to convert letters to ordinals.

        >>> iterable = 'abcdfgilmnop'
        >>> ordering = ord
        >>> for group in consecutive_groups(iterable, ordering):
        ...     print(list(group))
        ['a', 'b', 'c', 'd']
        ['f', 'g']
        ['i']
        ['l', 'm', 'n', 'o', 'p']

    Each group of consecutive items is an iterator that shares its source
    with *iterable*. When an output group is advanced, the previous group
    is no longer available unless its elements are copied (e.g., into a
    ``list``).
    """
    if ordering is None:
        ordering = lambda x: x
    for _, g in groupby(
        enumerate(iterable), key=lambda t: ordering(t[1]) - t[0]
    ):
        yield (item for _, item in g)


def doublestarmap(func, iterable):
    """Apply *func* to every item of *iterable* by dictionary unpacking
    the item into *func*.

    The difference between :func:`itertools.starmap` and
    :func:`doublestarmap` parallels the distinction between ``func(*a)``
    and ``func(**a)``.

        >>> iterable = [{'a': 1, 'b': 2}, {'a': 40, 'b': 60}]
        >>> list(doublestarmap(lambda a, b: a + b, iterable))
        [3, 100]

    ``TypeError`` will be raised if *func*'s signature doesn't match the
    mapping contained in *iterable* or if *iterable* does not contain
    mappings.
    """
    for item in iterable:
        yield func(**item)


def _sample_unweighted(iterator, k, strict):
    # Algorithm L in the 1994 paper by Kim-Hung Li:
    # "Reservoir-Sampling Algorithms of Time Complexity O(n(1+log(N/n)))".
    if k < 0:
        raise ValueError('k must be non-negative')
    if k == 0:
        return []
    reservoir = list(islice(iterator, k))
    if len(reservoir) < k:
        if strict:
            raise ValueError('Sample larger than population')
        shuffle(reservoir)
        return reservoir

    w = exp(log(random()) / k)
    while True:
        skip = floor(log(random()) / log(1 - w))
        try:
            consume(iterator, skip)
            reservoir[randrange(k)] = next(iterator)
        except StopIteration:
            break
        w *= exp(log(random()) / k)
    shuffle(reservoir)
    return reservoir


def _sample_weighted(iterator, k, weights, strict):
    # Weighted reservoir sampling in the spirit of "A-ExpJ" from the 2006
    # paper by Efraimidis et al.: "Weighted random sampling with a
    # reservoir". Log-transform for numerical stability for weights that
    # are small/large: key = log(u) / w, larger keys win.
    if k < 0:
        raise ValueError('k must be non-negative')
    reservoir = []  # min-heap of (key, serial, item)
    n = 0
    for item in iterator:
        w = next(weights, _marker)
        if w is _marker:
            raise ValueError('weights shorter than population')
        if w < 0:
            raise ValueError('negative weight')
        n += 1
        if w == 0 or k == 0:
            continue
        key = log(random()) / w
        if len(reservoir) < k:
            heappush(reservoir, (key, n, item))
        elif key > reservoir[0][0]:
            heapreplace(reservoir, (key, n, item))
    if strict and n < k:
        raise ValueError('Sample larger than population')
    shuffle(reservoir)
    return [item for _, _, item in reservoir]


def _sample_counted(population, k, counts, strict):
    # Feed-forward Algorithm R reservoir honoring per-element occurrence
    # counts.
    if k < 0:
        raise ValueError('k must be non-negative')
    reservoir = []
    n = 0

    def feed(item):
        nonlocal n
        n += 1
        if len(reservoir) < k:
            reservoir.append(item)
        else:
            j = randrange(n)
            if j < k:
                reservoir[j] = item

    for item in population:
        c = next(counts, _marker)
        if c is _marker:
            raise ValueError('counts shorter than population')
        if c < 0:
            raise ValueError('negative count')
        for _ in range(c):
            feed(item)
    if strict and n < k:
        raise ValueError('Sample larger than population')
    shuffle(reservoir)
    return reservoir


def sample(iterable, k, weights=None, *, counts=None, strict=False):
    """Return a *k*-length list of elements chosen (without replacement)
    from the *iterable*. Like :func:`random.sample`, but works on iterables
    of unknown length.

        >>> iterable = range(100)
        >>> sample(iterable, 5)  # doctest: +SKIP
        [81, 60, 96, 16, 4]

    For iterables with repeated elements, you may supply *counts* to
    indicate the repeats. Or supply *weights* to change the selection
    probability of each item.

    If the length of *iterable* is less than *k*, ``ValueError`` is raised
    when *strict* is ``True``; otherwise all items are returned in shuffled
    order.
    """
    iterator = iter(iterable)
    if weights is not None:
        if counts is not None:
            raise TypeError('weights and counts are mutually exclusive')
        return _sample_weighted(iterator, k, iter(weights), strict)
    if counts is not None:
        return _sample_counted(iterator, k, iter(counts), strict)
    return _sample_unweighted(iterator, k, strict)


def _nth_prime_ub(n):
    """Upper bound for the nth prime (counting from 1)."""
    if n < 6:
        return 2.5 * n
    if n < 20:
        return n * (log(n) + log(log(n)))
    x = n * (log(n) + log(log(n)) - 0.5)
    return ceil(2 * x) / 2


def _nth_prime_bounds(n):
    """Bounds for the nth prime (counting from 1): lb < p_n < ub."""
    # At and above 688,383, the lb/ub spread is under 0.003 * p_n.
    if n < 6:
        return (0.5 * n, 2.5 * n)
    ln = log(n)
    lln = log(ln)
    if n >= 688_383:
        lb = n * (ln + lln - 1 + (lln - 2.1) / ln)
        ub = n * (ln + lln - 1 + (lln - 2.0) / ln)
        return (lb, ub)
    lb = n * (ln + lln - 1)
    ub = _nth_prime_ub(n)
    return (lb, ub)


def nth_prime(n, *, approximate=False):
    """Return the nth prime (counting from 0).

        >>> nth_prime(0)
        2
        >>> nth_prime(100)
        547

    If *approximate* is set to True, will return a prime close
    to the nth prime. The estimation is much faster than computing
    an exact result.

        >>> nth_prime(200_000_000, approximate=True)  # doctest: +SKIP
        4217820427
    """
    if n < 0:
        raise ValueError('n must be non-negative')
    if n < len(_primes_below_211):
        return _primes_below_211[n]
    lb, ub = _nth_prime_bounds(n + 1)
    if approximate:
        guess = int((lb + ub) / 2)
        if guess % 2 == 0:
            guess += 1
        while not is_prime(guess):
            guess += 2
        return guess
    limit = int(ub) + 2
    return next(islice(sieve(limit), n, None))


def _complex_sumprod(v1, v2):
    """High precision sumprod() for complex numbers.
    Used by :func:`dft` and :func:`idft`.
    """
    real = fsum(a.real * b.real - a.imag * b.imag for a, b in zip(v1, v2))
    imag = fsum(a.real * b.imag + a.imag * b.real for a, b in zip(v1, v2))
    return complex(real, imag)


def dft(xarr):
    """Discrete Fourier Transform. *xarr* is a sequence of complex numbers.
    Yields the components of the corresponding transformed output vector.

        >>> import cmath
        >>> xarr = [1, 2-1j, -1j, -1+2j]  # time domain
        >>> Xarr = [2, -2-2j, -2j, 4+4j]  # frequency domain
        >>> all(map(cmath.isclose, dft(xarr), Xarr))
        True

    Inputs are restricted to numeric types that can add and multiply
    with a complex number. This includes int, float, complex, and
    Fraction, but excludes Decimal.

    See :func:`idft` for the inverse Discrete Fourier Transform.
    """
    xarr = list(xarr)
    n = len(xarr)
    for k in range(n):
        roots = [cmath.exp(-2j * pi * (k * i / n)) for i in range(n)]
        yield _complex_sumprod(xarr, roots)


def idft(Xarr):
    """Inverse Discrete Fourier Transform. *Xarr* is a sequence of
    complex numbers. Yields the components of the corresponding
    inverse-transformed output vector.

        >>> import cmath
        >>> xarr = [1, 2-1j, -1j, -1+2j]  # time domain
        >>> Xarr = [2, -2-2j, -2j, 4+4j]  # frequency domain
        >>> all(map(cmath.isclose, idft(Xarr), xarr))
        True

    Inputs are restricted to numeric types that can add and multiply
    with a complex number. This includes int, float, complex, and
    Fraction, but excludes Decimal.

    See :func:`dft` for the Discrete Fourier Transform.
    """
    Xarr = list(Xarr)
    n = len(Xarr)
    for k in range(n):
        roots = [cmath.exp(2j * pi * (k * i / n)) for i in range(n)]
        yield _complex_sumprod(Xarr, roots) / n
