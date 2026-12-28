"""Tools for grouping, inspecting, transforming, and combining iterables."""

from cmath import exp
from collections import Counter, defaultdict, deque
from collections.abc import Iterable, Iterator, Reversible, Sequence, Sized
from concurrent.futures import Future
from contextlib import suppress
from decimal import Decimal
from fractions import Fraction
from functools import partial, wraps
from heapq import heappush, heapreplace
from itertools import (
    chain, combinations, count, dropwhile, groupby, islice, repeat, tee,
    zip_longest,
)
from math import ceil, comb, fsum, gcd, isqrt, log, perm, prod, tau
from operator import index as _index, itemgetter
from queue import Empty, Full, Queue
from random import randrange, random, sample as _random_sample, shuffle
from threading import Event, Thread
from time import monotonic
from typing import Callable, Generator, Protocol, TypeVar, Union

from .recipes import (
    _normalize_index, _nth_combination_indices, _seen_before, _zip_strict,
    all_equal, consume, is_prime, pairwise, padnone as padnone, powerset_of_sets, sieve, take,
)

__all__ = [
    'AbortThread', 'SequenceView', 'adjacent', 'all_unique', 'always_iterable',
    'always_reversible', 'argmax', 'argmin', 'bucket', 'callback_iter',
    'chunked', 'chunked_even', 'circular_shifts', 'classify_unique', 'collapse',
    'combination_index', 'combination_with_replacement_index',
    'consecutive_groups', 'constrained_batches', 'consumer', 'count_cycle',
    'countable', 'derangements', 'dft', 'distinct_combinations',
    'distinct_permutations', 'distribute', 'divide', 'doublestarmap',
    'duplicates_everseen', 'duplicates_justseen', 'exactly_n', 'extract',
    'filter_except', 'filter_map', 'first', 'gray_product', 'groupby_transform',
    'ichunked', 'idft', 'iequals', 'ilen', 'interleave', 'interleave_evenly',
    'interleave_longest', 'interleave_randomly', 'intersperse', 'is_sorted',
    'islice_extended', 'iter_suppress', 'join_mappings', 'last', 'locate',
    'longest_common_prefix', 'lstrip', 'make_decorator', 'map_except', 'map_if',
    'map_reduce', 'mark_ends', 'minmax', 'nth_combination_with_replacement',
    'nth_or_last', 'nth_permutation', 'nth_prime', 'nth_product', 'numeric_range',
    'one', 'outer_product', 'padded', 'partial_product', 'partitions', 'peekable',
    'permutation_index', 'powerset_of_sets', 'product_index', 'raise_',
    'random_derangement', 'repeat_each', 'repeat_last', 'rlocate', 'rstrip',
    'run_length', 'sample', 'seekable', 'set_partitions', 'side_effect', 'sliced',
    'sort_together', 'split_after', 'split_at', 'split_before', 'split_into',
    'split_when', 'spy', 'stagger', 'strictly_n', 'strip', 'substrings',
    'substrings_indexes', 'takewhile_inclusive', 'time_limited', 'unique_in_window',
    'unique_to_each', 'unzip', 'value_chain', 'windowed', 'windowed_complete',
    'with_iter', 'zip_broadcast', 'zip_offset',
]

_T = TypeVar('_T')
_T1 = TypeVar('_T1')
_T2 = TypeVar('_T2')
_T3 = TypeVar('_T3')
_T4 = TypeVar('_T4')
_T5 = TypeVar('_T5')
_U = TypeVar('_U')
_V = TypeVar('_V')
_W = TypeVar('_W')
_T_co = TypeVar('_T_co', covariant=True)
_GenFn = TypeVar('_GenFn', bound=Callable[..., Generator])
_NumberT = TypeVar('_NumberT', float, Decimal, Fraction)
_Raisable = Union[BaseException, type[BaseException]]
_marker = object()


class _SizedIterable(Sized, Iterable[_T_co], Protocol):
    pass


class _SizedReversible(Sized, Reversible[_T_co], Protocol):
    pass


class _SupportsSlicing(Protocol[_T_co]):
    def __getitem__(self, index: slice) -> _T_co: ...


class _SupportsLessThan(Protocol):
    def __lt__(self, other) -> bool: ...


_SupportsLessThanT = TypeVar('_SupportsLessThanT', bound=_SupportsLessThan)


def chunked(iterable, n, strict=False):
    """Yield lists of length *n*, optionally rejecting a short final chunk."""
    chunks = iter(partial(take, n, iter(iterable)), [])
    if not strict:
        return chunks
    if n is None:
        raise ValueError('n must not be None when using strict mode.')

    def checked():
        for chunk in chunks:
            if len(chunk) != n:
                raise ValueError('iterable is not divisible by n.')
            yield chunk

    return checked()


def _ichunk(iterator, n):
    """Return a lazy chunk and a loader for its remaining items."""
    pending = islice(iterator, n)
    cache = deque()

    def materialize(size=1):
        missing = None if size is None else max(0, size - len(cache))
        cache.extend(islice(pending, missing))
        return len(cache)

    def items():
        while cache or materialize():
            yield cache.popleft()

    return items(), materialize


def ichunked(iterable, n):
    """Yield lazy per-chunk iterators, buffering only when consumed out of order."""
    source = iter(iterable)
    while True:
        chunk, materialize = _ichunk(source, n)
        if not materialize():
            return
        yield chunk
        materialize(None)


def sliced(seq, n, strict=False):
    """Yield successive slices of *seq*, preserving the sequence's slice type."""
    n = _index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    if not n:
        return
    for start in count(0, n):
        part = seq[start:start + n]
        if not len(part):
            return
        if strict and len(part) != n:
            raise ValueError('seq is not divisible by n.')
        yield part


def split_at(iterable, pred, maxsplit=-1, keep_separator=False):
    """Split on matching items, optionally yielding them as separate groups."""
    group = []
    source = iter(iterable)
    for item in source:
        if maxsplit != 0 and pred(item):
            yield group
            if keep_separator:
                yield [item]
            group = []
            maxsplit -= 1
        else:
            group.append(item)
        if maxsplit == 0:
            group.extend(source)
            break
    yield group


def split_before(iterable, pred, maxsplit=-1):
    """Split before each matching item without emitting empty groups."""
    group = []
    source = iter(iterable)
    for item in source:
        if maxsplit != 0 and pred(item) and group:
            yield group
            group = []
            maxsplit -= 1
        group.append(item)
        if maxsplit == 0:
            group.extend(source)
            break
    if group:
        yield group


def split_after(iterable, pred, maxsplit=-1):
    """Split after each matching item without emitting empty groups."""
    group = []
    source = iter(iterable)
    for item in source:
        group.append(item)
        if maxsplit != 0 and pred(item):
            yield group
            group = []
            maxsplit -= 1
        if maxsplit == 0:
            group.extend(source)
            break
    if group:
        yield group


def split_when(iterable, pred, maxsplit=-1):
    """Split between successive pairs that satisfy *pred* together."""
    source = iter(iterable)
    for previous in source:
        break
    else:
        return
    group = [previous]
    for item in source:
        if maxsplit != 0 and pred(previous, item):
            yield group
            group = []
            maxsplit -= 1
        group.append(item)
        previous = item
        if maxsplit == 0:
            group.extend(source)
            break
    yield group


def split_into(iterable, sizes):
    """Yield lists of the requested sizes, with None taking the remainder."""
    source = iter(iterable)
    for size in sizes:
        yield take(size, source)
        if size is None:
            return


