"""Main iterator utilities for :mod:`more_itertools`.

This module contains the stateful wrappers and the larger collection of
iterator-building blocks.  Small stateless recipes live in
:mod:`more_itertools.recipes`; the two modules are re-exported together by
:mod:`more_itertools`.
"""

from __future__ import annotations

import heapq
import math
import operator
import random
import threading
import time
import types
from decimal import Decimal
from fractions import Fraction
from collections import Counter, defaultdict, deque
from collections.abc import (
    Callable,
    Iterable,
    Iterator,
    Reversible,
    Sequence,
    Sized,
)
from functools import partial, wraps
from itertools import (
    chain,
    combinations,
    combinations_with_replacement,
    compress,
    count,
    cycle,
    dropwhile,
    filterfalse,
    groupby,
    islice,
    permutations,
    product,
    repeat,
    starmap,
    takewhile,
    tee,
)
from typing import Any, Generic, Protocol, TypeVar, overload, runtime_checkable

from .recipes import (
    _batched,
    _complex_sumprod,
    _factor_pollard,
    _factor_trial,
    _nth_prime_bounds,
    _running_median_minheap_and_maxheap,
    _running_median_minheap_only,
    _running_median_windowed,
    all_equal,
    argsort,
    batched,
    consume,
    convolve,
    dft,
    dotproduct,
    factor,
    flatten,
    grouper,
    idft,
    is_prime,
    loops,
    matmul,
    multinomial,
    ncycles,
    nth_combination,
    nth_prime,
    pad_none,
    padnone,
    pairwise,
    partition,
    polynomial_derivative,
    polynomial_eval,
    polynomial_from_roots,
    powerset,
    powerset_of_sets,
    quantify,
    random_combination,
    random_combination_with_replacement,
    random_permutation,
    random_product,
    repeatfunc,
    roundrobin,
    running_median,
    sieve,
    sliding_window,
    subslices,
    sum_of_squares,
    tabulate,
    tail,
    take,
    totient,
    triplewise,
    unfold,
)

_T = TypeVar("_T")
_T1 = TypeVar("_T1")
_T2 = TypeVar("_T2")
_T3 = TypeVar("_T3")
_T4 = TypeVar("_T4")
_T5 = TypeVar("_T5")
_U = TypeVar("_U")
_V = TypeVar("_V")
_W = TypeVar("_W")
_T_co = TypeVar("_T_co", covariant=True)
_GenFn = TypeVar("_GenFn", bound=Callable)
_NumberT = TypeVar("_NumberT", float, Decimal, Fraction)
_Raisable = Any

_marker = object()


@runtime_checkable
class _SupportsSlicing(Protocol[_T_co]):
    def __getitem__(self, key: slice) -> Sequence[_T_co]: ...


@runtime_checkable
class _SupportsLessThan(Protocol):
    def __lt__(self, other: Any) -> bool: ...


_SupportsLessThanT = TypeVar("_SupportsLessThanT", bound=_SupportsLessThan)


@runtime_checkable
class _SizedIterable(Protocol[_T_co]):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[_T_co]: ...


@runtime_checkable
class _SizedReversible(Protocol[_T_co]):
    def __len__(self) -> int: ...

    def __reversed__(self) -> Iterator[_T_co]: ...


class UnequalIterablesError(ValueError):
    """Raised when iterables expected to have equal lengths do not."""


# ---------------------------------------------------------------------------
# Look-ahead and stateful wrappers


class peekable(Generic[_T], Iterator[_T]):
    """Wrap an iterator to allow lookahead and prepending elements."""

    def __init__(self, iterable: Iterable[_T]) -> None:
        self._it = iter(iterable)
        self._cache: deque[_T] = deque()
        self._cache_complete = False

    def __iter__(self) -> peekable[_T]:
        return self

    def __bool__(self) -> bool:
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    @overload
    def peek(self) -> _T: ...

    @overload
    def peek(self, default: _U) -> _T | _U: ...

    def peek(self, default=_marker):
        if not self._cache:
            if self._cache_complete:
                if default is _marker:
                    raise StopIteration
                return default
            try:
                self._cache.append(next(self._it))
            except StopIteration:
                self._cache_complete = True
                if default is _marker:
                    raise
                return default
        return self._cache[0]

    def prepend(self, *items: _T) -> None:
        self._cache.extendleft(reversed(items))

    def __next__(self) -> _T:
        if self._cache:
            return self._cache.popleft()
        if self._cache_complete:
            raise StopIteration
        return next(self._it)

    def _materialize(self) -> None:
        if not self._cache_complete:
            self._cache.extend(self._it)
            self._cache_complete = True

    @overload
    def __getitem__(self, index: int) -> _T: ...

    @overload
    def __getitem__(self, index: slice) -> list[_T]: ...

    def __getitem__(self, index):
        if isinstance(index, slice):
            if index.step is not None and index.step < 0:
                self._materialize()
                return list(self._cache)[index]
            if index.stop is not None and index.stop < 0:
                self._materialize()
                return list(self._cache)[index]
            start = index.start or 0
            if start < 0:
                self._materialize()
                return list(self._cache)[index]
            stop = index.stop
            while not self._cache_complete and (stop is None or len(self._cache) < stop):
                try:
                    self._cache.append(next(self._it))
                except StopIteration:
                    self._cache_complete = True
                    break
            return list(islice(self._cache, start, stop, index.step))
        if index < 0:
            self._materialize()
            try:
                return self._cache[index]
            except IndexError:
                raise IndexError("peekable index out of range") from None
        while len(self._cache) <= index:
            if self._cache_complete:
                raise IndexError("peekable index out of range")
            try:
                self._cache.append(next(self._it))
            except StopIteration:
                self._cache_complete = True
                raise IndexError("peekable index out of range") from None
        return self._cache[index]


class SequenceView(Sequence[_T]):
    """A live sequence view over a mutable sequence-like object."""

    def __init__(self, target: Sequence[_T]) -> None:
        self._target = target

    def __len__(self) -> int:
        return len(self._target)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return list(self._target)[index]
        return self._target[index]

    def __iter__(self) -> Iterator[_T]:
        return iter(self._target)

    def __reversed__(self) -> Iterator[_T]:
        return reversed(self._target)

    def index(self, value, start=0, stop=None):
        if stop is None:
            stop = len(self)
        for i in range(start, stop):
            if self[i] == value:
                return i
        raise ValueError(f"{value!r} is not in sequence")

    def count(self, value) -> int:
        return sum(1 for item in self if item == value)

    def __repr__(self) -> str:
        return f"SequenceView({list(self._target)!r})"


class seekable(Generic[_T], Iterator[_T]):
    """Wrap an iterator to allow seeking backward and forward."""

    def __init__(self, iterable: Iterable[_T], maxlen: int | None = None) -> None:
        if maxlen is not None and maxlen < 1:
            raise ValueError("maxlen must be a positive integer")
        self._it = iter(iterable)
        self._cache: deque[_T] = deque(maxlen=maxlen)
        self._pulled = 0
        self._position = 0
        self._source_exhausted = False

    def __iter__(self) -> "seekable[_T]":
        return self

    def _cache_start(self) -> int:
        return self._pulled - len(self._cache)

    def _pull(self) -> _T:
        item = next(self._it)
        self._cache.append(item)
        self._pulled += 1
        return item

    def __next__(self) -> _T:
        if self._position < self._pulled:
            index = self._position - self._cache_start()
            if index < 0:
                self._position = self._cache_start()
                index = 0
            item = self._cache[index]
            self._position += 1
            return item
        if self._source_exhausted:
            raise StopIteration
        try:
            item = self._pull()
        except StopIteration:
            self._source_exhausted = True
            raise
        self._position += 1
        return item

    def __bool__(self) -> bool:
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    @overload
    def peek(self) -> _T: ...

    @overload
    def peek(self, default: _U) -> _T | _U: ...

    def peek(self, default=_marker):
        if self._position < self._pulled:
            index = self._position - self._cache_start()
            if index < 0:
                self._position = self._cache_start()
                index = 0
            return self._cache[index]
        if self._source_exhausted:
            if default is _marker:
                raise StopIteration
            return default
        try:
            return self._pull()
        except StopIteration:
            self._source_exhausted = True
            if default is _marker:
                raise
            return default

    def elements(self) -> SequenceView[_T]:
        return SequenceView(self._cache)

    def seek(self, index: int) -> None:
        if index < 0:
            raise ValueError("index must be nonnegative")
        cache_start = self._cache_start()
        if index < cache_start:
            self._position = cache_start
            return
        while self._pulled < index and not self._source_exhausted:
            try:
                self._pull()
            except StopIteration:
                self._source_exhausted = True
                break
        self._position = min(index, self._pulled)

    def relative_seek(self, count: int) -> None:
        self.seek(self._position + count)

def spy(iterable: Iterable[_T], n: int = 1):
    """Return a preview list and an iterator over the original items."""
    it = iter(iterable)
    head = take(n, it)
    return head, chain(head, it)


