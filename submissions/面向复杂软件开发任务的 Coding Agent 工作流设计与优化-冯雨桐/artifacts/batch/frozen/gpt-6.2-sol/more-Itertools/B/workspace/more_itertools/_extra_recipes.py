"""Additional sequence and stream recipes."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from itertools import chain, count, islice, repeat, starmap, tee
from math import gcd
from operator import index, itemgetter
from typing import Any, TypeVar

__all__ = [
    'batched', 'before_and_after', 'circular_shifts', 'iter_except', 'iter_index',
    'loops', 'ncycles', 'pad_none', 'padnone', 'partition', 'repeatfunc',
    'roundrobin', 'subslices', 'substrings', 'substrings_indexes', 'tabulate',
    'windowed_complete',
]

_T = TypeVar('_T')


def _batched(iterable: Iterable[_T], n: int, *, strict: bool = False) -> Iterator[tuple[_T, ...]]:
    """Batch data into tuples of length *n*, optionally rejecting a short tail."""
    n = index(n)
    if n < 1:
        raise ValueError('n must be at least one')
    source = iter(iterable)

    def batches() -> Iterator[tuple[_T, ...]]:
        for batch in iter(lambda: tuple(islice(source, n)), ()):
            if strict and len(batch) != n:
                raise ValueError('batched(): incomplete batch')
            yield batch

    return batches()


try:
    from itertools import batched as _native_batched
except ImportError:
    pass
else:
    import sys

    if sys.version_info >= (3, 13):
        _batched = _native_batched

batched = _batched


def roundrobin(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Visit each iterator in turn until every iterator is exhausted."""
    pending = deque(map(iter, iterables))
    while pending:
        source = pending.popleft()
        try:
            item = next(source)
        except StopIteration:
            continue
        pending.append(source)
        yield item


def circular_shifts(iterable: Iterable[_T], steps: int = 1) -> Iterator[tuple[_T, ...]]:
    """Yield rotations from the original ordering until the positions repeat."""
    pool = tuple(iterable)
    n = len(pool)
    for i in range(n // gcd(n, steps)) if n else ():
        offset = i * steps % n
        yield pool[offset:] + pool[:offset]


def windowed_complete(iterable: Iterable[_T], n: int) -> Iterator[tuple[tuple[_T, ...], tuple[_T, ...], tuple[_T, ...]]]:
    """Yield each complete window together with its prefix and suffix."""
    n = index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    pool = tuple(iterable)
    if n > len(pool):
        raise ValueError('n is larger than the length of the iterable')
    for i in range(len(pool) - n + 1):
        yield pool[:i], pool[i:i + n], pool[i + n:]


def subslices(iterable: Iterable[_T]) -> Iterator[list[_T]]:
    """Yield nonempty contiguous slices ordered by start position, then length."""
    pool = list(iterable)
    for i in range(len(pool)):
        for j in range(i + 1, len(pool) + 1):
            yield pool[i:j]


def substrings(iterable: Iterable[_T]) -> Iterator[tuple[_T, ...]]:
    """Yield nonempty contiguous tuples in order of increasing length."""
    return (item for item, _, _ in substrings_indexes(tuple(iterable)))


def substrings_indexes(seq: Sequence[_T], reverse: bool = False) -> Iterator[tuple[Sequence[_T], int, int]]:
    """Yield nonempty slices and their start and exclusive stop indices."""
    n = len(seq)
    widths = range(n, 0, -1) if reverse else range(1, n + 1)
    for width in widths:
        starts = range(n - width, -1, -1) if reverse else range(n - width + 1)
        for start in starts:
            stop = start + width
            yield seq[start:stop], start, stop


def tabulate(function: Callable[[int], _T], start: int = 0) -> Iterator[_T]:
    """Apply *function* to consecutive integers beginning at *start*."""
    return map(function, count(start))


def pad_none(iterable: Iterable[_T]) -> Iterator[_T | None]:
    """Yield the items before yielding ``None`` indefinitely."""
    return chain(iterable, repeat(None))


padnone = pad_none


def ncycles(iterable: Iterable[_T], n: int) -> Iterator[_T]:
    """Repeat the entire input sequence *n* times."""
    if n <= 0:
        return iter(())
    return chain.from_iterable(repeat(tuple(iterable), n))


def repeatfunc(func: Callable[..., _T], times: int | None = None, *args: Any) -> Iterator[_T]:
    """Call *func* with the same arguments repeatedly."""
    arguments = repeat(args) if times is None else repeat(args, times)
    return starmap(func, arguments)


def partition(pred: Callable[[_T], object] | None, iterable: Iterable[_T]) -> tuple[Iterator[_T], Iterator[_T]]:
    """Return lazy iterators over rejected items and accepted items, respectively."""
    predicate = bool if pred is None else pred
    left, right = tee((bool(predicate(item)), item) for item in iterable)
    return ((item for matched, item in left if not matched),
            (item for matched, item in right if matched))


def iter_except(func: Callable[[], _T], exception: type[BaseException] | tuple[type[BaseException], ...],
                first: Callable[[], _T] | None = None) -> Iterator[_T]:
    """Repeatedly call *func* until the specified exception is raised."""
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        return


def before_and_after(predicate: Callable[[_T], object], it: Iterable[_T]) -> tuple[Iterator[_T], Iterator[_T]]:
    """Split at the first predicate failure, preserving the failing item."""
    from .more import peekable

    source = peekable(it)

    def before() -> Iterator[_T]:
        while source and predicate(source.peek()):
            yield next(source)

    return before(), source


def iter_index(iterable: Iterable[_T], value: Any, start: int = 0, stop: int | None = None) -> Iterator[int]:
    """Yield occurrence indices within the specified start and stop bounds."""
    start = index(start)
    stop = None if stop is None else index(stop)
    finder = getattr(iterable, 'index', None)
    if finder is not None and not isinstance(iterable, (dict, deque)):
        if start < 0 or (stop is not None and stop < 0):
            start, stop, _ = slice(start, stop).indices(len(iterable))
        while stop is None or start < stop or (start == stop and isinstance(iterable, (str, bytes)) and value in ('', b'')):
            try:
                found = finder(value, start) if stop is None else finder(value, start, stop)
            except ValueError:
                return
            yield found
            start = found + 1
        return
    for i, element in enumerate(islice(iterable, start, stop), start):
        if element is value or element == value:
            yield i


def loops(n: int) -> Iterable[None]:
    """Return *n* repetitions for loops that do not need an index."""
    return repeat(None, n)