def distribute(n, iterable):
    """Distribute consecutive items round-robin among *n* iterators."""
    n = _index(n)
    if n < 1:
        raise ValueError('n must be at least one')
    return [islice(source, i, None, n) for i, source in enumerate(tee(iterable, n))]


def divide(n, iterable):
    """Divide a finite iterable into *n* consecutive parts of balanced sizes."""
    n = _index(n)
    if n < 1:
        raise ValueError('n must be at least one')
    pool = iterable if isinstance(iterable, Sequence) else tuple(iterable)
    size, extra = divmod(len(pool), n)
    start = 0
    parts = []
    for i in range(n):
        stop = start + size + (i < extra)
        parts.append(iter(pool[start:stop]))
        start = stop
    return parts


def chunked_even(iterable, n):
    """Yield consecutive lists near size *n* that differ in length by at most one.

    Buffer at most a quadratic number of trailing items to balance short tails.
    """
    n = _index(n)
    if n < 1:
        raise ValueError('n must be at least one')
    source = iter(iterable)
    # Once there are n - 1 full chunks left, the remainder can be
    # distributed by shortening each of those chunks by at most one.
    threshold = (n - 1) ** 2 + 1
    buffer = deque(islice(source, threshold))
    for item in source:
        buffer.append(item)
        if len(buffer) >= threshold + n:
            yield [buffer.popleft() for _ in range(n)]
    if buffer:
        groups = (len(buffer) + n - 1) // n
        short, extra = divmod(len(buffer), groups)
        for i in range(groups):
            yield [buffer.popleft() for _ in range(short + (i < extra))]


def constrained_batches(iterable, max_size, max_count=None, get_len=len, strict=True):
    """Yield tuples limited by total item size and optionally item count."""
    if max_size <= 0:
        raise ValueError('max_size must be positive')
    batch = []
    size = 0
    for item in iterable:
        length = get_len(item)
        if strict and length > max_size:
            raise ValueError('item size exceeds max_size')
        if batch and (size + length > max_size or len(batch) == max_count):
            yield tuple(batch)
            batch = []
            size = 0
        batch.append(item)
        size += length
    if batch:
        yield tuple(batch)


def spy(iterable, n=1):
    """Return the first *n* items and an iterator replaying the full input."""
    source = iter(iterable)
    preview = take(n, source)
    return preview, chain(tuple(preview), source)


class peekable(Iterator[_T]):
    """An iterator supporting non-consuming lookahead and prepending.

    Negative indices and slices relative to the end cache the remaining input.
    """

    def __init__(self, iterable):
        self._source = iter(iterable)
        self._cache = deque()

    def __next__(self):
        return self._cache.popleft() if self._cache else next(self._source)

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def peek(self, default=_marker):
        """Return the next item without advancing this iterator."""
        if not self._cache:
            try:
                self._cache.append(next(self._source))
            except StopIteration:
                if default is _marker:
                    raise
                return default
        return self._cache[0]

    def prepend(self, *items):
        """Insert items before the next item, in argument order."""
        self._cache.extendleft(reversed(items))

    def __getitem__(self, index):
        if isinstance(index, slice):
            start, stop, step = index.start, index.stop, index.step
            step = 1 if step is None else _index(step)
            if step == 0:
                raise ValueError('slice step cannot be zero')
            if (start is not None and start < 0) or (stop is not None and stop < 0):
                needed = None
            elif step > 0:
                needed = stop
            else:
                needed = None if start is None else start + 1
            if needed is None:
                self._cache.extend(self._source)
            elif needed > len(self._cache):
                self._cache.extend(islice(self._source, needed - len(self._cache)))
            return list(self._cache)[index]
        index = _index(index)
        if index < 0:
            self._cache.extend(self._source)
        elif index >= len(self._cache):
            self._cache.extend(islice(self._source, index + 1 - len(self._cache)))
        return self._cache[index]


class SequenceView(Sequence[_T]):
    """A read-only view of an underlying sequence, reflecting later changes."""

    def __init__(self, target):
        if not isinstance(target, Sequence):
            raise TypeError('SequenceView requires a sequence')
        self._target = target

    def __len__(self):
        return len(self._target)

    def __getitem__(self, index):
        if isinstance(index, slice) and isinstance(self._target, deque):
            return list(self._target)[index]
        return self._target[index]

    def __iter__(self):
        return iter(self._target)

    def __repr__(self):
        return f'{type(self).__name__}({self._target!r})'


class seekable(Iterator[_T]):
    """An iterator that caches items and can replay them by index.

    With a bounded cache, index zero refers to the oldest retained item.
    """

    def __init__(self, iterable, maxlen=None):
        self._source = iter(iterable)
        self._cache = [] if maxlen is None else deque(maxlen=maxlen)
        self._position = 0
        self._pending = _marker

    def __next__(self):
        if self._position < len(self._cache):
            value = self._cache[self._position]
            self._position += 1
            return value
        if self._pending is not _marker:
            value, self._pending = self._pending, _marker
        else:
            value = next(self._source)
        self._cache.append(value)
        self._position = len(self._cache)
        return value

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def peek(self, default=_marker):
        """Return the next item while retaining it for subsequent iteration."""
        try:
            value = next(self)
        except StopIteration:
            if default is _marker:
                raise
            return default
        if self._position:
            self._position -= 1
        else:
            self._pending = value
        return value

    def elements(self):
        """Return a live view of the cache."""
        return SequenceView(self._cache)

    def seek(self, index):
        """Move to an absolute position relative to the beginning of the cache."""
        index = max(0, _index(index))
        self._position = min(index, len(self._cache))
        if index > self._position:
            consume(self, index - self._position)

    def relative_seek(self, count):
        """Move forward or backward by *count* positions."""
        self.seek(self._position + _index(count))


class bucket:
    """Group an iterable into independently consumable streams by key."""

    def __init__(self, iterable, key, validator=None):
        self._source = iter(iterable)
        self._key = key
        self._validator = validator if validator is not None else lambda value: True
        self._cache = defaultdict(deque)

    def __contains__(self, value):
        if not self._validator(value):
            return False
        source = self[value]
        sentinel = object()
        item = next(source, sentinel)
        if item is sentinel:
            return False
        self._cache[value].appendleft(item)
        return True

    def __iter__(self):
        for item in self._source:
            key = self._key(item)
            if self._validator(key):
                self._cache[key].append(item)
        return iter(self._cache)

    def __getitem__(self, value):
        if not self._validator(value):
            return iter(())
        return self._items(value)

    def _items(self, value):
        while True:
            if self._cache.get(value):
                yield self._cache[value].popleft()
                continue
            for item in self._source:
                key = self._key(item)
                if key == value:
                    self._cache.setdefault(key, deque())
                    yield item
                    break
                if self._validator(key):
                    self._cache[key].append(item)
            else:
                return


def windowed(seq, n, fillvalue=None, step=1):
    """Yield sliding tuples of width *n* with the given step and padding."""
    n, step = _index(n), _index(step)
    if n < 0:
        raise ValueError('n must be nonnegative')
    if step < 1:
        raise ValueError('step must be at least one')
    if not n:
        yield ()
        return
    source = iter(seq)
    window = deque(islice(source, n), maxlen=n)
    if not window:
        return
    if len(window) < n:
        yield tuple(chain(window, repeat(fillvalue, n - len(window))))
        return
    yield tuple(window)
    padded_tail = repeat(fillvalue, min(n, step) - 1)
    for i, item in enumerate(chain(source, padded_tail), 1):
        window.append(item)
        if i % step == 0:
            yield tuple(window)