def _ichunk(iterator: Iterator[_T], n: int):
    """Return a lazy chunk and a callback that checks/materializes it."""
    cache: deque[_T] = deque()
    remaining = n
    exhausted = False
    started = False

    def chunk():
        nonlocal remaining, exhausted, started
        started = True
        while remaining > 0:
            if cache:
                item = cache.popleft()
            else:
                try:
                    item = next(iterator)
                except StopIteration:
                    exhausted = True
                    return
            remaining -= 1
            yield item

    def materialize_next(force=None):
        nonlocal remaining, exhausted
        if force is not None:
            # Advance to the boundary of the current chunk.  This lets the
            # next outer chunk start at the right position even if the user
            # did not touch (or only partially consumed) this one.
            while remaining > 0:
                if cache:
                    cache.popleft()
                    remaining -= 1
                    continue
                try:
                    next(iterator)
                except StopIteration:
                    exhausted = True
                    remaining = 0
                    break
                remaining -= 1
            return False
        if remaining <= 0 or exhausted:
            return False
        if not cache:
            try:
                cache.append(next(iterator))
            except StopIteration:
                exhausted = True
                return False
        return True

    return chunk(), materialize_next


def ichunked(iterable: Iterable[_T], n: int):
    """Break *iterable* into lazy sub-iterables of *n* items each."""
    if n < 1:
        raise ValueError("n must be at least 1")
    iterator = iter(iterable)
    while True:
        chunk, materialize_next = _ichunk(iterator, n)
        if not materialize_next():
            return
        yield chunk
        materialize_next(True)


def chunked(iterable: Iterable[_T], n: int, strict: bool = False):
    """Break *iterable* into lists of length *n*."""
    iterator = iter(partial(take, n, iter(iterable)), [])

    if strict:
        if n is None:
            raise ValueError("n must not be None when using strict mode.")

        def ret():
            for chunk in iterator:
                if len(chunk) != n:
                    raise ValueError("iterable is not divisible by n.")
                yield chunk

        return ret()
    return iterator


def chunked_even(iterable: Iterable[_T], n: int):
    """Break *iterable* into lists whose lengths differ by at most one."""
    if n < 1:
        raise ValueError("n must be at least 1")
    items = list(iterable)
    if not items:
        return
    chunks = math.ceil(len(items) / n)
    small, extra = divmod(len(items), chunks)
    index = 0
    for i in range(chunks):
        size = small + (1 if i < extra else 0)
        yield items[index : index + size]
        index += size


def sliced(seq, n: int, strict: bool = False):
    """Yield slices of length *n* from a sliceable sequence."""
    if n < 1:
        raise ValueError("n must be at least 1")
    length = len(seq)
    for start in range(0, length, n):
        stop = min(start + n, length)
        if strict and stop - start != n:
            raise ValueError("iterable is not divisible by n.")
        yield seq[start:stop]


def split_at(iterable: Iterable[_T], pred, maxsplit: int = -1, keep_separator: bool = False):
    """Yield lists delimited by items for which *pred* is true."""
    buffer: list[_T] = []
    for item in iterable:
        if pred(item) and maxsplit != 0:
            if buffer or keep_separator:
                yield buffer
                buffer = []
            if keep_separator:
                yield [item]
            if maxsplit > 0:
                maxsplit -= 1
        else:
            buffer.append(item)
    yield buffer


def split_before(iterable: Iterable[_T], pred, maxsplit: int = -1):
    """Split before items for which *pred* is true."""
    buffer: list[_T] = []
    for item in iterable:
        if pred(item) and buffer and maxsplit != 0:
            yield buffer
            buffer = []
            if maxsplit > 0:
                maxsplit -= 1
        buffer.append(item)
    if buffer:
        yield buffer


def split_after(iterable: Iterable[_T], pred, maxsplit: int = -1):
    """Split after items for which *pred* is true."""
    buffer: list[_T] = []
    for item in iterable:
        buffer.append(item)
        if pred(item) and maxsplit != 0:
            yield buffer
            buffer = []
            if maxsplit > 0:
                maxsplit -= 1
    if buffer:
        yield buffer


def split_when(iterable: Iterable[_T], pred, maxsplit: int = -1):
    """Split between adjacent items for which *pred(prev, next)* is true."""
    iterator = iter(iterable)
    try:
        previous = next(iterator)
    except StopIteration:
        return
    buffer = [previous]
    for item in iterator:
        if pred(previous, item) and maxsplit != 0:
            yield buffer
            buffer = [item]
            if maxsplit > 0:
                maxsplit -= 1
        else:
            buffer.append(item)
        previous = item
    yield buffer


def split_into(iterable: Iterable[_T], sizes: Iterable[int | None]):
    """Yield lists with lengths given by *sizes*."""
    iterator = iter(iterable)
    for size in sizes:
        if size is None:
            yield list(iterator)
        else:
            yield list(islice(iterator, size))


def split_into_batches(iterable, n):
    """Alias-like helper yielding evenly sized batches."""
    return chunked_even(iterable, n)


def padded(iterable: Iterable[_T], fillvalue=None, n: int | None = None, next_multiple: bool = False):
    """Yield the items from *iterable*, padded with *fillvalue*."""
    iterator = iter(iterable)
    if n is None:
        yield from iterator
        yield from repeat(fillvalue)
        return
    if n < 1:
        raise ValueError("n must be at least 1")
    count = 0
    for item in iterator:
        yield item
        count += 1
    if next_multiple:
        remainder = count % n
        if remainder:
            for _ in range(n - remainder):
                yield fillvalue
    else:
        for _ in range(max(0, n - count)):
            yield fillvalue


def repeat_each(iterable: Iterable[_T], n: int = 2):
    """Repeat each element in *iterable* *n* times."""
    return chain.from_iterable(map(lambda item: repeat(item, n), iterable))


def distribute(n: int, iterable: Iterable[_T]):
    """Distribute items among *n* child iterables in round-robin order."""
    if n < 1:
        raise ValueError("n must be at least 1")
    children = tee(iterable, n)
    return tuple(islice(child, i, None, n) for i, child in enumerate(children))


def divide(n: int, iterable: Iterable[_T]):
    """Divide items into *n* contiguous, nearly equal parts."""
    if n < 1:
        raise ValueError("n must be at least 1")
    items = list(iterable)
    base, extra = divmod(len(items), n)
    result = []
    index = 0
    for i in range(n):
        size = base + (1 if i < extra else 0)
        result.append(iter(items[index : index + size]))
        index += size
    return tuple(result)


# ---------------------------------------------------------------------------
# Windowing and alignment


def windowed(seq: Iterable[_T], n: int, fillvalue=None, step: int = 1):
    """Return a sliding window of width *n* over *seq*."""
    if n < 0:
        raise ValueError("n must be nonnegative")
    if step < 1:
        raise ValueError("step must be positive")
    if n == 0:
        yield ()
        return
    iterator = iter(seq)
    window = list(islice(iterator, n))
    if len(window) < n:
        yield tuple(window + [fillvalue] * (n - len(window)))
        return
    yield tuple(window)
    while True:
        new_items = list(islice(iterator, step))
        if not new_items:
            return
        combined = window + new_items
        if len(combined) <= step:
            return
        window = combined[step:]
        yield tuple(window[:n] + [fillvalue] * max(0, n - len(window)))


def triplewise(iterable):  # type: ignore[no-redef]
    """Return overlapping triplets from *iterable*."""
    return _triplewise(iterable)


def _triplewise(iterable):
    a, b, c = tee(iterable, 3)
    next(b, None)
    next(c, None)
    next(c, None)
    return zip(a, b, c)


def stagger(iterable: Iterable[_T], offsets=(-1, 0, 1), longest: bool = False, fillvalue=None):
    """Yield tuples whose elements are offset from *iterable*."""
    offsets = tuple(offsets)
    iterators = tee(iterable, len(offsets))
    return zip_offset(*iterators, offsets=offsets, longest=longest, fillvalue=fillvalue)


def zip_offset(*iterables, offsets, longest: bool = False, fillvalue=None):
    """Zip iterables together after applying per-iterable offsets."""
    offsets = tuple(offsets)
    if len(offsets) != len(iterables):
        raise ValueError("offsets and iterables must have equal lengths")
    shifted = []
    for iterable, offset in zip(iterables, offsets):
        iterator = iter(iterable)
        if offset < 0:
            shifted.append(chain(repeat(fillvalue, -offset), iterator))
        elif offset > 0:
            shifted.append(islice(iterator, offset, None))
        else:
            shifted.append(iterator)
    if longest:
        from itertools import zip_longest

        return zip_longest(*shifted, fillvalue=fillvalue)
    return zip(*shifted)


def windowed_complete(iterable: Iterable[_T], n: int):
    """Yield ``(beginning, middle, end)`` tuples for each window."""
    items = list(iterable)
    if n < 0 or n > len(items):
        raise ValueError("n must satisfy 0 <= n <= len(iterable)")
    for i in range(len(items) - n + 1):
        yield tuple(items[:i]), tuple(items[i : i + n]), tuple(items[i + n :])


def unzip(iterable: Iterable[Iterable[_T]]):
    """The inverse of :func:`zip`."""
    iterator = iter(iterable)
    try:
        first = tuple(next(iterator))
    except StopIteration:
        return tuple()
    children = tee(iterator, len(first))
    def column(i, child):
        return chain((first[i],), (row[i] for row in child))

    return tuple(column(i, child) for i, child in enumerate(children))


