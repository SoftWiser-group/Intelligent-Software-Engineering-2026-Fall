"""Chunking, lookahead, and windowing tools for iterables."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from functools import partial
from itertools import chain, count, islice, repeat
from operator import index
from typing import Protocol, TypeVar, overload

from ._combinatorics import *  # noqa: F403
from ._combinatorics import __all__ as _combinatorial_exports
from ._extra_recipes import circular_shifts, pad_none, padnone, substrings, substrings_indexes, windowed_complete
from ._grouping import *  # noqa: F403
from ._grouping import (
    __all__ as _grouping_exports,
    _SizedIterable as _SizedIterable,
    _SizedReversible as _SizedReversible,
)
from ._number_theory import _nth_prime_bounds as _nth_prime_bounds, _nth_prime_ub as _nth_prime_ub, nth_prime
from ._numeric import *  # noqa: F403
from ._numeric import __all__ as _numeric_exports, _complex_sumprod as _complex_sumprod, _NumberT as _NumberT
from ._selection import *  # noqa: F403
from ._selection import (
    __all__ as _selection_exports,
    _Raisable as _Raisable,
    _SupportsLessThan as _SupportsLessThan,
    _SupportsLessThanT as _SupportsLessThanT,
    _sample_counted as _sample_counted,
    _sample_unweighted as _sample_unweighted,
    _sample_weighted as _sample_weighted,
)
from ._wrappers import *  # noqa: F403
from ._wrappers import __all__ as _wrapper_exports, _GenFn as _GenFn, _islice_helper as _islice_helper
from .recipes import consume, take

__all__ = [
    'SequenceView',
    'chunked',
    'ichunked',
    'peekable',
    'seekable',
    'sliced',
    'split_after',
    'split_at',
    'split_before',
    'split_into',
    'split_when',
    'spy',
    'windowed',
    'circular_shifts', 'nth_prime', 'pad_none', 'padnone', 'substrings',
    'substrings_indexes', 'windowed_complete', *_combinatorial_exports,
    *_grouping_exports, *_numeric_exports, *_selection_exports, *_wrapper_exports,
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
_marker = object()


class _SupportsSlicing(Protocol[_T_co]):
    def __getitem__(self, key: slice, /) -> _T_co: ...


def chunked(
    iterable: Iterable[_T], n: int | None, strict: bool = False
) -> Iterator[list[_T]]:
    """Yield successive lists of *n* items, or one list if *n* is ``None``.

    A short final chunk is yielded by default. In strict mode a short chunk
    raises ``ValueError`` and *n* must be specified.
    """
    if strict and n is None:
        raise ValueError('n must not be None when using strict mode.')
    chunks = iter(partial(take, n, iter(iterable)), [])
    if not strict:
        return chunks

    def strict_chunks() -> Iterator[list[_T]]:
        for chunk in chunks:
            if len(chunk) != n:
                raise ValueError('iterable is not divisible by n.')
            yield chunk

    return strict_chunks()


def _ichunk(
    iterator: Iterator[_T], n: int
) -> tuple[Iterator[_T], Callable[..., int]]:
    """Provide a lazy chunk and a callback for caching its unconsumed items."""
    items = islice(iterator, n)
    cache: deque[_T] = deque()

    def materialize_next(count: int | None = 1) -> int:
        cache.extend(islice(items, count))
        return len(cache)

    def read_chunk() -> Iterator[_T]:
        while True:
            try:
                item = cache.popleft() if cache else next(items)
            except StopIteration:
                return
            yield item

    return read_chunk(), materialize_next


def ichunked(iterable: Iterable[_T], n: int) -> Iterator[Iterator[_T]]:
    """Yield lazy chunks of up to *n* items.

    Consuming chunks in order avoids buffering except for a one-item preview.
    Requesting the next chunk caches any unread items in the current one.
    """
    source = iter(iterable)
    while True:
        chunk, materialize_next = _ichunk(source, n)
        if not materialize_next():
            return
        yield chunk
        materialize_next(None)


def sliced(seq: _SupportsSlicing[_T], n: int, strict: bool = False) -> Iterator[_T]:
    """Yield successive slices, preserving the sequence's slice type."""
    if n < 0:
        raise ValueError('n must not be negative')
    for start in count(0, n):
        part = seq[start : start + n]
        if not part:
            return
        if strict and len(part) != n:  # type: ignore[arg-type]
            raise ValueError('seq is not divisible by n.')
        yield part