def windowed_complete(iterable, n):
    """Yield triples of tuples containing the items before, in, and after a window."""
    n = _index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    pool = tuple(iterable)
    if n > len(pool):
        raise ValueError('n must not exceed the length of the iterable')
    for i in range(len(pool) - n + 1):
        yield pool[:i], pool[i:i + n], pool[i + n:]


def zip_offset(*iterables, offsets, longest=False, fillvalue=None):
    """Zip iterables after skipping or prepending items according to offsets."""
    offsets = tuple(offsets)
    if len(iterables) != len(offsets):
        raise ValueError('one offset is required per iterable')
    shifted = []
    for iterable, offset in zip(iterables, offsets):
        offset = _index(offset)
        if offset < 0:
            shifted.append(chain(repeat(fillvalue, -offset), iterable))
        else:
            shifted.append(islice(iterable, offset, None))
    return zip_longest(*shifted, fillvalue=fillvalue) if longest else zip(*shifted)


def stagger(iterable, offsets=(-1, 0, 1), longest=False, fillvalue=None):
    """Yield tuples of items at the supplied relative offsets."""
    offsets = tuple(offsets)
    return zip_offset(*tee(iterable, len(offsets)), offsets=offsets,
                      longest=longest, fillvalue=fillvalue)


def adjacent(predicate, iterable, distance=1):
    """Mark each item with whether a match occurs within *distance* positions."""
    distance = _index(distance)
    if distance < 0:
        raise ValueError('distance must be nonnegative')
    pending = deque()
    last_match = -distance - 1
    for i, item in enumerate(iterable):
        pending.append(item)
        if predicate(item):
            last_match = i
        if len(pending) > distance:
            yield last_match >= i - 2 * distance, pending.popleft()
    while pending:
        i += 1
        yield last_match >= i - 2 * distance, pending.popleft()


def substrings(iterable):
    """Yield all contiguous nonempty tuples, ordered by increasing length."""
    pool = tuple(iterable)
    for size in range(1, len(pool) + 1):
        for start in range(len(pool) - size + 1):
            yield pool[start:start + size]


def substrings_indexes(seq, reverse=False):
    """Yield ``(seq[start:stop], start, stop)`` for each nonempty slice."""
    sizes = range(1, len(seq) + 1)
    for size in reversed(sizes) if reverse else sizes:
        starts = range(len(seq) - size + 1)
        for start in reversed(starts) if reverse else starts:
            yield seq[start:start + size], start, start + size


def groupby_transform(iterable, keyfunc=None, valuefunc=None, reducefunc=None):
    """Group adjacent keys, optionally mapping values and reducing each group."""
    for key, group in groupby(iterable, keyfunc):
        if valuefunc is not None:
            group = map(valuefunc, group)
        yield key, group if reducefunc is None else reducefunc(group)


def consecutive_groups(iterable, ordering=None):
    """Yield shared-source groups whose ordering values increase by one."""
    if ordering is None:
        ordering = lambda x: x
    keyed = groupby(enumerate(iterable), lambda pair: ordering(pair[1]) - pair[0])
    for _, group in keyed:
        yield map(itemgetter(1), group)


def padded(iterable, fillvalue=None, n=None, next_multiple=False):
    """Yield items followed by enough fill values to reach the target size."""
    size = 0
    for size, item in enumerate(iterable, 1):
        yield item
    if n is None:
        yield from repeat(fillvalue)
    elif next_multiple:
        yield from repeat(fillvalue, -size % n)
    else:
        yield from repeat(fillvalue, max(0, n - size))


def repeat_each(iterable, n=2):
    """Repeat every item *n* times before advancing to the next item."""
    return chain.from_iterable(repeat(item, n) for item in iterable)


def repeat_last(iterable, default=None):
    """Yield all items, then repeat the last item or *default* indefinitely."""
    item = default
    for item in iterable:
        yield item
    yield from repeat(item)


def intersperse(e, iterable, n=1):
    """Insert *e* between successive groups of *n* items."""
    n = _index(n)
    if n < 1:
        raise ValueError('n must be at least one')
    for i, item in enumerate(iterable):
        if i and i % n == 0:
            yield e
        yield item


def count_cycle(iterable, n=None):
    """Yield each item paired with the zero-based cycle number."""
    if n is not None and n <= 0:
        return
    pool = []
    for item in iterable:
        pool.append(item)
        yield 0, item
    if pool:
        for i in count(1) if n is None else range(1, n):
            for item in pool:
                yield i, item


def mark_ends(iterable):
    """Yield ``(is_first, is_last, item)`` with one item of lookahead."""
    source = iter(iterable)
    for previous in source:
        break
    else:
        return
    first_item = True
    for item in source:
        yield first_item, False, previous
        first_item = False
        previous = item
    yield first_item, True, previous


def always_iterable(obj, base_type=(str, bytes)):
    """Wrap scalars as single items and return an empty iterator for None."""
    if obj is None:
        return iter(())
    if base_type is not None and isinstance(obj, base_type):
        return iter((obj,))
    try:
        return iter(obj)
    except TypeError:
        return iter((obj,))


def always_reversible(iterable):
    """Reverse an iterable, buffering only when reverse iteration is unavailable."""
    try:
        return reversed(iterable)
    except TypeError:
        return reversed(list(iterable))


def value_chain(*args):
    """Chain iterable arguments and individual scalars without flattening strings."""
    for obj in args:
        if obj is None:
            yield None
        else:
            yield from always_iterable(obj)


def collapse(iterable, base_type=None, levels=None):
    """Flatten nested iterables to a given depth while treating strings as atomic."""
    pending = [(0, iter((iterable,)))]
    while pending:
        level, source = pending[-1]
        try:
            item = next(source)
        except StopIteration:
            pending.pop()
            continue
        if (isinstance(item, (str, bytes)) or
                (base_type is not None and isinstance(item, base_type)) or
                (levels is not None and level > levels)):
            yield item
            continue
        try:
            child = iter(item)
        except TypeError:
            yield item
        else:
            pending.append((level + 1, child))


def side_effect(func, iterable, chunk_size=None, before=None, after=None):
    """Call *func* on each item or chunk and run optional setup and cleanup."""
    try:
        if before is not None:
            before()
        if chunk_size is None:
            for item in iterable:
                func(item)
                yield item
        else:
            for part in chunked(iterable, chunk_size):
                func(part)
                yield from part
    finally:
        if after is not None:
            after()


def with_iter(context_manager):
    """Yield from a context-managed iterable and exit when iteration ends."""
    with context_manager as iterable:
        yield from iterable


def consumer(func):
    """Decorate a generator function so its result is advanced to the first yield."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        generator = func(*args, **kwargs)
        next(generator)
        return generator

    return wrapper


def make_decorator(wrapping_func, result_index=0):
    """Build a decorator that inserts a function's result into an iterator tool."""
    def decorator(*args, **kwargs):
        def decorate(func):
            @wraps(func)
            def wrapped(*func_args, **func_kwargs):
                arguments = list(args)
                arguments.insert(result_index, func(*func_args, **func_kwargs))
                return wrapping_func(*arguments, **kwargs)

            return wrapped

        return decorate

    return decorator


def with_default(value, default, message):
    if value is not _marker:
        return value
    if default is _marker:
        raise ValueError(message)
    return default