def zip_equal(*iterables: Iterable[_T]):
    """Zip iterables, raising if they have different lengths."""
    iterators = [iter(it) for it in iterables]
    while True:
        values = []
        finished = 0
        for iterator in iterators:
            try:
                values.append(next(iterator))
            except StopIteration:
                finished += 1
        if finished == len(iterators):
            return
        if finished:
            raise UnequalIterablesError("Iterables have different lengths")
        yield tuple(values)


def _is_scalar(value, stringlike=(str, bytes)):
    """Scalars are bytes, strings, and non-iterables."""
    if stringlike is not None and isinstance(value, stringlike):
        return True
    try:
        iter(value)
    except TypeError:
        return True
    return False


def zip_broadcast(*objects, scalar_types=(str, bytes), strict: bool = False):
    """Zip objects, broadcasting scalar items into each output tuple."""
    iterators = []
    scalable = []
    for obj in objects:
        if _is_scalar(obj, scalar_types):
            iterators.append(repeat(obj))
            scalable.append(False)
        else:
            iterators.append(iter(obj))
            scalable.append(True)
    if not objects:
        return
    while True:
        row = []
        exhausted = []
        for index, iterator in enumerate(iterators):
            try:
                row.append(next(iterator))
            except StopIteration:
                exhausted.append(index)
        if exhausted:
            if strict and any(
                scalable[index] and index not in exhausted
                for index in range(len(iterators))
            ):
                raise UnequalIterablesError("Iterables have different lengths")
            return
        yield tuple(row)


# ---------------------------------------------------------------------------
# Grouping, bucketing and splitting by values


class bucket(Generic[_T, _U]):
    """Bucket an iterable into child iterables based on a key function."""

    def __init__(
        self,
        iterable: Iterable[_T],
        key: Callable[[_T], _U],
        validator: Callable[[_U], object] | None = None,
    ) -> None:
        self._iterator = iter(iterable)
        self._key = key
        self._validator = validator
        self._cache: dict[Any, list[_T]] = defaultdict(list)
        self._keys: list[_U] = []
        self._exhausted = False

    def _consume_one(self) -> bool:
        if self._exhausted:
            return False
        try:
            item = next(self._iterator)
        except StopIteration:
            self._exhausted = True
            return False
        key = self._key(item)
        if key not in self._cache:
            self._keys.append(key)
        self._cache[key].append(item)
        return True

    def _exhaust(self) -> None:
        while self._consume_one():
            pass

    def __contains__(self, value: object) -> bool:
        if self._validator is not None:
            return bool(self._validator(value))
        while True:
            if value in self._cache:
                return True
            if not self._consume_one():
                return False

    def __iter__(self) -> Iterator[_U]:
        self._exhaust()
        return iter(self._keys)

    def __getitem__(self, value: object) -> Iterator[_T]:
        if (
            self._validator is not None
            and value not in self._cache
            and not self._validator(value)
        ):
            return iter(())

        def child():
            index = 0
            while True:
                cache = self._cache.get(value, ())
                if index < len(cache):
                    yield cache[index]
                    index += 1
                    continue
                if not self._consume_one():
                    return

        return child()


def groupby_transform(iterable, keyfunc=None, valuefunc=None, reducefunc=None):
    """An extension of :func:`itertools.groupby` with transformations."""
    if keyfunc is None:
        keyfunc = lambda x: x
    if valuefunc is None:
        valuefunc = lambda x: x
    for key, group in groupby(iterable, keyfunc):
        values = map(valuefunc, group)
        if reducefunc is not None:
            values = reducefunc(values)
        yield key, values


def adjacent(predicate, iterable: Iterable[_T], distance: int = 1):
    """Yield ``(is_adjacent, item)`` pairs around matching items."""
    if distance < 0:
        raise ValueError("distance must be nonnegative")
    pairs = ((item, bool(predicate(item))) for item in iterable)
    padding = [(_marker, False)] * distance
    padded = chain(padding, pairs, padding)
    for window in windowed(padded, 2 * distance + 1):
        center = window[distance]
        if center[0] is _marker:
            continue
        yield any(flag for _, flag in window), center[0]


def unique_to_each(*iterables: Iterable[_T]):
    """Return the elements unique to each input iterable."""
    sequences = [list(iterable) for iterable in iterables]
    totals = Counter(item for sequence in sequences for item in sequence)
    result = []
    for sequence in sequences:
        local = Counter(sequence)
        result.append([item for item in sequence if totals[item] == local[item]])
    return result


def consecutive_groups(iterable, ordering=None):
    """Yield groups of consecutive items."""
    if ordering is None:
        ordering = lambda x: x
    for _, group in groupby(enumerate(iterable), lambda pair: ordering(pair[1]) - pair[0]):
        yield (item for _, item in group)


def count_cycle(iterable, n=None):
    """Cycle through items, yielding the completed cycle number."""
    cache = list(iterable)
    if n is None:
        if not cache:
            return
        for index, item in enumerate(cycle(cache)):
            yield index // len(cache), item
    else:
        for cycle_count in range(n):
            for item in cache:
                yield cycle_count, item


def mark_ends(iterable):
    """Yield ``(is_first, is_last, item)`` triples."""
    iterator = iter(iterable)
    try:
        previous = next(iterator)
    except StopIteration:
        return
    first = True
    for item in iterator:
        yield first, False, previous
        first = False
        previous = item
    yield first, True, previous


def longest_common_prefix(iterables):
    """Yield the elements of the longest common prefix."""
    sequences = [iter(iterable) for iterable in iterables]
    if not sequences:
        return
    first = sequences[0]
    for item in first:
        for other in sequences[1:]:
            try:
                other_item = next(other)
            except StopIteration:
                return
            if other_item != item:
                return
        yield item


def lstrip(iterable, pred):
    """Strip items from the beginning while *pred* is true."""
    return dropwhile(pred, iterable)


def rstrip(iterable, pred):
    """Strip items from the end while *pred* is true."""
    cache = []
    for item in iterable:
        if pred(item):
            cache.append(item)
        else:
            if cache:
                yield from cache
                cache = []
            yield item
    # matched tail items are intentionally discarded


def strip(iterable, pred):
    """Strip items from both ends while *pred* is true."""
    return rstrip(lstrip(iterable, pred), pred)


def circular_shifts(iterable, steps: int = 1):
    """Yield the distinct circular shifts of *iterable*."""
    items = tuple(iterable)
    n = len(items)
    if n == 0:
        return
    step = steps % n
    if step == 0:
        yield items
        return
    shift_count = n // math.gcd(n, step)
    shift = 0
    for _ in range(shift_count):
        yield items[shift:] + items[:shift]
        shift = (shift + step) % n


def _partitions_from_cuts(items, cuts):
    result = []
    start = 0
    for cut in cuts:
        result.append(items[start:cut])
        start = cut
    result.append(items[start:])
    return result


def partitions(iterable):
    """Yield all order-preserving partitions of *iterable*."""
    items = list(iterable)
    if not items:
        yield []
        return
    for mask in range(1 << (len(items) - 1)):
        cuts = [i + 1 for i in range(len(items) - 1) if mask & (1 << i)]
        yield _partitions_from_cuts(items, cuts)


def _set_partitions_helper(seq, k):
    n = len(seq)
    if k == 0:
        if n == 0:
            yield []
        return
    if k > n or n == 0:
        return
    if k == 1:
        yield [list(seq)]
        return
    if k == n:
        yield [[item] for item in seq]
        return
    first = seq[0]
    rest = seq[1:]
    for part in _set_partitions_helper(rest, k - 1):
        yield [[first]] + part
    for part in _set_partitions_helper(rest, k):
        for i in range(len(part)):
            new_part = [list(block) for block in part]
            new_part[i] = [first] + new_part[i]
            yield new_part


def set_partitions(iterable, k=None, min_size=None, max_size=None):
    """Yield set partitions of *iterable* into *k* (or any number) parts."""
    items = list(iterable)
    if min_size is None:
        min_size = 0
    if max_size is None:
        max_size = len(items)
    if min_size < 0:
        raise ValueError("min_size must be nonnegative")
    if k is None:
        ks = range(1, len(items) + 1)
    else:
        if k < 0:
            raise ValueError("k must be nonnegative")
        ks = (k,)
    if not items:
        if k in (None, 0):
            yield []
        return
    for size in ks:
        for partition_ in _set_partitions_helper(items, size):
            if all(min_size <= len(block) <= max_size for block in partition_):
                yield partition_


def duplicates_everseen(iterable, key=None):
    """Yield duplicate elements after their first appearance."""
    seen = set()
    seen_unhashable = []
    for element in iterable:
        k = element if key is None else key(element)
        try:
            if k in seen:
                yield element
            else:
                seen.add(k)
        except TypeError:
            if k in seen_unhashable:
                yield element
            else:
                seen_unhashable.append(k)


def duplicates_justseen(iterable, key=None):
    """Yield serially-duplicate elements after their first appearance."""
    for _, group in groupby(iterable, key):
        iterator = iter(group)
        next(iterator, None)
        yield from iterator