def split_at(
    iterable: Iterable[_T],
    pred: Callable[[_T], object],
    maxsplit: int = -1,
    keep_separator: bool = False,
) -> Iterator[list[_T]]:
    """Split at matching items, optionally yielding them in singleton groups."""
    source = iter(iterable)
    group: list[_T] = []
    if maxsplit != 0:
        for item in source:
            if pred(item):
                yield group
                if keep_separator:
                    yield [item]
                group = []
                maxsplit -= 1
                if maxsplit == 0:
                    break
            else:
                group.append(item)
    group.extend(source)
    yield group


def split_before(
    iterable: Iterable[_T], pred: Callable[[_T], object], maxsplit: int = -1
) -> Iterator[list[_T]]:
    """Start a new group just before each match, with no leading empty group."""
    source = iter(iterable)
    group: list[_T] = []
    if maxsplit != 0:
        for item in source:
            if pred(item) and group:
                yield group
                group = [item]
                maxsplit -= 1
                if maxsplit == 0:
                    break
            else:
                group.append(item)
    group.extend(source)
    if group:
        yield group


def split_after(
    iterable: Iterable[_T], pred: Callable[[_T], object], maxsplit: int = -1
) -> Iterator[list[_T]]:
    """End each group at a matching item, with no trailing empty group."""
    source = iter(iterable)
    group: list[_T] = []
    if maxsplit != 0:
        for item in source:
            group.append(item)
            if pred(item):
                yield group
                group = []
                maxsplit -= 1
                if maxsplit == 0:
                    break
    group.extend(source)
    if group:
        yield group


def split_when(
    iterable: Iterable[_T],
    pred: Callable[[_T, _T], object],
    maxsplit: int = -1,
) -> Iterator[list[_T]]:
    """Split between successive items when *pred* accepts the pair."""
    source = iter(iterable)
    group = take(1, source)
    if not group:
        return
    if maxsplit != 0:
        for item in source:
            if pred(group[-1], item):
                yield group
                group = [item]
                maxsplit -= 1
                if maxsplit == 0:
                    break
            else:
                group.append(item)
    group.extend(source)
    yield group


def split_into(iterable: Iterable[_T], sizes: Iterable[int | None]) -> Iterator[list[_T]]:
    """Yield one list for each size, stopping after a ``None`` takes the remainder."""
    source = iter(iterable)
    for size in sizes:
        yield take(size, source)
        if size is None:
            return


class peekable(Iterator[_T]):
    """Wrap an iterable to support non-consuming peeks, indexing, and prepending."""

    def __init__(self, iterable: Iterable[_T]) -> None:
        self._source = iter(iterable)
        self._cache: deque[_T] = deque()

    def __iter__(self) -> peekable[_T]:
        return self

    def __next__(self) -> _T:
        return self._cache.popleft() if self._cache else next(self._source)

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

    def peek(self, default: object = _marker) -> object:
        """Return the next item, or the default on exhaustion if it was given."""
        if not self._cache:
            try:
                self._cache.append(next(self._source))
            except StopIteration:
                if default is _marker:
                    raise
                return default
        return self._cache[0]

    def prepend(self, *items: _T) -> None:
        """Put *items* ahead of the remaining iterator, in the given order."""
        self._cache.extendleft(reversed(items))

    @overload
    def __getitem__(self, key: int) -> _T: ...

    @overload
    def __getitem__(self, key: slice) -> list[_T]: ...

    def __getitem__(self, key: int | slice) -> _T | list[_T]:
        if isinstance(key, slice):
            return self._get_slice(key)
        position = index(key)
        if position < 0:
            self._cache.extend(self._source)
        elif position >= len(self._cache):
            self._cache.extend(islice(self._source, position + 1 - len(self._cache)))
        return self._cache[position]

    def _get_slice(self, key: slice) -> list[_T]:
        start = None if key.start is None else index(key.start)
        stop = None if key.stop is None else index(key.stop)
        step = 1 if key.step is None else index(key.step)
        if step == 0:
            raise ValueError('slice step cannot be zero')

        # An open endpoint in the direction of travel can require replaying
        # the entire source. Bounded slices only cache the necessary prefix.
        boundary = stop if step > 0 else (None if start is None else start + 1)
        if boundary is None or any(i is not None and i < 0 for i in (start, stop)):
            self._cache.extend(self._source)
        elif boundary > len(self._cache):
            self._cache.extend(islice(self._source, boundary - len(self._cache)))

        left, right, stride = slice(start, stop, step).indices(len(self._cache))
        if stride > 0:
            return list(islice(self._cache, left, right, min(stride, len(self._cache) + 1)))
        return list(self._cache)[slice(start, stop, step)]