def first(iterable, default=_marker):
    """Return the first item, or a default if the iterable is empty."""
    return with_default(next(iter(iterable), _marker), default,
                        'first() was called on an empty iterable')


def last(iterable, default=_marker):
    """Return the last item, or a default if the iterable is empty."""
    try:
        value = next(reversed(iterable), _marker)
    except TypeError:
        tail = deque(iterable, maxlen=1)
        value = tail[0] if tail else _marker
    return with_default(value, default, 'last() was called on an empty iterable')


def nth_or_last(iterable, n, default=_marker):
    """Return the zero-based *n*th item, or the last item if out of range."""
    n = _index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    return last(islice(iterable, n + 1), default)


def one(iterable, too_short=None, too_long=None):
    """Return the only item, raising if there are zero or multiple items."""
    source = iter(iterable)
    try:
        item = next(source)
    except StopIteration:
        if too_short is None:
            too_short = ValueError('too few items in iterable (expected 1)')
        raise too_short from None
    extra = next(source, _marker)
    if extra is not _marker:
        if too_long is None:
            too_long = ValueError(
                f'Expected exactly one item in iterable, but got {item!r}, '
                f'{extra!r}, and perhaps more.'
            )
        raise too_long
    return item


def raise_(exception, *args):
    """Construct and raise an exception with the given arguments."""
    raise exception(*args)


def strictly_n(iterable, n, too_short=None, too_long=None):
    """Check that an iterable yields exactly *n* items as it is consumed."""
    n = _index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    source = iter(iterable)
    for i in range(n):
        item = next(source, _marker)
        if item is _marker:
            if too_short is None:
                raise ValueError(f'too few items in iterable (got {i})')
            too_short(i)
            return
        yield item
    if next(source, _marker) is not _marker:
        if too_long is None:
            raise ValueError(f'too many items in iterable (got at least {n + 1})')
        too_long(n + 1)


def ilen(iterable):
    """Count and consume all items with constant auxiliary storage."""
    counter = count()
    consume(zip(iterable, counter))
    return next(counter)


def minmax(iterable_or_value, *others, key=None, default=_marker):
    """Return the minimum and maximum items in a single pass."""
    source = iter((iterable_or_value, *others)) if others else iter(iterable_or_value)
    low = high = next(source, _marker)
    if low is _marker:
        return with_default(low, default, 'minmax() argument is an empty iterable')
    low_key = high_key = low if key is None else key(low)
    for a in source:
        b = next(source, _marker)
        a_key = a if key is None else key(a)
        if b is _marker:
            if a_key < low_key:
                low = a
            elif high_key < a_key:
                high = a
            break
        b_key = b if key is None else key(b)
        if b_key < a_key:
            a, b, a_key, b_key = b, a, b_key, a_key
        if a_key < low_key:
            low, low_key = a, a_key
        if high_key < b_key:
            high, high_key = b, b_key
    return low, high


def argmin(iterable, *, key=None):
    """Return the first index at which the minimum value occurs."""
    transform = itemgetter(1) if key is None else lambda row: key(row[1])
    return min(enumerate(iterable), key=transform)[0]


def argmax(iterable, *, key=None):
    """Return the first index at which the maximum value occurs."""
    transform = itemgetter(1) if key is None else lambda row: key(row[1])
    return max(enumerate(iterable), key=transform)[0]


def exactly_n(iterable, n, predicate=bool):
    """Test whether exactly *n* items match, stopping once there are too many."""
    n = _index(n)
    return n >= 0 and ilen(islice(filter(predicate, iterable), n + 1)) == n


def is_sorted(iterable, key=None, reverse=False, strict=False):
    """Test whether items are sorted, optionally requiring strict ordering."""
    source = iterable if key is None else map(key, iterable)
    for a, b in pairwise(source):
        if reverse:
            a, b = b, a
        if strict:
            if not a < b:
                return False
        elif b < a:
            return False
    return True


def iequals(*iterables):
    """Test whether all input iterables yield equal items in the same order."""
    if len(iterables) < 2:
        return True
    missing = object()
    for row in zip_longest(*iterables, fillvalue=missing):
        if any(item is missing for item in row) or not all_equal(row):
            return False
    return True


def longest_common_prefix(iterables):
    """Yield the initial items shared by all input iterables."""
    for row in zip(*iterables):
        if not all_equal(row):
            return
        yield row[0]


def lstrip(iterable, pred):
    """Drop matching items from the beginning of the iterable."""
    return dropwhile(pred, iterable)


def rstrip(iterable, pred):
    """Drop matching items from the end, buffering the current matching run."""
    pending = []
    for item in iterable:
        if pred(item):
            pending.append(item)
        else:
            if pending:
                yield from pending
                pending.clear()
            yield item


def strip(iterable, pred):
    """Drop matching items from both ends of the iterable."""
    return rstrip(lstrip(iterable, pred), pred)


def locate(iterable, pred=bool, window_size=None):
    """Yield indices of items or windows that satisfy *pred*."""
    if window_size is None:
        return (i for i, item in enumerate(iterable) if pred(item))
    if window_size < 1:
        raise ValueError('window_size must be positive')
    return (i for i, part in enumerate(windowed(iterable, window_size)) if pred(*part))


def rlocate(iterable, pred=bool, window_size=None):
    """Yield matching indices in descending order."""
    if window_size is not None:
        window_size = _index(window_size)
        if window_size < 1:
            raise ValueError('window_size must be positive')
    try:
        source = reversed(iterable)
        size = len(iterable)
    except TypeError:
        return reversed(list(locate(iterable, pred, window_size)))
    if window_size is None:
        return (i for i, item in zip(range(size - 1, -1, -1), source) if pred(item))
    if size < window_size:
        return locate(iterable, pred, window_size)
    return (size - window_size - i
            for i, part in enumerate(windowed(source, window_size)) if pred(*reversed(part)))


def extract(iterable, indices):
    """Yield items at requested nonnegative indices, in the requested order."""
    indices = tuple(map(_index, indices))
    if any(i < 0 for i in indices):
        raise ValueError('indices must be nonnegative')
    needed = Counter(indices)

    def items():
        cached = {}
        source = enumerate(iterable)
        for target in indices:
            if target not in cached:
                for i, item in source:
                    if i in needed:
                        cached[i] = item
                    if i == target:
                        break
                else:
                    raise IndexError('iterable index out of range')
            value = cached[target]
            needed[target] -= 1
            if not needed[target]:
                del needed[target], cached[target]
            yield value

    return items()


def takewhile_inclusive(predicate, iterable):
    """Yield up to and including the first item that fails the predicate."""
    for item in iterable:
        yield item
        if not predicate(item):
            return


def iter_suppress(iterable, *exceptions):
    """Iterate until exhaustion or until a specified exception occurs."""
    with suppress(*exceptions):
        yield from iterable


def filter_except(validator, iterable, *exceptions):
    """Yield items for which the validator does not raise a specified exception."""
    for item in iterable:
        try:
            validator(item)
        except exceptions:
            continue
        yield item


def map_except(function, iterable, *exceptions):
    """Map a function over items, skipping specified exceptions."""
    for item in iterable:
        try:
            value = function(item)
        except exceptions:
            continue
        yield value


def map_if(iterable, pred, func, func_else=None):
    """Apply *func* where *pred* matches and optionally transform other items."""
    for item in iterable:
        if pred(item):
            yield func(item)
        elif func_else is None:
            yield item
        else:
            yield func_else(item)


def filter_map(func, iterable):
    """Map *func* and yield all results other than None."""
    return (value for value in map(func, iterable) if value is not None)