def classify_unique(iterable, key=None):
    """Classify each item as unique just-seen and ever-seen."""
    seen = set()
    seen_unhashable = []
    previous_marker = _marker
    previous_key = _marker
    for element in iterable:
        k = element if key is None else key(element)
        justseen = previous_marker is _marker or k != previous_key
        try:
            everseen = k not in seen
            seen.add(k)
        except TypeError:
            everseen = k not in seen_unhashable
            if everseen:
                seen_unhashable.append(k)
        yield element, justseen, everseen
        previous_marker = None
        previous_key = k


def all_unique(iterable, key=None) -> bool:
    """Return ``True`` if all elements are unique."""
    seen = set()
    seen_unhashable = []
    for item in iterable:
        k = item if key is None else key(item)
        try:
            if k in seen:
                return False
            seen.add(k)
        except TypeError:
            if k in seen_unhashable:
                return False
            seen_unhashable.append(k)
    return True


def unique_in_window(iterable, n: int, key=None):
    """Yield items not seen within the last *n* items."""
    if n < 1:
        raise ValueError("n must be at least 1")
    window = deque()
    for item in iterable:
        k = item if key is None else key(item)
        if len(window) == n:
            window.popleft()
        window.append(k)
        if window.count(k) == 1:
            yield item


def constrained_batches(
    iterable,
    max_size,
    max_count=None,
    get_len=len,
    strict=False,
):
    """Yield batches whose combined size is at most *max_size*."""
    if max_size <= 0:
        raise ValueError("max_size must be positive")
    batch = []
    size = 0
    for item in iterable:
        item_size = get_len(item)
        if strict and item_size > max_size:
            raise ValueError("item is larger than max_size")
        if batch and (
            size + item_size > max_size
            or (max_count is not None and len(batch) >= max_count)
        ):
            yield tuple(batch)
            batch = []
            size = 0
        batch.append(item)
        size += item_size
    if batch:
        yield tuple(batch)


# ---------------------------------------------------------------------------
# Interleaving and record transforms


def interleave(*iterables):
    """Yield from each iterable in turn until the shortest is exhausted."""
    return chain.from_iterable(zip(*iterables))


def interleave_longest(*iterables):
    """Yield from each iterable in turn until all are exhausted."""
    return roundrobin(*iterables)


def interleave_randomly(*iterables):
    """Repeatedly select a nonempty iterable at random and yield its next item."""
    iterators = [iter(iterable) for iterable in iterables]
    active = list(range(len(iterators)))
    while active:
        index = random.choice(active)
        try:
            yield next(iterators[index])
        except StopIteration:
            active.remove(index)


def interleave_evenly(iterables, lengths=None):
    """Interleave iterables so their elements are evenly distributed."""
    iterables = list(iterables)
    if lengths is None:
        lengths = [len(iterable) for iterable in iterables]
    lengths = list(lengths)
    if len(lengths) != len(iterables):
        raise ValueError("lengths and iterables must have equal lengths")
    if any(length < 0 for length in lengths):
        raise ValueError("lengths must be nonnegative")
    total = sum(lengths)
    if total == 0:
        return
    if any(length == 0 for length in lengths):
        for iterable in iterables:
            yield from iterable
        return
    iterators = [iter(iterable) for iterable in iterables]
    if len(lengths) == 2:
        # The two-stream case is the classic Bresenham line: divide the
        # longer stream into groups and emit one short-stream item after each
        # group (plus a final trailing group when it does not divide evenly).
        if lengths[0] >= lengths[1]:
            long_index, short_index = 0, 1
        else:
            long_index, short_index = 1, 0
        long_length = lengths[long_index]
        short_length = lengths[short_index]
        group_count = short_length
        if long_length % short_length:
            group_count += 1
        base, extra = divmod(long_length, group_count)
        short_iterator = iterators[short_index]
        for group in range(group_count):
            size = base + (1 if group < extra else 0)
            for _ in range(size):
                yield next(iterators[long_index])
            if group < short_length:
                yield next(short_iterator)
        return
    # For more than two streams, sort normalized item positions.  This is a
    # stable multidimensional Bresenham ordering.
    events = []
    for i, length in enumerate(lengths):
        for j in range(length):
            rank = (j + 1) / length
            if rank == 1.0:
                tie = (-length, i)
            else:
                tie = (0, i)
            events.append((rank, tie, i))
    events.sort()
    for _, _, i in events:
        yield next(iterators[i])


def map_reduce(iterable, keyfunc, valuefunc=None, reducefunc=None):
    """Build a dictionary mapping categories to transformed/summarized items."""
    result = defaultdict(list)
    if valuefunc is None:
        for item in iterable:
            result[keyfunc(item)].append(item)
    else:
        for item in iterable:
            result[keyfunc(item)].append(valuefunc(item))
    if reducefunc is not None:
        for key, values in result.items():
            result[key] = reducefunc(values)
    result.default_factory = None
    return result


def sort_together(
    iterables,
    key_list=(0,),
    key=None,
    reverse: bool = False,
    strict: bool = False,
):
    """Sort multiple iterables together using selected key columns."""
    columns = [list(iterable) for iterable in iterables]
    if not columns:
        return []
    lengths = {len(column) for column in columns}
    if strict and len(lengths) > 1:
        raise UnequalIterablesError("Iterables have different lengths")
    if not strict:
        minimum = min(lengths)
        columns = [column[:minimum] for column in columns]
    key_list = tuple(key_list)
    rows = list(zip(*columns))
    if key is not None:
        sort_key = lambda row: key(*(row[i] for i in key_list))
    else:
        sort_key = lambda row: tuple(row[i] for i in key_list)
    rows.sort(key=sort_key, reverse=reverse)
    if not rows:
        return [tuple() for _ in columns]
    return [tuple(row[i] for row in rows) for i in range(len(columns))]


# ---------------------------------------------------------------------------
# Selection, locating and simple predicates


def first(iterable: Iterable[_T], default=_marker):
    """Return the first item of *iterable*, or *default*."""
    try:
        return next(iter(iterable))
    except StopIteration:
        if default is _marker:
            raise ValueError("iterable is empty") from None
        return default


def last(iterable: Iterable[_T], default=_marker):
    """Return the last item of *iterable*, or *default*."""
    try:
        return deque(iterable, maxlen=1)[0]
    except IndexError:
        if default is _marker:
            raise ValueError("iterable is empty") from None
        return default


def nth(iterable: Iterable[_T], n: int, default=None):
    """Return the *n*-th item of *iterable* or *default*."""
    if n >= 0:
        item = next(islice(iterable, n, None), _marker)
    else:
        cache = deque(iterable, maxlen=-n)
        if len(cache) < -n:
            item = _marker
        else:
            item = cache[0]
    if item is _marker:
        return default
    return item


def nth_or_last(iterable: Iterable[_T], n: int, default=_marker):
    """Return the nth or the last item of *iterable*."""
    if n < 0:
        items = list(iterable)
        if not items:
            if default is _marker:
                raise ValueError("iterable is empty")
            return default
        try:
            return items[n]
        except IndexError:
            if default is _marker:
                raise ValueError("index out of range") from None
            return default
    iterator = iter(iterable)
    cache = deque(islice(iterator, n + 1), maxlen=n + 1)
    if not cache:
        if default is _marker:
            raise ValueError("iterable is empty")
        return default
    if len(cache) <= n:
        return cache[-1]
    return cache[n]


def ilen(iterable: Iterable) -> int:
    """Return the number of items in *iterable*."""
    return sum(1 for _ in iterable)


def one(iterable, too_short=None, too_long=None):
    """Return the only item in *iterable*, or raise."""
    iterator = iter(iterable)
    try:
        first_item = next(iterator)
    except StopIteration:
        if too_short is None:
            raise ValueError(
                "too few items in iterable (expected 1)"
            ) from None
        if isinstance(too_short, BaseException):
            raise too_short
        raise too_short("too few items in iterable (expected 1)")
    try:
        second_item = next(iterator)
    except StopIteration:
        return first_item
    if too_long is None:
        raise ValueError(
            "Expected exactly one item in iterable, but got {!r}, {!r}, "
            "and perhaps more.".format(first_item, second_item)
        )
    if isinstance(too_long, BaseException):
        raise too_long
    raise too_long("Expected exactly one item in iterable.")


def strictly_n(iterable, n, too_short=None, too_long=None):
    """Validate that *iterable* has exactly *n* items."""
    if too_short is None:
        def too_short(item_count):
            raise ValueError(f"too few items in iterable (got {item_count})")

    if too_long is None:
        def too_long(item_count):
            raise ValueError(f"too many items in iterable (got at least {item_count})")

    iterator = iter(iterable)
    emitted = 0
    for _ in range(n):
        try:
            item = next(iterator)
        except StopIteration:
            too_short(emitted)
            return
        emitted += 1
        yield item
    try:
        next(iterator)
    except StopIteration:
        return
    too_long(n + 1)


def first_true(iterable, default=None, pred=None):  # type: ignore[no-redef]
    """Return the first true value in *iterable*."""
    return next(filter(pred, iterable), default)