class SequenceView(Sequence[_T]):
    """A read-only view of a sequence that reflects changes to its contents."""

    def __init__(self, target: Sequence[_T] | deque[_T]) -> None:
        if not isinstance(target, (Sequence, deque)):
            raise TypeError('SequenceView target must be a sequence')
        self._target = target

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self._target!r})'

    def __len__(self) -> int:
        return len(self._target)

    def __iter__(self) -> Iterator[_T]:
        return iter(self._target)

    @overload
    def __getitem__(self, key: int) -> _T: ...

    @overload
    def __getitem__(self, key: slice) -> Sequence[_T]: ...

    def __getitem__(self, key: int | slice) -> _T | Sequence[_T]:
        if isinstance(key, slice) and isinstance(self._target, deque):
            return list(self._target)[key]
        return self._target[key]


class seekable(Iterator[_T]):
    """Wrap an iterator with replay and lookahead over a growing or bounded cache.

    With *maxlen*, seeking is relative to the oldest retained cache entry.
    """

    def __init__(self, iterable: Iterable[_T], maxlen: int | None = None) -> None:
        self._source = peekable(iterable)
        self._cache: list[_T] | deque[_T] = [] if maxlen is None else deque(maxlen=maxlen)
        self._position = 0
        self._maxlen = maxlen

    def __iter__(self) -> seekable[_T]:
        return self

    def __next__(self) -> _T:
        if self._position < len(self._cache):
            item = self._cache[self._position]
            self._position += 1
        else:
            item = next(self._source)
            self._cache.append(item)
            self._position = len(self._cache)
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

    def peek(self, default: object = _marker) -> object:
        """Look ahead one item, using *default* if supplied and exhausted."""
        if self._maxlen == 0:
            return self._source.peek(default)
        try:
            item = next(self)
        except StopIteration:
            if default is _marker:
                raise
            return default
        self._position -= 1
        return item

    def elements(self) -> SequenceView[_T]:
        """Return a read-only view that updates as the cache changes."""
        return SequenceView(self._cache)

    def seek(self, index: int) -> None:
        """Set the next position, advancing the source if needed."""
        position = max(0, index)
        cached = len(self._cache)
        self._position = min(position, cached)
        if position > cached:
            consume(self, position - cached)

    def relative_seek(self, count: int) -> None:
        """Move *count* positions from the current next-item position."""
        self.seek(self._position + count)


def spy(iterable: Iterable[_T], n: int = 1) -> tuple[list[_T], Iterator[_T]]:
    """Return a preview of up to *n* items and an iterator that replays them."""
    source = iter(iterable)
    preview = take(n, source)
    return preview, chain(tuple(preview), source)


def windowed(
    seq: Iterable[_T], n: int, fillvalue: _U | None = None, step: int = 1
) -> Iterator[tuple[_T | _U | None, ...]]:
    """Yield width-*n* tuples spaced *step* items apart, padding a short window.

    >>> list(windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2))
    [(1, 2, 3), (3, 4, 5), (5, 6, '!')]
    """
    if n < 0:
        raise ValueError('n must not be negative')
    if step < 1:
        raise ValueError('step must be at least one')
    if n == 0:
        yield ()
        return

    source = iter(seq)
    window: deque[_T | _U | None] = deque(islice(source, n), maxlen=n)
    if not window:
        return
    if len(window) < n:
        window.extend(repeat(fillvalue, n - len(window)))
        yield tuple(window)
        return

    yield tuple(window)
    # Padding can finish a partially advanced window. Limiting it to n - 1
    # prevents emitting a window containing only padding when the step is large.
    padding = repeat(fillvalue, min(step - 1, n - 1))
    advances = map(window.append, chain(source, padding))
    for _ in islice(advances, step - 1, None, step):
        yield tuple(window)