def doublestarmap(func, iterable):
    """Call *func* with the keyword arguments in each input mapping."""
    return (func(**kwargs) for kwargs in iterable)


def map_reduce(iterable, keyfunc, valuefunc=None, reducefunc=None):
    """Collect items by key and optionally transform items or reduce groups."""
    groups = defaultdict(list)
    for item in iterable:
        groups[keyfunc(item)].append(item if valuefunc is None else valuefunc(item))
    if reducefunc is not None:
        for key, values in groups.items():
            groups[key] = reducefunc(values)
    groups.default_factory = None
    return groups


def join_mappings(**field_to_map):
    """Collect named fields from each mapping under their source keys."""
    joined = {}
    for field, mapping in field_to_map.items():
        for key, value in mapping.items():
            joined.setdefault(key, {})[field] = value
    return joined


def unique_to_each(*iterables):
    """Return each input's items that occur in none of the other inputs."""
    pools = list(map(list, iterables))
    counts = Counter(chain.from_iterable(map(set, pools)))
    return [[item for item in pool if counts[item] == 1] for pool in pools]


def all_unique(iterable, key=None):
    """Return whether the iterable contains no duplicate items or keys."""
    seen, unhashable = set(), []
    return not any(_seen_before(item, seen, unhashable)
                   for item in (iterable if key is None else map(key, iterable)))


def unique_in_window(iterable, n, key=None):
    """Yield items occurring only once in a width-*n* lookback window."""
    n = _index(n)
    if n < 1:
        raise ValueError('n must be positive')
    counts = Counter()
    window = deque()
    for item in iterable:
        if len(window) == n:
            old = window.popleft()
            counts[old] -= 1
            if not counts[old]:
                del counts[old]
        value = item if key is None else key(item)
        window.append(value)
        counts[value] += 1
        if counts[value] == 1:
            yield item


def duplicates_everseen(iterable, key=None):
    """Yield every occurrence of each item after its first appearance."""
    seen, unhashable = set(), []
    for item in iterable:
        if _seen_before(item if key is None else key(item), seen, unhashable):
            yield item


def duplicates_justseen(iterable, key=None):
    """Yield all except the first item from each run of equal keys."""
    for _, group in groupby(iterable, key):
        next(group)
        yield from group


def classify_unique(iterable, key=None):
    """Yield each item, whether it starts a new run, and whether it is new overall."""
    seen, unhashable = set(), []
    previous = _marker
    for item in iterable:
        value = item if key is None else key(item)
        new_run = previous is _marker or not (previous is value or previous == value)
        yield item, new_run, not _seen_before(value, seen, unhashable)
        previous = value



def interleave(*iterables):
    """Yield items in turn, stopping when the shortest iterable is exhausted."""
    return chain.from_iterable(zip(*iterables))


def interleave_longest(*iterables):
    """Yield items in turn, skipping any exhausted iterables."""
    missing = object()
    return (item for row in zip_longest(*iterables, fillvalue=missing)
            for item in row if item is not missing)