def locate(iterable, pred=bool, window_size=None):
    """Yield indexes where *pred* is true."""
    if window_size is None:
        for index, item in enumerate(iterable):
            if pred(item):
                yield index
    else:
        if window_size < 1:
            raise ValueError("window_size must be positive")
        for index, window in enumerate(windowed(iterable, window_size)):
            if len(window) == window_size and pred(*window):
                yield index


def rlocate(iterable, pred=bool, window_size=None):
    """Yield matching indexes from right to left."""
    items = list(iterable)
    if window_size is None:
        for index in range(len(items) - 1, -1, -1):
            if pred(items[index]):
                yield index
    else:
        if window_size < 1:
            raise ValueError("window_size must be positive")
        for index in range(len(items) - window_size, -1, -1):
            if pred(*items[index : index + window_size]):
                yield index


def extract(iterable, indices):
    """Yield values at the specified nonnegative indices."""
    indices = list(indices)
    for index in indices:
        if index < 0:
            raise ValueError("indices must be nonnegative")

    def _extract():
        ordered = sorted(enumerate(indices), key=lambda pair: pair[1])
        result = [None] * len(indices)
        iterator = iter(iterable)
        position = -1
        for output_index, target in ordered:
            try:
                # Advance to the requested index.
                while position < target:
                    item = next(iterator)
                    position += 1
            except StopIteration:
                raise IndexError("index out of range") from None
            result[output_index] = item
        yield from result

    return _extract()


def argmin(iterable, *, key=None):
    """Index of the first occurrence of a minimum value."""
    iterator = iter(iterable)
    try:
        best = next(iterator)
    except StopIteration:
        raise ValueError("argmin() arg is an empty sequence") from None
    best_key = best if key is None else key(best)
    best_index = 0
    for index, item in enumerate(iterator, 1):
        item_key = item if key is None else key(item)
        if item_key < best_key:
            best = item
            best_key = item_key
            best_index = index
    return best_index


def argmax(iterable, *, key=None):
    """Index of the first occurrence of a maximum value."""
    iterator = iter(iterable)
    try:
        best = next(iterator)
    except StopIteration:
        raise ValueError("argmax() arg is an empty sequence") from None
    best_key = best if key is None else key(best)
    best_index = 0
    for index, item in enumerate(iterator, 1):
        item_key = item if key is None else key(item)
        if item_key > best_key:
            best = item
            best_key = item_key
            best_index = index
    return best_index


def all_unique(iterable, key=None) -> bool:  # type: ignore[no-redef]
    """Return ``True`` if all elements are unique."""
    seen = set()
    seen_unhashable = []
    for element in iterable:
        k = element if key is None else key(element)
        try:
            if k in seen:
                return False
            seen.add(k)
        except TypeError:
            if k in seen_unhashable:
                return False
            seen_unhashable.append(k)
    return True


def is_sorted(iterable, key=None, reverse: bool = False, strict: bool = False) -> bool:
    """Return ``True`` if the items are in sorted order."""
    iterator = iter(iterable)
    try:
        previous = next(iterator)
    except StopIteration:
        return True
    previous_key = previous if key is None else key(previous)
    for item in iterator:
        item_key = item if key is None else key(item)
        if reverse:
            if item_key > previous_key or (strict and item_key == previous_key):
                return False
        else:
            if item_key < previous_key or (strict and item_key == previous_key):
                return False
        previous_key = item_key
    return True


def iequals(*iterables: Iterable) -> bool:
    """Return ``True`` if all iterables contain equal items in order."""
    iterators = [iter(iterable) for iterable in iterables]
    if not iterators:
        return True
    sentinel = object()
    while True:
        values = [next(iterator, sentinel) for iterator in iterators]
        if all(value is sentinel for value in values):
            return True
        if any(value is sentinel for value in values):
            return False
        first_value = values[0]
        if any(value != first_value for value in values[1:]):
            return False


def minmax(iterable_or_value, *others, key=None, default=_marker):
    """Return both the smallest and largest items in one pass."""
    if others:
        iterator = iter((iterable_or_value,) + others)
    else:
        try:
            iterator = iter(iterable_or_value)
        except TypeError:
            iterator = iter((iterable_or_value,))
    try:
        item = next(iterator)
    except StopIteration:
        if default is _marker:
            raise ValueError("minmax() arg is an empty sequence") from None
        return default
    minimum = maximum = item
    minimum_key = maximum_key = item if key is None else key(item)
    for item in iterator:
        item_key = item if key is None else key(item)
        if item_key < minimum_key:
            minimum = item
            minimum_key = item_key
        if item_key > maximum_key:
            maximum = item
            maximum_key = item_key
    return minimum, maximum


def takewhile_inclusive(predicate, iterable):
    """A variant of :func:`takewhile` that yields one extra element."""
    for item in iterable:
        yield item
        if not predicate(item):
            return


def filter_except(validator, iterable, *exceptions):
    """Yield items for which *validator* does not raise *exceptions*."""
    for item in iterable:
        try:
            validator(item)
        except exceptions:
            continue
        yield item


def map_except(function, iterable, *exceptions):
    """Yield transformed items unless *function* raises *exceptions*."""
    for item in iterable:
        try:
            yield function(item)
        except exceptions:
            pass


def filter_map(func, iterable):
    """Apply *func*, yielding only non-``None`` results."""
    for item in iterable:
        result = func(item)
        if result is not None:
            yield result


def map_if(iterable, pred, func, func_else=None):
    """Apply *func* or *func_else* depending on *pred*."""
    if func_else is None:
        func_else = lambda x: x
    for item in iterable:
        yield func(item) if pred(item) else func_else(item)


def iter_suppress(iterable, *exceptions):
    """Yield items, suppressing one of *exceptions* and stopping."""
    iterator = iter(iterable)
    while True:
        try:
            yield next(iterator)
        except StopIteration:
            return
        except exceptions:
            return


def join_mappings(**field_to_map):
    """Join mappings using their common keys."""
    if not field_to_map:
        return {}
    maps = list(field_to_map.items())
    keys = set(maps[0][1])
    for _, mapping in maps[1:]:
        keys.intersection_update(mapping)
    return {
        key: {field: mapping[key] for field, mapping in maps}
        for key in maps[0][1]
        if key in keys
    }


def value_chain(*args):
    """Yield scalar arguments and iterate over non-string iterable ones."""
    for value in args:
        if isinstance(value, (str, bytes)):
            yield value
        else:
            try:
                iterator = iter(value)
            except TypeError:
                yield value
            else:
                yield from iterator


def substrings(iterable):
    """Yield all substrings/subsequences of contiguous items."""
    items = tuple(iterable)
    for length in range(1, len(items) + 1):
        for start in range(len(items) - length + 1):
            yield items[start : start + length]


def substrings_indexes(seq, reverse: bool = False):
    """Yield ``(substr, i, j)`` for all substrings of *seq*."""
    items = []
    n = len(seq)
    for length in range(1, n + 1):
        for start in range(n - length + 1):
            items.append((seq[start : start + length], start, start + length))
    if reverse:
        items.reverse()
    yield from items


def iter_index(iterable, value, start: int = 0, stop: int | None = None):
    """Yield indexes where *value* occurs in *iterable*."""
    if stop is None:
        stop = len(iterable) if hasattr(iterable, "__len__") else None
    if hasattr(iterable, "index"):
        sequence = iterable
        current = start
        while True:
            try:
                index = sequence.index(value, current, stop)
            except ValueError:
                return
            yield index
            current = index + 1
    else:
        sequence = tuple(iterable)
        if stop is None:
            stop = len(sequence)
        if isinstance(value, (str, bytes)):
            # Match substrings for byte/text sequences.
            length = len(value)
            for i in range(start, max(start, stop - length + 1)):
                if sequence[i : i + length] == tuple(value):
                    yield i
        else:
            for i in range(start, stop):
                if sequence[i] == value:
                    yield i


def before_and_after(predicate, it):
    """Return a takewhile iterator and the untaken remainder."""
    iterator = iter(it)
    transition: list = []

    def true_iterator():
        for item in iterator:
            if predicate(item):
                yield item
            else:
                transition.append(item)
                return

    def remainder_iterator():
        yield from transition
        yield from iterator

    return true_iterator(), remainder_iterator()


# ---------------------------------------------------------------------------
# Combinatorics


def _distinct_permutations(seq, r):
    if r == 0:
        yield ()
        return
    used_values = []
    for i, item in enumerate(seq):
        if any(item == previous for previous in used_values):
            continue
        used_values.append(item)
        rest = seq[:i] + seq[i + 1 :]
        for tail in _distinct_permutations(rest, r - 1):
            yield (item,) + tail


def _full(iterable):
    """Yield all distinct full-length permutations of *iterable*."""
    items = list(iterable)
    yield from _distinct_permutations(items, len(items))


def _partial(iterable, r):
    """Yield all distinct *r*-length permutations of *iterable*."""
    yield from _distinct_permutations(list(iterable), r)


def distinct_permutations(iterable, r=None):
    """Yield successive distinct permutations of *iterable*."""
    items = list(iterable)
    r = len(items) if r is None else r
    if r < 0:
        raise ValueError("r must be nonnegative")
    if r > len(items):
        return iter(())
    return _distinct_permutations(items, r)


def distinct_combinations(iterable, r):
    """Yield the distinct combinations of *r* items from *iterable*."""
    if r < 0:
        raise ValueError("r must be nonnegative")
    items = list(iterable)

    def rec(start, remaining):
        if remaining == 0:
            yield ()
            return
        used_values = []
        for i in range(start, len(items)):
            item = items[i]
            if any(item == previous for previous in used_values):
                continue
            used_values.append(item)
            for tail in rec(i + 1, remaining - 1):
                yield (item,) + tail

    return rec(0, r)


def derangements(iterable, r=None):
    """Yield permutations with no element left in its original position."""
    items = list(iterable)
    n = len(items)
    r = n if r is None else r
    if r < 0:
        raise ValueError("r must be nonnegative")
    if r > n:
        return
    for indices in permutations(range(n), r):
        if all(index != position for position, index in enumerate(indices)):
            yield tuple(items[index] for index in indices)


def random_derangement(iterable):
    """Return a random derangement of the elements in *iterable*."""
    items = list(iterable)
    n = len(items)
    if n == 0:
        return ()
    if n == 1:
        raise ValueError("no derangement exists for a one-item iterable")
    indices = list(range(n))
    while True:
        random.shuffle(indices)
        if all(index != position for position, index in enumerate(indices)):
            return tuple(items[index] for index in indices)


def nth_product(index, *args):
    """Equivalent to ``list(product(*args))[index]``."""
    if index < 0:
        raise IndexError("index out of range")
    pools = [tuple(pool) for pool in args]
    total = math.prod(len(pool) for pool in pools)
    if index >= total:
        raise IndexError("index out of range")
    result = []
    for pool in reversed(pools):
        index, digit = divmod(index, len(pool))
        result.append(pool[digit])
    return tuple(reversed(result))


def nth_permutation(iterable, r, index):
    """Equivalent to ``list(permutations(iterable, r))[index]``."""
    pool = tuple(iterable)
    n = len(pool)
    if r < 0 or r > n:
        raise ValueError("r must satisfy 0 <= r <= len(iterable)")
    total = math.perm(n, r)
    if index < 0 or index >= total:
        raise IndexError("index out of range")
    pool = list(pool)
    result = []
    while r:
        block = math.perm(len(pool) - 1, r - 1)
        position, index = divmod(index, block)
        result.append(pool.pop(position))
        r -= 1
    return tuple(result)


def nth_combination_with_replacement(iterable, r, index):
    """Equivalent to combinations_with_replacement enumeration."""
    pool = tuple(iterable)
    n = len(pool)
    if r < 0:
        raise ValueError("r must satisfy 0 <= r <= len(iterable)")
    if r == 0:
        if index != 0:
            raise IndexError("index out of range")
        return ()
    if n == 0:
        raise ValueError("r must satisfy 0 <= r <= len(iterable)")
    total = math.comb(n + r - 1, r)
    if index < 0 or index >= total:
        raise IndexError("index out of range")
    result = []
    start = 0
    while r:
        for i in range(start, n):
            count = math.comb(n - i + r - 2, r - 1)
            if index < count:
                result.append(pool[i])
                start = i
                r -= 1
                break
            index -= count
    return tuple(result)


def combination_index(element, iterable):
    """Equivalent to ``list(combinations(iterable, r)).index(element)``."""
    pool = list(iterable)
    element = list(element)
    n = len(pool)
    r = len(element)
    if r > n:
        raise ValueError("element is not a combination")
    index = 0
    last = -1
    for i, item in enumerate(element):
        try:
            position = pool.index(item, last + 1)
        except ValueError:
            raise ValueError("element is not a combination") from None
        for skipped in range(last + 1, position):
            index += math.comb(n - skipped - 1, r - i - 1)
        last = position
    return index


def combination_with_replacement_index(element, iterable):
    """Equivalent to combinations_with_replacement enumeration index."""
    pool = list(iterable)
    element = list(element)
    n = len(pool)
    r = len(element)
    if r and not n:
        raise ValueError("element is not a combination")
    positions = []
    start = 0
    for item in element:
        try:
            position = pool.index(item, start)
        except ValueError:
            raise ValueError("element is not a combination") from None
        positions.append(position)
        start = position
    transformed = [position + i for i, position in enumerate(positions)]
    return combination_index(transformed, range(n + r - 1))


def permutation_index(element, iterable):
    """Equivalent to ``list(permutations(iterable, r)).index(element)``."""
    pool = list(iterable)
    element = list(element)
    if len(element) > len(pool):
        raise ValueError("element is not a permutation")
    index = 0
    for i, item in enumerate(element):
        try:
            position = pool.index(item)
        except ValueError:
            raise ValueError("element is not a permutation") from None
        index += position * math.perm(len(pool) - 1, len(element) - i - 1)
        pool.pop(position)
    return index


def product_index(element, *args):
    """Equivalent to ``list(product(*args)).index(element)``."""
    pools = [list(pool) for pool in args]
    element = list(element)
    if len(element) != len(pools):
        raise ValueError("element has the wrong number of items")
    lengths = [len(pool) for pool in pools]
    index = 0
    for i, (pool, item) in enumerate(zip(pools, element)):
        try:
            position = pool.index(item)
        except ValueError:
            raise ValueError("element is not in the product") from None
        index += position * math.prod(lengths[i + 1 :])
    return index


def gray_product(*iterables):
    """Like :func:`itertools.product` but change one item per step."""
    pools = [tuple(iterable) for iterable in iterables]
    if any(len(pool) < 2 for pool in pools):
        raise ValueError("all iterables must have at least two items")

    def indices(dimensions, reverse=False):
        if len(dimensions) == 1:
            rng = range(dimensions[0])
            yield from ((i,) for i in (reversed(rng) if reverse else rng))
            return
        current_reverse = reverse
        last_length = dimensions[-1]
        for last_index in (range(last_length - 1, -1, -1) if reverse else range(last_length)):
            for prefix in indices(dimensions[:-1], current_reverse):
                yield prefix + (last_index,)
            current_reverse = not current_reverse

    if not pools:
        yield ()
        return
    for index_tuple in indices(tuple(len(pool) for pool in pools)):
        yield tuple(pool[index] for pool, index in zip(pools, index_tuple))


def partial_product(*iterables):
    """Yield tuples changing one item at a time, covering every value."""
    iterators = [iter(iterable) for iterable in iterables]
    values = []
    for iterator in iterators:
        try:
            values.append(next(iterator))
        except StopIteration:
            return
    yield tuple(values)
    for i, iterator in enumerate(iterators):
        for item in iterator:
            values[i] = item
            yield tuple(values)


def outer_product(func, xs, ys, *args, **kwargs):
    """Apply *func* to every pair from *xs* and *ys*."""
    ys = tuple(ys)
    for x in xs:
        yield tuple(func(x, y, *args, **kwargs) for y in ys)


def _sample_unweighted(iterator, k, strict):
    """Reservoir-sample *k* items from *iterator*."""
    if k < 0:
        raise ValueError("k must be nonnegative")
    reservoir = []
    count = 0
    for item in iterator:
        count += 1
        if len(reservoir) < k:
            reservoir.append(item)
        else:
            replacement = random.randrange(count)
            if replacement < k:
                reservoir[replacement] = item
    if strict and count < k:
        raise ValueError("population is smaller than k")
    return reservoir


def _sample_weighted(iterator, k, weights, strict):
    """Reservoir sample honoring per-item weights."""
    if k < 0:
        raise ValueError("k must be nonnegative")
    heap = []
    count = 0
    for item, weight in zip(iterator, weights):
        count += 1
        if weight < 0:
            raise ValueError("weights must be nonnegative")
        if weight == 0:
            key = float("-inf")
        else:
            key = math.log(random.random()) / weight
        if len(heap) < k:
            heapq.heappush(heap, (key, count, item))
        elif k and key > heap[0][0]:
            heapq.heapreplace(heap, (key, count, item))
    if strict and count < k:
        raise ValueError("population is smaller than k")
    return [item for _, _, item in heap]


def _sample_counted(population, k, counts, strict):
    """Reservoir sample where each population item has a multiplicity."""
    if k < 0:
        raise ValueError("k must be nonnegative")
    reservoir = []
    seen = 0
    for item, count in zip(population, counts):
        if count < 0:
            raise ValueError("counts must be nonnegative")
        for _ in range(count):
            seen += 1
            if len(reservoir) < k:
                reservoir.append(item)
            else:
                replacement = random.randrange(seen)
                if replacement < k:
                    reservoir[replacement] = item
    if strict and seen < k:
        raise ValueError("population is smaller than k")
    return reservoir


def sample(iterable, k, weights=None, *, counts=None, strict=False):
    """Return a random sample of *k* items from *iterable*."""
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    if weights is not None and counts is not None:
        raise TypeError("weights and counts are mutually exclusive")
    if counts is not None:
        if weights is not None:
            raise TypeError("weights and counts are mutually exclusive")
        return _sample_counted(iter(iterable), k, iter(counts), strict)
    if weights is not None:
        return _sample_weighted(iter(iterable), k, iter(weights), strict)
    return _sample_unweighted(iter(iterable), k, strict)