def interleave_evenly(iterables, lengths=None):
    """Space items from the input streams in proportion to their known lengths."""
    iterables = tuple(iterables)
    if lengths is None:
        try:
            lengths = tuple(map(len, iterables))
        except TypeError:
            raise ValueError('lengths must be supplied for unsized iterables') from None
    else:
        lengths = tuple(map(_index, lengths))
    if len(iterables) != len(lengths):
        raise ValueError('one length is required per iterable')
    if any(length < 0 for length in lengths):
        raise ValueError('lengths must be nonnegative')
    streams = sorted(zip(lengths, iterables), key=itemgetter(0), reverse=True)
    if not streams or not streams[0][0]:
        return
    longest, primary = streams[0]
    others = [(length, iter(source)) for length, source in streams[1:] if length]
    errors = [longest // 2] * len(others)
    primary = iter(primary)
    for _ in range(longest):
        yield next(primary)
        for i, (length, source) in enumerate(others):
            errors[i] -= length
            if errors[i] < 0:
                yield next(source)
                errors[i] += longest


def interleave_randomly(*iterables):
    """Randomly select an active stream at each step, preserving its item order."""
    sources = list(map(iter, iterables))
    while sources:
        i = randrange(len(sources))
        try:
            item = next(sources[i])
        except StopIteration:
            sources[i] = sources[-1]
            sources.pop()
        else:
            yield item


def unzip(iterable):
    """Split a stream of rows into columns, determining width from the first row."""
    source = iter(iterable)
    for first_row in source:
        break
    else:
        return ()
    if not hasattr(first_row, '__getitem__'):
        first_row = tuple(first_row)

    def column(rows, i):
        for row in rows:
            try:
                value = row[i]
            except IndexError:
                return
            yield value

    return tuple(column(rows, i) for i, rows in
                 enumerate(tee(chain((first_row,), source), len(first_row))))


def sort_together(iterables, key_list=(0,), key=None, reverse=False, strict=False):
    """Sort columns together using the specified columns as sort keys."""
    key_list = tuple(key_list)
    rows = _zip_strict(*iterables) if strict else zip(*iterables)

    def sort_key(row):
        fields = tuple(row[i] for i in key_list)
        return fields if key is None else key(*fields)

    return list(zip(*sorted(rows, key=sort_key, reverse=reverse)))


def zip_broadcast(*objects, scalar_types=(str, bytes), strict=False):
    """Zip iterables while repeating scalar arguments in each row."""
    columns, positions = [], []
    row = list(objects)
    for i, obj in enumerate(objects):
        if scalar_types is not None and isinstance(obj, scalar_types):
            continue
        try:
            source = iter(obj)
        except TypeError:
            continue
        columns.append(source)
        positions.append(i)
    if not columns:
        if objects:
            yield objects
        return
    for values in _zip_strict(*columns) if strict else zip(*columns):
        for i, value in zip(positions, values):
            row[i] = value
        yield tuple(row)


def circular_shifts(iterable, steps=1):
    """Yield rotations by *steps* until the starting position is reached."""
    pool = tuple(iterable)
    steps = _index(steps)
    size = len(pool)
    if not size:
        yield ()
        return
    for i in range(size // gcd(size, steps)):
        offset = i * steps % size
        yield pool[offset:] + pool[:offset]


def gray_product(*iterables):
    """Yield Cartesian product tuples with one changed position per step."""
    pools = tuple(map(tuple, iterables))
    lengths = tuple(map(len, pools))
    if any(length < 2 for length in lengths):
        raise ValueError('each iterable must contain at least two items')
    positions = [0] * len(pools)
    directions = [1] * len(pools)
    while True:
        yield tuple(pool[i] for pool, i in zip(pools, positions))
        for i, length in enumerate(lengths):
            following = positions[i] + directions[i]
            if 0 <= following < length:
                positions[i] = following
                break
            directions[i] *= -1
        else:
            return


def partial_product(*iterables):
    """Cover each input value by advancing one position at a time."""
    sources = list(map(iter, iterables))
    row = []
    for source in sources:
        item = next(source, _marker)
        if item is _marker:
            return
        row.append(item)
    yield tuple(row)
    for i, source in enumerate(sources):
        for item in source:
            row[i] = item
            yield tuple(row)


def outer_product(func, xs, ys, *args, **kwargs):
    """Yield rows applying a binary function to every pair of input values."""
    columns = tuple(ys)
    for x in xs:
        yield tuple(func(x, y, *args, **kwargs) for y in columns)


def distinct_permutations(iterable, r=None):
    """Generate unique permutations without enumerating duplicate branches."""
    pool = list(iterable)
    size = len(pool)
    r = size if r is None else _index(r)
    if not 0 <= r <= size:
        return
    try:
        pool = sorted(pool)
    except TypeError:
        pass
    groups = []
    for item in pool:
        for group in groups:
            if item is group[0] or item == group[0]:
                group.append(item)
                break
        else:
            groups.append([item])
    used = [0] * len(groups)
    choices = []
    row = []
    stack = [iter(range(len(groups)))]
    while stack:
        if len(row) == r:
            yield tuple(row)
            stack.pop()
        else:
            for i in stack[-1]:
                if used[i] < len(groups[i]):
                    row.append(groups[i][used[i]])
                    used[i] += 1
                    choices.append(i)
                    stack.append(iter(range(len(groups))))
                    break
            else:
                stack.pop()
                if choices:
                    used[choices.pop()] -= 1
                    row.pop()
            continue
        if choices:
            used[choices.pop()] -= 1
            row.pop()


def distinct_combinations(iterable, r):
    """Yield unique ordered subsequences of length *r*."""
    r = _index(r)
    if r < 0:
        raise ValueError('r must be nonnegative')
    if r == 0:
        yield ()
        return
    pool = tuple(iterable)

    def positions(start, remaining):
        seen, unhashable = set(), []
        for i in range(start, len(pool) - remaining + 1):
            if not _seen_before(pool[i], seen, unhashable):
                yield i

    indices = []
    stack = [positions(0, r)]
    while stack:
        i = next(stack[-1], None)
        if i is None:
            stack.pop()
            if indices:
                indices.pop()
        elif len(stack) == r:
            yield tuple(pool[j] for j in indices) + (pool[i],)
        else:
            indices.append(i)
            stack.append(positions(i + 1, r - len(indices)))


def derangements(iterable, r=None):
    """Yield positional permutations without any item at its original index."""
    pool = tuple(iterable)
    size = len(pool)
    r = size if r is None else _index(r)
    if r < 0:
        raise ValueError('r must be nonnegative')
    if r > size:
        return
    if not r:
        yield ()
        return
    used = set()
    row = []
    stack = [iter(range(size))]
    while stack:
        position = len(row)
        candidate = next(stack[-1], None)
        if candidate is None:
            stack.pop()
            if row:
                used.remove(row.pop())
        elif candidate != position and candidate not in used:
            if position + 1 == r:
                yield tuple(pool[i] for i in row) + (pool[candidate],)
            else:
                row.append(candidate)
                used.add(candidate)
                stack.append(iter(range(size)))


def random_derangement(iterable):
    """Return a uniformly selected positional derangement."""
    pool = tuple(iterable)
    if len(pool) == 1:
        raise ValueError('a single item cannot be deranged')
    indices = list(range(len(pool)))
    while True:
        shuffle(indices)
        if all(i != j for i, j in enumerate(indices)):
            return tuple(pool[i] for i in indices)


def partitions(iterable):
    """Yield all ways to divide a finite iterable into contiguous subsequences."""
    pool = list(iterable)
    size = len(pool)
    for count_cuts in range(max(1, size)):
        for cuts in combinations(range(1, size), count_cuts):
            yield [pool[i:j] for i, j in pairwise((0, *cuts, size))]


def set_partitions(iterable, k=None, min_size=None, max_size=None):
    """Yield positional set partitions satisfying the group count and sizes."""
    pool = list(iterable)
    size = len(pool)
    if k is not None:
        k = _index(k)
        if k < 1:
            raise ValueError('k must be positive')
    minimum = 1 if min_size is None else max(1, _index(min_size))
    maximum = size if max_size is None else _index(max_size)

    def make(start, groups):
        remaining = size - start
        if groups == 0 or remaining < groups or remaining > groups * maximum:
            return
        if groups == 1:
            if remaining <= maximum:
                yield [pool[start:]]
            return
        item = pool[start]
        for partition in make(start + 1, groups - 1):
            yield [[item], *partition]
        for partition in make(start + 1, groups):
            for i, part in enumerate(partition):
                if len(part) < maximum:
                    yield partition[:i] + [[item, *part]] + partition[i + 1:]

    for groups in range(1, size + 1) if k is None else (k,):
        if groups * minimum <= size <= groups * maximum:
            for partition in make(0, groups):
                if all(len(part) >= minimum for part in partition):
                    yield partition


def nth_product(index, *args):
    """Return the product tuple at the given positive or negative index."""
    pools = tuple(map(tuple, args))
    index = _normalize_index(index, prod(map(len, pools)))
    row = []
    for pool in reversed(pools):
        index, position = divmod(index, len(pool))
        row.append(pool[position])
    return tuple(reversed(row))


def nth_permutation(iterable, r, index):
    """Return the indexed permutation without generating prior permutations."""
    pool = list(iterable)
    size = len(pool)
    r = size if r is None else _index(r)
    if not 0 <= r <= size:
        raise ValueError('r must be between zero and the pool size')
    block = perm(size, r)
    index = _normalize_index(index, block)
    result = []
    for _ in range(r):
        block //= len(pool)
        choice, index = divmod(index, block)
        result.append(pool.pop(choice))
    return tuple(result)


def nth_combination_with_replacement(iterable, r, index):
    """Return an indexed combination with replacement by direct unranking."""
    pool = tuple(iterable)
    r = _index(r)
    if r < 0:
        raise ValueError('r must be nonnegative')
    if not r:
        _normalize_index(index, 1)
        return ()
    if not pool:
        raise IndexError('index out of range')
    positions = _nth_combination_indices(len(pool) + r - 1, r, index)
    return tuple(pool[position - offset] for offset, position in enumerate(positions))


def product_index(element, *args):
    """Return the first index of an element in a Cartesian product."""
    element = tuple(element)
    if len(element) != len(args):
        raise ValueError('element length must match the number of iterables')
    rank = 0
    for value, items in zip(element, args):
        pool = tuple(items)
        rank = rank * len(pool) + pool.index(value)
    return rank


def _combination_index(element, iterable, replacement):
    pool, element = tuple(iterable), tuple(element)
    size, length = len(pool), len(element)
    rank = start = 0
    for remaining, value in zip(range(length, 0, -1), element):
        position = pool.index(value, start)
        if replacement:
            n = size + remaining - 1
        else:
            n = size
            if size - position < remaining:
                raise ValueError('element is not a combination of the input')
        rank += comb(n - start, remaining) - comb(n - position, remaining)
        start = position if replacement else position + 1
    return rank


def combination_index(element, iterable):
    """Return the first lexicographic index of a combination."""
    return _combination_index(element, iterable, False)


def combination_with_replacement_index(element, iterable):
    """Return the first lexicographic index of a combination with replacement."""
    return _combination_index(element, iterable, True)


def permutation_index(element, iterable):
    """Return the first lexicographic index of a positional permutation."""
    pool, element = list(iterable), tuple(element)
    if len(element) > len(pool):
        raise ValueError('element is longer than the input')
    rank = 0
    for value in element:
        position = pool.index(value)
        rank = rank * len(pool) + position
        pool.pop(position)
    return rank



class numeric_range(Sequence[_T]):
    """An immutable arithmetic progression for orderable numeric values.

    Supports compatible start, stop, and step types, including dates with
    timedelta steps. The endpoint is excluded, as with the built-in range.
    """

    def __init__(self, *args):
        if len(args) == 1:
            stop, = args
            start, step = type(stop)(0), type(stop)(1)
        elif len(args) == 2:
            start, stop = args
            step = type(start)(1)
        elif len(args) == 3:
            start, stop, step = args
        else:
            raise TypeError('numeric_range expects one to three arguments')
        zero = step - step
        if step == zero:
            raise ValueError('numeric_range() arg 3 must not be zero')
        self._start = start
        self._stop = stop
        self._step = step
        self._forward = step > zero

    @property
    def start(self):
        return self._start

    @property
    def stop(self):
        return self._stop

    @property
    def step(self):
        return self._step

    def _at(self, position):
        return self.start + position * self.step

    def __bool__(self):
        if self._forward:
            return self.start < self.stop
        return self.stop < self.start

    def _length(self):
        if not self:
            return 0
        distance = self.stop - self.start
        try:
            quotient, remainder = divmod(distance, self.step)
        except TypeError:
            return ceil(distance / self.step)
        length = int(quotient)
        if remainder:
            try:
                boundary = self._at(length)
            except OverflowError:
                return length + 1
            if (boundary < self.stop if self._forward else self.stop < boundary):
                length += 1
        return length

    def __len__(self):
        return self._length()

    def __iter__(self):
        for i in range(self._length()):
            yield self._at(i)

    def __reversed__(self):
        for i in range(self._length() - 1, -1, -1):
            yield self._at(i)

    def __getitem__(self, key):
        if isinstance(key, slice):
            start, stop, step = key.indices(self._length())
            try:
                stop_value = self._at(stop)
            except OverflowError:
                stop_value = self.stop
            return type(self)(self._at(start), stop_value, self.step * step)
        return self._at(_normalize_index(key, self._length()))

    def index(self, value):
        """Return the position of a value or raise ValueError if it is absent."""
        try:
            distance = value - self.start
            try:
                position = distance // self.step
            except TypeError:
                position = distance / self.step
            candidate = int(position)
        except (TypeError, ValueError, OverflowError):
            raise ValueError(f'{value!r} is not in numeric_range') from None
        length = self._length()
        for i in (candidate, candidate + 1, candidate - 1):
            if 0 <= i < length and self._at(i) == value:
                return i
        raise ValueError(f'{value!r} is not in numeric_range')

    def count(self, value):
        return int(value in self)

    def __contains__(self, value):
        try:
            self.index(value)
        except ValueError:
            return False
        return True

    def _sequence_key(self):
        size = self._length()
        return (size, self._at(0) if size else None, self.step if size > 1 else None)

    def __eq__(self, other):
        if not isinstance(other, numeric_range):
            return NotImplemented
        return self._sequence_key() == other._sequence_key()

    def __hash__(self):
        return hash(self._sequence_key())

    def __reduce__(self):
        return type(self), (self.start, self.stop, self.step)

    def __repr__(self):
        args = f'{self.start!r}, {self.stop!r}'
        if self.step != 1:
            args += f', {self.step!r}'
        return f'{type(self).__name__}({args})'


def _islice_helper(it, s):
    """Apply a slice to an iterator, buffering only the portions needed."""
    start = None if s.start is None else _index(s.start)
    stop = None if s.stop is None else _index(s.stop)
    step = 1 if s.step is None else _index(s.step)
    if not step:
        raise ValueError('slice step cannot be zero')
    source = iter(it)
    if step > 0:
        start = 0 if start is None else start
        if start >= 0:
            if stop is None or stop >= 0:
                yield from islice(source, start, stop, step)
            else:
                consume(source, start)
                lag = -stop
                pending = deque(islice(source, lag))
                for i, item in enumerate(source):
                    pending.append(item)
                    prior = pending.popleft()
                    if i % step == 0:
                        yield prior
        else:
            pending = deque(maxlen=-start)
            length = 0
            for length, item in enumerate(source, 1):
                pending.append(item)
            begin, end, stride = slice(start, stop, step).indices(length)
            offset = length - len(pending)
            yield from islice(pending, begin - offset, max(0, end - offset), stride)
        return

    if start is not None and start >= 0:
        # A bounded reverse slice need only read through the starting item.
        if stop is None or stop >= 0:
            floor = 0 if stop is None else stop + 1
            pending = list(islice(source, floor, start + 1))
            yield from pending[::step]
        else:
            # Once len(source) >= start - stop, the slice is known to be empty.
            limit = start - stop
            pending = []
            length = 0
            for length, item in enumerate(islice(source, limit), 1):
                if length <= start + 1:
                    pending.append(item)
            if length < limit:
                begin, end, stride = slice(start, stop, step).indices(length)
                for i in range(begin, end, stride):
                    yield pending[i]
        return

    if stop is not None and stop < 0:
        pending = deque(maxlen=-stop - 1)
        length = 0
        for length, item in enumerate(source, 1):
            pending.append(item)
        begin, end, stride = slice(start, stop, step).indices(length)
        offset = length - len(pending)
        pool = list(pending)
        for i in range(begin, end, stride):
            yield pool[i - offset]
    else:
        offset = 0 if stop is None else stop + 1
        if offset:
            consume(source, offset)
        pool = list(source)
        yield from pool[start::step]


class islice_extended(Iterator[_T]):
    """An iterator with slice syntax and support for negative slice values."""

    def __init__(self, iterable, *args):
        if len(args) > 3:
            raise TypeError('expected at most three slice arguments')
        self._source = iter(iterable)
        if args:
            self._source = _islice_helper(self._source, slice(*args))

    def __next__(self):
        return next(self._source)

    def __getitem__(self, index):
        if not isinstance(index, slice):
            raise TypeError('islice_extended indices must be slices')
        result = type(self)(self._source)
        result._source = _islice_helper(result._source, index)
        return result


class run_length:
    """Run-length encoder and decoder for pairs of values and counts."""

    @staticmethod
    def encode(iterable):
        """Yield each run's value and number of occurrences."""
        return ((value, ilen(group)) for value, group in groupby(iterable))

    @staticmethod
    def decode(iterable):
        """Expand each run's value according to its occurrence count."""
        return chain.from_iterable(repeat(value, times) for value, times in iterable)


class countable(Iterator[_T]):
    """An iterator that records the number of items returned in items_seen."""

    def __init__(self, iterable):
        self._source = iter(iterable)
        self.items_seen = 0

    def __next__(self):
        item = next(self._source)
        self.items_seen += 1
        return item


class time_limited(Iterator[_T]):
    """Yield items that arrive within a time budget measured at construction."""

    def __init__(self, limit_seconds, iterable):
        if limit_seconds < 0:
            raise ValueError('limit_seconds must be nonnegative')
        self._deadline = monotonic() + limit_seconds
        self._source = iter(iterable)
        self._empty = limit_seconds == 0
        self.timed_out = False

    def __next__(self):
        if self.timed_out:
            raise StopIteration
        item = next(self._source)
        if self._empty or monotonic() > self._deadline:
            self.timed_out = True
            raise StopIteration
        return item


class AbortThread(BaseException):
    """Signal that callback iteration ended before its worker completed."""


class callback_iter(Iterator[_T]):
    """Adapt callback calls into an iterator of ``(args, kwargs)`` pairs.

    Use this iterator as a context manager to release a producer blocked at
    its callback when the consumer leaves the iteration early.
    """

    def __init__(self, func, callback_kwd='callback', wait_seconds=0.1):
        if wait_seconds < 0:
            raise ValueError('wait_seconds must be nonnegative')
        self._func = func
        self._callback_kwd = callback_kwd
        self._wait = wait_seconds
        self._closed = Event()
        self._callbacks = Queue(maxsize=1)
        self._future = Future()
        self._worker = None
        self._iterator = self._reader()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._closed.set()
        self._iterator.close()

    def __next__(self):
        return next(self._iterator)

    @property
    def done(self):
        """Report whether the worker returned or raised an exception."""
        return self._future.done()

    @property
    def result(self):
        """Return the worker result or raise its exception."""
        if self.done:
            return self._future.result()
        if self._closed.is_set():
            raise AbortThread
        raise RuntimeError('function has not yet completed')

    def _callback(self, *args, **kwargs):
        received = Event()
        while not self._closed.is_set():
            try:
                self._callbacks.put((args, kwargs, received), timeout=self._wait)
                break
            except Full:
                continue
        while not self._closed.is_set():
            if received.wait(self._wait):
                return
        raise AbortThread

    def _run(self):
        try:
            result = self._func(**{self._callback_kwd: self._callback})
        except BaseException as exc:
            self._future.set_exception(exc)
        else:
            self._future.set_result(result)
        finally:
            with suppress(Full):
                self._callbacks.put_nowait(_marker)

    def _reader(self):
        if self._closed.is_set():
            return
        self._worker = Thread(target=self._run, daemon=True)
        self._worker.start()
        while not self._closed.is_set():
            try:
                event = self._callbacks.get(timeout=self._wait)
            except Empty:
                if self.done:
                    return
                continue
            if event is _marker:
                return
            args, kwargs, received = event
            yield args, kwargs
            received.set()


def _sample_unweighted(iterator, k, strict):
    """Draw a uniform sample without replacement using reservoir sampling."""
    if k == 0:
        return []
    source = iter(iterator)
    reservoir = take(k, source)
    if strict and len(reservoir) < k:
        raise ValueError('sample larger than population')
    for i, item in enumerate(source, k):
        position = randrange(i + 1)
        if position < k:
            reservoir[position] = item
    return reservoir


def _sample_weighted(iterator, k, weights, strict):
    """Retain the smallest weighted exponential waiting times in a heap."""
    if k == 0:
        return []
    reservoir = []
    for i, (item, weight) in enumerate(zip(iterator, weights)):
        if weight < 0:
            raise ValueError('weights must be nonnegative')
        if weight == 0:
            continue
        # Work in log space so that extreme finite weights do not overflow.
        draw = random()
        priority = float('inf') if draw == 0 else log(weight) - log(-log(draw))
        entry = (priority, i, item)
        if len(reservoir) < k:
            heappush(reservoir, entry)
        elif priority > reservoir[0][0]:
            heapreplace(reservoir, entry)
    if strict and len(reservoir) < k:
        raise ValueError('sample larger than positive-weight population')
    return [item for _, _, item in reservoir]


def _sample_counted(population, k, counts, strict):
    """Sample from a stream of values with nonnegative multiplicities."""
    if k == 0:
        return []
    reservoir = []
    size = 0
    for item, copies in zip(population, counts):
        copies = _index(copies)
        if copies < 0:
            raise ValueError('counts must be nonnegative')
        if copies == 0:
            continue
        total = size + copies
        if total <= k:
            reservoir.extend(repeat(item, copies))
        elif copies == 1:
            position = randrange(total)
            if position < k:
                reservoir[position] = item
        else:
            # Draw just the number of slots assigned to this value. The old
            # reservoir is itself a uniform sample of the previous population.
            new_slots = 0
            available = copies
            for remaining in range(total, total - k, -1):
                if available and randrange(remaining) < available:
                    new_slots += 1
                    available -= 1
            reservoir = _random_sample(reservoir, k - new_slots)
            reservoir.extend(repeat(item, new_slots))
        size = total
    if strict and size < k:
        raise ValueError('sample larger than population')
    return reservoir


def sample(iterable, k, weights=None, *, counts=None, strict=False):
    """Sample *k* items without replacement from a finite iterable.

    Weights favor relative selection probabilities. Counts represent repeated
    population entries. Strict mode requires at least *k* eligible entries.
    """
    k = _index(k)
    if k < 0:
        raise ValueError('k must be nonnegative')
    if weights is not None and counts is not None:
        raise ValueError('weights and counts are mutually exclusive')
    if weights is not None:
        return _sample_weighted(iterable, k, weights, strict)
    if counts is not None:
        return _sample_counted(iterable, k, counts, strict)
    return _sample_unweighted(iterable, k, strict)


def _complex_sumprod(v1, v2):
    """Sum complex products with separate high-precision real and imaginary sums."""
    real, imaginary = [], []
    for a, b in zip(v1, v2):
        real.extend((a.real * b.real, -a.imag * b.imag))
        imaginary.extend((a.real * b.imag, a.imag * b.real))
    return complex(fsum(real), fsum(imaginary))


def _fourier(values, inverse):
    pool = tuple(values)
    size = len(pool)
    if not size:
        return
    direction = 1 if inverse else -1
    roots = [exp(direction * tau * 1j * k / size) for k in range(size)]
    for k in range(size):
        component = _complex_sumprod(pool, (roots[k * j % size] for j in range(size)))
        yield component / size if inverse else component


def dft(xarr):
    """Yield the discrete Fourier transform components of a finite iterable."""
    return _fourier(xarr, False)


def idft(Xarr):
    """Yield the inverse discrete Fourier transform of a finite iterable."""
    return _fourier(Xarr, True)


def _nth_prime_ub(n):
    """Return a strict upper bound for the one-based *n*th prime."""
    if n < 6:
        return float((3, 4, 6, 8, 12)[n - 1])
    if n <= 25:
        return 3.9 * n
    a = log(n)
    return n * (a + log(a))


def _nth_prime_bounds(n):
    """Return strict lower and upper bounds for the one-based *n*th prime."""
    if n < 1:
        raise ValueError('n must be positive')
    if n < 6:
        return (1, 2, 4, 6, 10)[n - 1], _nth_prime_ub(n)
    a = log(n)
    return n * (a + log(a) - 1), _nth_prime_ub(n)


def nth_prime(n, *, approximate=False):
    """Return the zero-based *n*th prime, optionally using a fast estimate."""
    n = _index(n) + 1
    if n < 1:
        raise ValueError('n must be nonnegative')
    if approximate and n >= 1000:
        a = log(n)
        b = log(a)
        start = int(n * (a + b - 1 + (b - 2) / (2 * a)))
        return next(p for p in count(start | 1, 2) if is_prime(p))
    if n == 1:
        return 2
    target = n - 1  # Only odd primes are counted below.
    upper = ceil(_nth_prime_ub(n))
    base_primes = tuple(islice(sieve(isqrt(upper) + 1), 1, None))
    block_size = 1 << 17
    for low in range(3, upper, 2 * block_size):
        size = min(block_size, (upper - low + 1) // 2)
        remaining = bytearray(b'\x01') * size
        high = low + 2 * size
        for prime in base_primes:
            if prime * prime >= high:
                break
            start = max(prime * prime, (low + prime - 1) // prime * prime)
            if start % 2 == 0:
                start += prime
            i = (start - low) // 2
            if i < size:
                remaining[i::prime] = bytes((size - i - 1) // prime + 1)
        found = remaining.count(1)
        if found < target:
            target -= found
            continue
        i = -1
        for _ in range(target):
            i = remaining.index(1, i + 1)
        return low + 2 * i
    raise ArithmeticError('prime bound exhausted')