# ---------------------------------------------------------------------------
# Numerical sequences and stateful adapters


class numeric_range(Sequence[_T]):
    """An extension of ``range`` supporting arbitrary numeric types."""

    def __init__(self, *args):
        if not 1 <= len(args) <= 3:
            raise TypeError(
                f"numeric_range expected at most 3 arguments, got {len(args)}"
            )
        if len(args) == 1:
            stop = args[0]
            start = stop * 0
            step = stop * 0 + 1
        elif len(args) == 2:
            start, stop = args
            step = start * 0 + 1
        else:
            start, stop, step = args
        if step == 0:
            raise ValueError("numeric_range() arg 3 must not be zero")
        self._start = start
        self._stop = stop
        self._step = step
        try:
            distance = (stop - start) / step
            length = math.ceil(distance)
        except (TypeError, OverflowError):
            length = 0
        self._len = max(0, int(length))

    def __bool__(self) -> bool:
        return self._len > 0

    def __len__(self) -> int:
        return self._len

    def __iter__(self) -> Iterator[_T]:
        for i in range(self._len):
            yield self._start + i * self._step

    def __reversed__(self) -> Iterator[_T]:
        for i in range(self._len - 1, -1, -1):
            yield self._start + i * self._step

    def __contains__(self, elem: object) -> bool:
        try:
            if self._step > 0:
                if not (self._start <= elem < self._stop):
                    return False
            else:
                if not (self._stop < elem <= self._start):
                    return False
            quotient = (elem - self._start) / self._step
            return quotient == int(quotient)
        except (TypeError, ValueError, OverflowError):
            return False

    def __getitem__(self, key):
        if isinstance(key, slice):
            start_index, stop_index, step_index = key.indices(self._len)
            if step_index > 0 and start_index >= stop_index:
                new_start = self._start + start_index * self._step
                new_stop = new_start
            elif step_index < 0 and start_index <= stop_index:
                new_start = self._start + start_index * self._step
                new_stop = new_start
            else:
                new_start = self._start + start_index * self._step
                if stop_index == self._len:
                    new_stop = self._stop
                else:
                    new_stop = self._start + stop_index * self._step
            return numeric_range(new_start, new_stop, self._step * step_index)
        if key < 0:
            key += self._len
        if key < 0 or key >= self._len:
            raise IndexError("numeric_range object index out of range")
        return self._start + key * self._step

    def __eq__(self, other: object) -> bool:
        if isinstance(other, numeric_range):
            return (
                self._start == other._start
                and self._stop == other._stop
                and self._step == other._step
            )
        if isinstance(other, range):
            return list(self) == list(other)
        return NotImplemented

    def __hash__(self) -> int:
        return hash((self._start, self._stop, self._step))

    def __repr__(self) -> str:
        return "numeric_range({!r}, {!r}, {!r})".format(
            self._start, self._stop, self._step
        )

    def __reduce__(self):
        return (type(self), (self._start, self._stop, self._step))

    def count(self, value) -> int:
        return int(value in self)

    def index(self, value):
        if value not in self:
            raise ValueError(f"{value!r} is not in numeric_range")
        return int((value - self._start) / self._step)


def _islice_helper(it: Iterable[_T], s: slice):
    """Return an iterator implementing extended slice semantics."""
    step = 1 if s.step is None else s.step
    if step == 0:
        raise ValueError("slice step cannot be zero")
    start = s.start
    stop = s.stop
    if step > 0:
        if (start is not None and start < 0) or (stop is not None and stop < 0):
            return iter(list(it)[s])
        return islice(it, start, stop, step)
    # Negative steps.
    if start is not None and start >= 0 and (stop is None or stop >= 0):
        prefix = list(islice(it, start + 1))
        return iter(prefix[s])
    return iter(list(it)[s])


class islice_extended(Generic[_T], Iterator[_T]):
    """An extension of :func:`itertools.islice` supporting negatives."""

    def __init__(self, iterable: Iterable[_T], *args):
        if len(args) == 0:
            s = slice(None)
        elif len(args) == 1:
            s = slice(None, args[0])
        elif len(args) == 2:
            s = slice(args[0], args[1])
        elif len(args) == 3:
            s = slice(args[0], args[1], args[2])
        else:
            raise TypeError(
                f"islice_extended expected at most 3 arguments, got {len(args)}"
            )
        self._iterable = iterable
        self._slice = s
        self._iterator = None

    def __iter__(self):
        return self

    def __next__(self) -> _T:
        if self._iterator is None:
            self._iterator = _islice_helper(iter(self._iterable), self._slice)
        return next(self._iterator)

    def __getitem__(self, index: slice):
        if not isinstance(index, slice):
            raise TypeError("islice_extended indices must be slices")
        return islice_extended(self, index.start, index.stop, index.step)


class run_length:
    """Run-length encoding and decoding."""

    @staticmethod
    def encode(iterable: Iterable[_T]):
        for item, group in groupby(iterable):
            yield item, sum(1 for _ in group)

    @staticmethod
    def decode(iterable: Iterable[tuple[_T, int]]):
        for item, count in iterable:
            yield from repeat(item, count)


class time_limited(Generic[_T], Iterator[_T]):
    """Yield items until *limit_seconds* have elapsed."""

    def __init__(self, limit_seconds: float, iterable: Iterable[_T]) -> None:
        self.limit_seconds = limit_seconds
        self._iterator = iter(iterable)
        self._start = time.monotonic()
        self.timed_out = False

    def __iter__(self):
        return self

    def __next__(self) -> _T:
        if self.limit_seconds <= 0:
            self.timed_out = True
            raise StopIteration
        item = next(self._iterator)
        if time.monotonic() - self._start > self.limit_seconds:
            self.timed_out = True
            raise StopIteration
        return item


class AbortThread(BaseException):
    """Exception used to terminate a ``callback_iter`` background thread."""


class callback_iter(Generic[_T], Iterator[_T]):
    """Convert a callback-style function into an iterator over its calls."""

    def __init__(
        self,
        func: Callable[..., Any],
        callback_kwd: str = "callback",
        wait_seconds: float = 0.1,
    ) -> None:
        import queue

        self._func = func
        self._callback_kwd = callback_kwd
        self._wait_seconds = wait_seconds
        self._queue = queue.Queue()
        self._done = threading.Event()
        self._abort = threading.Event()
        self._thread = None
        self._result = None
        self._exception = None
        self._in_context = False
        self._aborted = False
        self._sentinel = object()

        def callback(*args, **kwargs):
            if self._abort.is_set():
                raise AbortThread()
            self._queue.put((args, kwargs))

        def target():
            try:
                self._result = self._func(**{self._callback_kwd: callback})
            except AbortThread:
                self._aborted = True
            except BaseException as exc:  # propagate to the consumer
                self._exception = exc
            finally:
                self._done.set()
                self._queue.put(self._sentinel)

        self._target = target

    def __enter__(self):
        self._in_context = True
        self._thread = threading.Thread(target=self._target, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._in_context = False
        if not self._done.is_set():
            self._aborted = True
        self._abort.set()
        if self._thread is not None:
            self._thread.join(timeout=1)
        return None

    def __iter__(self):
        return self

    def __next__(self) -> _T:
        import queue

        while True:
            if self._exception is not None:
                raise self._exception
            try:
                item = self._queue.get(timeout=self._wait_seconds)
            except queue.Empty:
                if self._done.is_set():
                    if self._exception is not None:
                        raise self._exception
                    raise StopIteration
                continue
            if item is self._sentinel:
                if self._exception is not None:
                    raise self._exception
                raise StopIteration
            return item

    @property
    def done(self) -> bool:
        return self._done.is_set()

    @property
    def result(self) -> Any:
        if not self._done.is_set():
            if self._in_context:
                raise RuntimeError("callback_iter is still running")
            raise AbortThread()
        if self._aborted:
            raise AbortThread()
        if self._exception is not None:
            raise self._exception
        return self._result


class countable(Generic[_T], Iterator[_T]):
    """Wrap an iterable and count how many items have been consumed."""

    def __init__(self, iterable: Iterable[_T]) -> None:
        self._iterator = iter(iterable)
        self.items_seen = 0

    def __iter__(self):
        return self

    def __next__(self) -> _T:
        item = next(self._iterator)
        self.items_seen += 1
        return item


def consumer(func):
    """Prime a PEP-342 generator so ``send`` can be called immediately."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        generator = func(*args, **kwargs)
        next(generator)
        return generator

    return wrapper


def raise_(exception, *args):
    """Raise *exception* with *args*."""
    raise exception(*args)


def intersperse(e, iterable, n: int = 1):
    """Insert filler *e* between items, leaving *n* items between fillers."""
    if n < 1:
        raise ValueError("n must be at least 1")
    iterator = iter(iterable)
    try:
        first_item = next(iterator)
    except StopIteration:
        return
    yield first_item
    count = 1
    for item in iterator:
        if count == n:
            yield e
            count = 0
        yield item
        count += 1


def doublestarmap(func, iterable):
    """Apply *func* to every mapping in *iterable* using ``**`` unpacking."""
    for item in iterable:
        yield func(**item)


def unique_everseen(iterable, key=None):  # type: ignore[no-redef]
    """Yield unique elements, preserving order."""
    seen = set()
    seen_unhashable = []
    for element in iterable:
        k = element if key is None else key(element)
        try:
            if k in seen:
                continue
            seen.add(k)
        except TypeError:
            if k in seen_unhashable:
                continue
            seen_unhashable.append(k)
        yield element


def unique_justseen(iterable, key=None):  # type: ignore[no-redef]
    """Yield unique elements in order, ignoring serial duplicates."""
    for _, group in groupby(iterable, key):
        yield next(group)


def iter_except(func, exception, first=None):  # type: ignore[no-redef]
    """Call *func* repeatedly until *exception* is raised."""
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        pass


def prepend(value, iterator):
    """Yield *value*, followed by *iterator*."""
    return chain((value,), iterator)


def replace(iterable, pred, substitutes, count=None):
    """Yield items replacing those satisfying *pred* with *substitutes*."""
    replacements_left = count
    for item in iterable:
        if pred(item) and (replacements_left is None or replacements_left > 0):
            yield from substitutes
            if replacements_left is not None:
                replacements_left -= 1
        else:
            yield item


def reshape(matrix, shape):
    """Change the shape of *matrix*."""
    values = list(_flatten_tensor(matrix))
    if isinstance(shape, int):
        if shape < 1:
            raise ValueError("shape must be positive")
        for start in range(0, len(values), shape):
            yield tuple(values[start : start + shape])
        return
    shape = tuple(shape)
    if not shape or any(dimension <= 0 for dimension in shape):
        raise ValueError("shape dimensions must be positive")
    position = 0

    def build(dimensions):
        nonlocal position
        count = dimensions[0]
        if len(dimensions) == 1:
            values_part = values[position : position + count]
            position += len(values_part)
            return tuple(values_part)
        result = []
        for _ in range(count):
            if position >= len(values):
                break
            result.append(build(dimensions[1:]))
        return tuple(result)

    if len(shape) == 1:
        for value in values[: shape[0]]:
            yield value
        return
    yield from build(shape)


def _flatten_tensor(tensor):
    """Depth-first iterator over scalars in a tensor."""
    if _is_scalar(tensor):
        yield tensor
        return
    for item in tensor:
        if _is_scalar(item):
            yield item
        else:
            yield from _flatten_tensor(item)


def _nth_prime_ub(n: int) -> float:  # type: ignore[no-redef]
    """Upper bound for the nth prime (counting from 1)."""
    from .recipes import _nth_prime_ub as _ub

    return _ub(n)


# ---------------------------------------------------------------------------
# General-purpose helpers


def always_iterable(obj, base_type=(str, bytes)):
    """Return an iterator over *obj*, treating scalars as one-item iterables."""
    if obj is None:
        return iter(())
    if base_type is not None and isinstance(obj, base_type):
        return iter((obj,))
    try:
        return iter(obj)
    except TypeError:
        return iter((obj,))


def always_reversible(iterable):
    """An extension of :func:`reversed` for all iterables."""
    if isinstance(iterable, Reversible):
        return reversed(iterable)
    return reversed(list(iterable))


def with_iter(context_manager):
    """Wrap an iterable context manager so it closes when exhausted."""
    with context_manager as iterable:
        yield from iterable


def collapse(iterable, base_type=None, levels=None):
    """Flatten nested iterables, preserving strings and base types."""
    if levels is not None and levels < 0:
        raise ValueError("levels must be nonnegative")

    def walk(item, remaining):
        if isinstance(item, (str, bytes)):
            yield item
            return
        if base_type is not None and isinstance(item, base_type):
            yield item
            return
        if remaining == 0:
            yield item
            return
        try:
            iterator = iter(item)
        except TypeError:
            yield item
            return
        for child in iterator:
            if remaining is None:
                yield from walk(child, None)
            else:
                yield from walk(child, remaining - 1)

    for item in iterable:
        yield from walk(item, levels)


def exactly_n(iterable, n: int, predicate=bool) -> bool:
    """Return ``True`` if exactly *n* items satisfy *predicate*."""
    iterator = iter(iterable)
    count = 0
    for item in iterator:
        if predicate(item):
            count += 1
            if count > n:
                return False
    return count == n


def repeat_last(iterable, default=None):
    """After *iterable* is exhausted, keep yielding its last element."""
    iterator = iter(iterable)
    try:
        item = next(iterator)
    except StopIteration:
        yield from repeat(default)
        return
    yield item
    for item in iterator:
        yield item
    yield from repeat(item)


def side_effect(func, iterable, chunk_size=None, before=None, after=None):
    """Invoke *func* during iteration and yield the original items."""
    try:
        if before is not None:
            before()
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


# Public names are collected explicitly so the top-level package can present
# a stable, well documented API.
__all__ = [
    "AbortThread",
    "adjacent",
    "all_equal",
    "all_unique",
    "always_iterable",
    "always_reversible",
    "argmax",
    "argmin",
    "argsort",
    "before_and_after",
    "bucket",
    "batched",
    "callback_iter",
    "chunked",
    "chunked_even",
    "circular_shifts",
    "classify_unique",
    "collapse",
    "combination_index",
    "combination_with_replacement_index",
    "consecutive_groups",
    "constrained_batches",
    "consumer",
    "convolve",
    "count_cycle",
    "countable",
    "derangements",
    "dft",
    "distinct_combinations",
    "distinct_permutations",
    "distribute",
    "divide",
    "dotproduct",
    "doublestarmap",
    "duplicates_everseen",
    "duplicates_justseen",
    "exactly_n",
    "extract",
    "factor",
    "filter_except",
    "filter_map",
    "first",
    "first_true",
    "flatten",
    "gray_product",
    "groupby_transform",
    "grouper",
    "ichunked",
    "idft",
    "iequals",
    "ilen",
    "interleave",
    "interleave_evenly",
    "interleave_longest",
    "interleave_randomly",
    "intersperse",
    "is_prime",
    "is_sorted",
    "islice_extended",
    "iter_except",
    "iter_index",
    "iter_suppress",
    "join_mappings",
    "last",
    "locate",
    "longest_common_prefix",
    "loops",
    "lstrip",
    "make_decorator",
    "map_except",
    "map_if",
    "map_reduce",
    "mark_ends",
    "matmul",
    "minmax",
    "multinomial",
    "ncycles",
    "nth",
    "nth_combination",
    "nth_combination_with_replacement",
    "nth_or_last",
    "nth_permutation",
    "nth_prime",
    "nth_product",
    "numeric_range",
    "one",
    "outer_product",
    "pad_none",
    "padded",
    "padnone",
    "pairwise",
    "partial_product",
    "partition",
    "partitions",
    "peekable",
    "permutation_index",
    "polynomial_derivative",
    "polynomial_eval",
    "polynomial_from_roots",
    "powerset",
    "powerset_of_sets",
    "prepend",
    "product_index",
    "quantify",
    "raise_",
    "random_combination",
    "random_combination_with_replacement",
    "random_derangement",
    "random_permutation",
    "random_product",
    "repeat_each",
    "repeat_last",
    "repeatfunc",
    "replace",
    "reshape",
    "rlocate",
    "roundrobin",
    "rstrip",
    "run_length",
    "running_median",
    "sample",
    "UnequalIterablesError",
    "SequenceView",
    "seekable",
    "set_partitions",
    "side_effect",
    "sieve",
    "sliding_window",
    "sort_together",
    "split_after",
    "split_at",
    "split_before",
    "split_into",
    "split_when",
    "spy",
    "stagger",
    "strictly_n",
    "sliced",
    "strip",
    "subslices",
    "substrings",
    "substrings_indexes",
    "sum_of_squares",
    "tabulate",
    "tail",
    "take",
    "takewhile_inclusive",
    "time_limited",
    "totient",
    "triplewise",
    "unique",
    "unzip",
    "unique_everseen",
    "unique_in_window",
    "unique_justseen",
    "unique_to_each",
    "unfold",
    "value_chain",
    "windowed",
    "windowed_complete",
    "with_iter",
    "zip_broadcast",
    "zip_equal",
    "zip_offset",
]


def make_decorator(wrapping_func, result_index=0):
    """Return a decorator version of *wrapping_func*."""
    def decorator(*args, **kwargs):
        def outer_wrapper(func):
            @wraps(func)
            def inner_wrapper(*func_args, **func_kwargs):
                result = func(*func_args, **func_kwargs)
                call_args = list(args)
                call_args.insert(result_index, result)
                return wrapping_func(*call_args, **kwargs)

            return inner_wrapper

        return outer_wrapper

    return decorator


# Small compatibility constants used by some callers of the numeric helpers.
_primes_below_211 = tuple(sieve(211))
_perfect_tests = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
_private_randrange = random.randrange

__version__ = "10.8.0"


def unique(iterable, key=None):
    """Alias for :func:`unique_everseen`."""
    return unique_everseen(iterable, key)
