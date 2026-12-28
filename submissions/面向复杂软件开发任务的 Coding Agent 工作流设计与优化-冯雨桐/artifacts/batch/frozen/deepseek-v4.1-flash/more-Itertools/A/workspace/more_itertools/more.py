"""Enhanced iterator tools.

This module contains the larger, stateful iterator utilities.  The smaller
standalone recipes live in :mod:`more_itertools.recipes`; both modules are
re-exported from the package's top-level namespace.
"""

from __future__ import annotations

import math
import operator
import random
import threading
import time
import warnings
from collections import Counter, defaultdict, deque
from collections.abc import Container, Iterable, Iterator, Sequence, Sized
from functools import reduce, wraps
from itertools import (
    chain,
    combinations,
    count,
    cycle,
    dropwhile,
    groupby,
    islice,
    permutations,
    repeat,
    starmap,
    tee,
    zip_longest,
)
from typing import (
    Any,
    Callable,
    Deque,
    Dict,
    Generic,
    Hashable,
    Iterable as TypingIterable,
    Iterator as TypingIterator,
    List,
    Optional,
    Protocol,
    Sequence as TypingSequence,
    Tuple,
    TypeVar,
    Union,
    overload,
    runtime_checkable,
)

from .recipes import *  # noqa: F401,F403
from .recipes import (
    _batched,
    _complex_sumprod,
    _factor_pollard,
    _factor_trial,
    _is_scalar,
    _nth_prime_bounds,
    _nth_prime_ub,
    _perfect_tests,
    _private_randrange,
    _primes_below_211,
    _running_median_minheap_and_maxheap,
    _running_median_minheap_only,
    _running_median_windowed,
    _shift_to_odd,
    _sliding_window_deque,
    _sliding_window_islice,
    _strong_probable_prime,
    all_equal,
    batched,
    before_and_after,
    consume,
    convolve,
    dft,
    dotproduct,
    factor,
    first_true,
    flatten,
    grouper,
    idft,
    is_prime,
    loops,
    matmul,
    multinomial,
    nth_combination,
    nth_prime,
    pairwise,
    partition,
    polynomial_derivative,
    polynomial_eval,
    polynomial_from_roots,
    powerset,
    quantify,
    random_combination,
    random_combination_with_replacement,
    random_permutation,
    random_product,
    repeatfunc,
    reshape,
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
    unique_everseen,
    unique_justseen,
)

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
_NumberT = TypeVar('_NumberT', float, Any)

_marker = object()
_unknown = object()


# Type protocols used in the public annotations.
@runtime_checkable
class _SizedIterable(Protocol[_T_co]):
    def __len__(self) -> int: ...

    def __iter__(self) -> TypingIterator[_T_co]: ...


@runtime_checkable
class _SizedReversible(Protocol[_T_co]):
    def __len__(self) -> int: ...

    def __reversed__(self) -> TypingIterator[_T_co]: ...


@runtime_checkable
class _SupportsSlicing(Protocol[_T_co]):
    def __getitem__(self, key: slice) -> Any: ...


@runtime_checkable
class _SupportsLessThan(Protocol):
    def __lt__(self, other: Any) -> bool: ...


_SupportsLessThanT = TypeVar('_SupportsLessThanT', bound=_SupportsLessThan)
_GenFn = TypeVar('_GenFn', bound=Callable[..., Iterator[Any]])
_Raisable = Union[BaseException, type]


# ---------------------------------------------------------------------------
# Views and look-ahead iterators
# ---------------------------------------------------------------------------


class SequenceView(Sequence[_T]):
    """A read-only view of a sequence or an updating cache."""

    def __init__(self, target: Sequence[_T]) -> None:
        self._target = target

    def __len__(self) -> int:
        return len(self._target)

    def __getitem__(self, index: Any) -> Any:  # type: ignore[override]
        if isinstance(index, slice):
            return list(self._target)[index]
        return self._target[index]

    def __iter__(self) -> TypingIterator[_T]:
        return iter(self._target)

    def __reversed__(self) -> TypingIterator[_T]:
        return reversed(self._target)  # type: ignore[arg-type]

    def __repr__(self) -> str:
        return f'{type(self).__name__}({list(self._target)!r})'


class peekable(Generic[_T], Iterator[_T]):
    """Wrap an iterator to allow lookahead and prepending elements."""

    def __init__(self, iterable: Iterable[_T]) -> None:
        self._it = iter(iterable)
        self._cache: Deque[_T] = deque()

    def __iter__(self) -> 'peekable[_T]':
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
    def peek(self, default: _U) -> Union[_T, _U]: ...

    def peek(self, default: Any = _marker) -> Any:
        if not self._cache:
            try:
                self._cache.append(next(self._it))
            except StopIteration:
                if default is _marker:
                    raise
                return default
        return self._cache[0]

    def prepend(self, *items: _T) -> None:
        self._cache.extendleft(reversed(items))

    def __next__(self) -> _T:
        if self._cache:
            return self._cache.popleft()
        return next(self._it)

    @overload
    def __getitem__(self, index: int) -> _T: ...

    @overload
    def __getitem__(self, index: slice) -> List[_T]: ...

    def __getitem__(self, index: Any) -> Any:
        if isinstance(index, slice):
            if index.step == 0:
                raise ValueError('slice step cannot be zero')
            if (
                (index.start is not None and index.start < 0)
                or (index.stop is not None and index.stop < 0)
                or (index.step is not None and index.step < 0)
            ):
                self._cache.extend(self._it)
                return list(self._cache)[index]
            limit = index.stop
            while limit is None or len(self._cache) < limit:
                try:
                    self._cache.append(next(self._it))
                except StopIteration:
                    break
            return list(self._cache)[index]

        if not isinstance(index, int):
            raise TypeError('peekable indices must be integers or slices')
        if index >= 0:
            while len(self._cache) <= index:
                try:
                    self._cache.append(next(self._it))
                except StopIteration:
                    raise IndexError('peekable index out of range') from None
            return self._cache[index]

        self._cache.extend(self._it)
        try:
            return self._cache[index]
        except IndexError:
            raise IndexError('peekable index out of range') from None

    def __length_hint__(self) -> int:
        try:
            return len(self._cache) + self._it.__length_hint__()  # type: ignore[attr-defined]
        except AttributeError:
            return len(self._cache)


class seekable(Generic[_T], Iterator[_T]):
    """Wrap an iterator to allow seeking backward and forward."""

    def __init__(self, iterable: Iterable[_T], maxlen: Optional[int] = None) -> None:
        if maxlen is not None and maxlen < 0:
            raise ValueError('maxlen must be non-negative')
        self._it = iter(iterable)
        self._cache: Deque[_T] = deque(maxlen=maxlen)
        self._cache_start = 0
        self._source_index = 0
        self._index = 0
        self._exhausted = False

    def __iter__(self) -> 'seekable[_T]':
        return self

    def _append(self, item: _T) -> None:
        if self._cache.maxlen is not None and len(self._cache) == self._cache.maxlen:
            if self._cache.maxlen == 0:
                self._cache_start += 1
                return
            self._cache_start += 1
        self._cache.append(item)

    def _advance_source(self) -> _T:
        item = next(self._it)
        self._append(item)
        self._source_index += 1
        return item

    def __next__(self) -> _T:
        if self._index < self._cache_start:
            # The requested item has fallen out of the bounded cache.  The
            # closest available position is the beginning of the cache.
            self._index = self._cache_start
        if self._index < self._source_index:
            item = self._cache[self._index - self._cache_start]
            self._index += 1
            return item
        while self._source_index < self._index:
            self._advance_source()
        try:
            item = self._advance_source()
        except StopIteration:
            self._exhausted = True
            raise
        self._index += 1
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
    def peek(self, default: _U) -> Union[_T, _U]: ...

    def peek(self, default: Any = _marker) -> Any:
        index = self._index
        try:
            return next(self)
        except StopIteration:
            if default is _marker:
                raise
            return default
        finally:
            self._index = index

    def elements(self) -> SequenceView[_T]:
        """Return a live view of the cache."""
        return SequenceView(self._cache)

    def seek(self, index: int) -> None:
        if index < 0:
            index = 0
        if index < self._cache_start:
            index = self._cache_start
        while self._source_index < index:
            try:
                self._advance_source()
            except StopIteration:
                break
        self._index = index

    def relative_seek(self, count: int) -> None:
        self.seek(self._index + count)


# ---------------------------------------------------------------------------
# Chunking and grouping
# ---------------------------------------------------------------------------


def chunked(iterable: Iterable[_T], n: int, strict: bool = False) -> Iterator[List[_T]]:
    """Break *iterable* into lists of length *n*."""
    if strict and n is None:
        raise ValueError('n must not be None when using strict mode.')
    source = iter(iterable)

    def gen() -> Iterator[List[_T]]:
        while True:
            chunk = take(n, source)
            if not chunk:
                return
            if strict and len(chunk) != n:
                raise ValueError('iterable is not divisible by n.')
            yield chunk

    return gen()


def _ichunk(iterator: Iterator[_T], n: int) -> Tuple[Iterator[_T], Callable[..., Any]]:
    """Internal lazy chunk loader used by :func:`ichunked`."""
    cache: Deque[_T] = deque()
    consumed = 0
    closed = False
    source_exhausted = False

    def materialize_next(count: Optional[int] = 1) -> bool:
        nonlocal consumed, closed, source_exhausted
        if closed:
            return False
        if count is None:
            # Close this chunk, discarding anything not consumed so that the
            # next chunk begins on a fixed-size boundary.
            cache.clear()
            while consumed < n:
                try:
                    next(iterator)
                except StopIteration:
                    source_exhausted = True
                    consumed = n
                    break
                consumed += 1
            closed = True
            return False
        target = max(1, int(count))
        while len(cache) + consumed < n and len(cache) < target:
            try:
                cache.append(next(iterator))
            except StopIteration:
                source_exhausted = True
                break
        return bool(cache)

    def gen() -> Iterator[_T]:
        nonlocal consumed, closed, source_exhausted
        while consumed < n:
            if cache:
                value = cache.popleft()
            else:
                try:
                    value = next(iterator)
                except StopIteration:
                    source_exhausted = True
                    closed = True
                    return
            consumed += 1
            yield value
        closed = True

    return gen(), materialize_next


def ichunked(iterable: Iterable[_T], n: int) -> Iterator[Iterator[_T]]:
    """Break *iterable* into sub-iterables with *n* elements each."""
    source = iter(iterable)
    while True:
        chunk, materialize_next = _ichunk(source, n)
        if not materialize_next():
            return
        yield chunk
        materialize_next(None)


def chunked_even(iterable: Iterable[_T], n: int) -> Iterator[List[_T]]:
    """Break *iterable* into lists of approximately length *n*."""
    if n < 1:
        raise ValueError('n must be at least one')
    items = list(iterable)
    if not items:
        return
    num_chunks = math.ceil(len(items) / n)
    base, extra = divmod(len(items), num_chunks)
    index = 0
    for i in range(num_chunks):
        length = base + (1 if i < extra else 0)
        yield items[index : index + length]
        index += length


def sliced(seq: Sequence[_T], n: int, strict: bool = False) -> Iterator[Any]:
    """Yield slices of length *n* from a sliceable sequence."""
    if n < 1:
        raise ValueError('n must be at least one')
    for i in range(0, len(seq), n):
        part = seq[i : i + n]
        if strict and len(part) != n:
            raise ValueError('sequence is not divisible by n.')
        yield part


def divide(n: int, iterable: Iterable[_T]) -> Tuple[Iterator[_T], ...]:
    """Divide *iterable* into *n* parts, maintaining order."""
    if n < 1:
        raise ValueError('n must be at least one')
    items = list(iterable)
    q, r = divmod(len(items), n)
    result = []
    index = 0
    for i in range(n):
        size = q + (1 if i < r else 0)
        result.append(iter(items[index : index + size]))
        index += size
    return tuple(result)


def distribute(n: int, iterable: Iterable[_T]) -> Tuple[Iterator[_T], ...]:
    """Distribute items among *n* smaller iterables, round-robin style."""
    if n < 1:
        raise ValueError('n must be at least one')
    children = tee(iterable, n)
    return tuple(islice(it, i, None, n) for i, it in enumerate(children))


def split_at(
    iterable: Iterable[_T],
    pred: Callable[[_T], Any],
    maxsplit: int = -1,
    keep_separator: bool = False,
) -> Iterator[List[_T]]:
    """Yield lists delimited by items for which *pred* is true."""
    if maxsplit == 0:
        yield list(iterable)
        return
    splits = 0
    group: List[_T] = []
    for item in iterable:
        if maxsplit > 0 and splits >= maxsplit:
            group.append(item)
            continue
        if pred(item):
            if keep_separator:
                if group:
                    yield group
                yield [item]
            else:
                yield group
            group = []
            splits += 1
        else:
            group.append(item)
    if group or not keep_separator:
        yield group


def split_before(
    iterable: Iterable[_T], pred: Callable[[_T], Any], maxsplit: int = -1
) -> Iterator[List[_T]]:
    """Split before items for which *pred* is true."""
    if maxsplit == 0:
        yield list(iterable)
        return
    splits = 0
    group: List[_T] = []
    for item in iterable:
        if pred(item) and group and (maxsplit < 0 or splits < maxsplit):
            yield group
            group = []
            splits += 1
        group.append(item)
    if group:
        yield group


def split_after(
    iterable: Iterable[_T], pred: Callable[[_T], Any], maxsplit: int = -1
) -> Iterator[List[_T]]:
    """Split after items for which *pred* is true."""
    if maxsplit == 0:
        yield list(iterable)
        return
    splits = 0
    group: List[_T] = []
    for item in iterable:
        group.append(item)
        if pred(item) and (maxsplit < 0 or splits < maxsplit):
            yield group
            group = []
            splits += 1
    if group:
        yield group


def split_into(iterable: Iterable[_T], sizes: Iterable[Optional[int]]) -> Iterator[List[_T]]:
    """Yield sequential lists whose lengths are given by *sizes*."""
    it = iter(iterable)
    for size in sizes:
        if size is None:
            yield list(it)
        else:
            yield list(islice(it, size))


def split_when(
    iterable: Iterable[_T],
    pred: Callable[[_T, _T], Any],
    maxsplit: int = -1,
) -> Iterator[List[_T]]:
    """Split between successive items when *pred* returns true."""
    iterator = iter(iterable)
    try:
        first = next(iterator)
    except StopIteration:
        return
    splits = 0
    group = [first]
    previous = first
    for item in iterator:
        if (maxsplit < 0 or splits < maxsplit) and pred(previous, item):
            yield group
            group = []
            splits += 1
        group.append(item)
        previous = item
    yield group


class bucket(Generic[_T, _U]):
    """Bucket items into child iterables according to *key*."""

    def __init__(
        self,
        iterable: Iterable[_T],
        key: Callable[[_T], _U],
        validator: Optional[Callable[[_U], object]] = None,
    ) -> None:
        self._it = iter(iterable)
        self._key = key
        self._validator = validator
        self._cache: Dict[Any, List[_T]] = {}
        self._keys: List[Any] = []
        self._done = False

    def _load_one(self) -> bool:
        if self._done:
            return False
        try:
            item = next(self._it)
        except StopIteration:
            self._done = True
            return False
        k = self._key(item)
        if k not in self._cache:
            self._cache[k] = []
            self._keys.append(k)
        self._cache[k].append(item)
        return True

    def __contains__(self, value: object) -> bool:
        if self._validator is not None and not self._validator(value):  # type: ignore[arg-type]
            return False
        if value in self._cache:
            return True
        while self._load_one():
            if value in self._cache:
                return True
        return False

    def __iter__(self) -> Iterator[_U]:
        index = 0
        while True:
            while index < len(self._keys):
                yield self._keys[index]
                index += 1
            if not self._load_one():
                return

    def __getitem__(self, value: object) -> Iterator[_T]:
        if self._validator is not None and not self._validator(value):  # type: ignore[arg-type]
            return iter(())

        def gen() -> Iterator[_T]:
            # Yield already cached items first.  We leave the cache intact so
            # repeated iteration over a bucket remains useful.
            index = 0
            while index < len(self._cache.get(value, ())):
                yield self._cache[value][index]
                index += 1
            while self._load_one():
                items = self._cache.get(value, ())
                while index < len(items):
                    yield items[index]
                    index += 1

        return gen()


def adjacent(
    predicate: Callable[[_T], Any], iterable: Iterable[_T], distance: int = 1
) -> Iterator[Tuple[bool, _T]]:
    """Yield ``(is_adjacent_to_match, item)`` pairs."""
    if distance < 0:
        raise ValueError('distance must be non-negative')
    it = iter(iterable)
    lookahead: Deque[Tuple[_T, bool]] = deque()
    for _ in range(distance + 1):
        try:
            item = next(it)
        except StopIteration:
            break
        lookahead.append((item, bool(predicate(item))))
    past: Deque[bool] = deque(maxlen=distance)
    while lookahead:
        item, current_flag = lookahead[0]
        is_adjacent = any(past) or any(flag for _, flag in lookahead)
        yield is_adjacent, item
        past.append(current_flag)
        lookahead.popleft()
        try:
            new_item = next(it)
        except StopIteration:
            continue
        lookahead.append((new_item, bool(predicate(new_item))))


def groupby_transform(
    iterable: Iterable[_T],
    keyfunc: Optional[Callable[[_T], _U]] = None,
    valuefunc: Optional[Callable[[_T], _V]] = None,
    reducefunc: Optional[Callable[[Iterator[_V]], _W]] = None,
) -> Iterator[Tuple[Any, Any]]:
    """An extension of :func:`itertools.groupby` with transformations."""
    if keyfunc is None:
        keyfunc = lambda x: x
    if valuefunc is None:
        valuefunc = lambda x: x
    if reducefunc is None:
        reducefunc = lambda x: x
    for key, group in groupby(iterable, keyfunc):
        yield key, reducefunc(map(valuefunc, group))


# ---------------------------------------------------------------------------
# Windows and offsets
# ---------------------------------------------------------------------------


def windowed(
    seq: Iterable[_T],
    n: int,
    fillvalue: Optional[_T] = None,
    step: int = 1,
) -> Iterator[Tuple[Optional[_T], ...]]:
    """Return a sliding window of width *n* over *seq*."""
    if n < 0:
        raise ValueError('n must be >= 0')
    if n == 0:
        yield ()
        return
    if step < 1:
        raise ValueError('step must be > 0')

    it = iter(seq)
    window: Deque[Any] = deque(islice(it, n), maxlen=n)
    if len(window) < n:
        window.extend(repeat(fillvalue, n - len(window)))
        yield tuple(window)
        return

    yield tuple(window)
    while True:
        new_items = 0
        for _ in range(step):
            try:
                window.append(next(it))
                new_items += 1
            except StopIteration:
                if new_items:
                    window.extend(repeat(fillvalue, step - new_items))
                break
        if new_items:
            yield tuple(window)
        else:
            return


def stagger(
    iterable: Iterable[_T],
    offsets: Tuple[int, ...] = (-1, 0, 1),
    longest: bool = False,
    fillvalue: Optional[_T] = None,
) -> Iterator[Tuple[Optional[_T], ...]]:
    """Yield tuples whose elements are offset from *iterable*."""
    iterables = tee(iterable, len(offsets))
    return zip_offset(
        *iterables, offsets=offsets, longest=longest, fillvalue=fillvalue
    )


def zip_offset(
    *iterables: Iterable[_T],
    offsets: Tuple[int, ...],
    longest: bool = False,
    fillvalue: Optional[_T] = None,
) -> Iterator[Tuple[Optional[_T], ...]]:
    """Zip iterables together after applying offsets."""
    if len(iterables) != len(offsets):
        raise ValueError('The number of iterables and offsets must match')
    adjusted = []
    for iterable, offset in zip(iterables, offsets):
        iterator = iter(iterable)
        if offset > 0:
            consume(iterator, offset)
            adjusted.append(iterator)
        elif offset < 0:
            adjusted.append(chain(repeat(fillvalue, -offset), iterator))
        else:
            adjusted.append(iterator)
    if longest:
        return zip_longest(*adjusted, fillvalue=fillvalue)
    return zip(*adjusted)


def unzip(iterable: Iterable[Tuple[_T, ...]]) -> Tuple[Iterator[Any], ...]:
    """The inverse of :func:`zip`."""
    it = iter(iterable)
    try:
        first = next(it)
    except StopIteration:
        return ()
    n = len(first)
    copies = tee(chain((first,), it), n)
    return tuple(
        map(operator.itemgetter(i), copy) for i, copy in enumerate(copies)
    )


def sort_together(
    iterables: Iterable[Iterable[_T]],
    key_list: Tuple[int, ...] = (0,),
    key: Optional[Callable[..., Any]] = None,
    reverse: bool = False,
    strict: bool = False,
) -> List[Tuple[_T, ...]]:
    """Sort multiple iterables together by one or more key columns."""
    seqs = [tuple(iterable) for iterable in iterables]
    if not seqs:
        return []
    lengths = {len(seq) for seq in seqs}
    if strict and len(lengths) > 1:
        raise ValueError('iterables have different lengths')
    n = min(lengths) if lengths else 0
    rows = list(zip(*(seq[:n] for seq in seqs)))
    if key is None:
        def keyfunc(row: Tuple[_T, ...]) -> Any:
            return tuple(row[i] for i in key_list)
    else:
        def keyfunc(row: Tuple[_T, ...]) -> Any:
            return key(*(row[i] for i in key_list))
    rows.sort(key=keyfunc, reverse=reverse)
    return [tuple(row[i] for row in rows) for i in range(len(seqs))]


def windowed_complete(
    iterable: Iterable[_T], n: int
) -> Iterator[Tuple[Tuple[_T, ...], Tuple[_T, ...], Tuple[_T, ...]]]:
    """Yield ``(beginning, middle, end)`` windows."""
    seq = tuple(iterable)
    if n < 0 or n > len(seq):
        raise ValueError('n must be between 0 and the length of iterable')
    for i in range(len(seq) - n + 1):
        yield seq[:i], seq[i : i + n], seq[i + n :]


# ---------------------------------------------------------------------------
# Sequence transformations
# ---------------------------------------------------------------------------


def always_iterable(obj: Any, base_type: Optional[Any] = (str, bytes)) -> Iterator[Any]:
    """If *obj* is iterable, return an iterator over it; otherwise wrap it."""
    if obj is None:
        return iter(())
    if base_type is not None and isinstance(obj, base_type):
        return iter((obj,))
    try:
        return iter(obj)
    except TypeError:
        return iter((obj,))


def always_reversible(iterable: Iterable[_T]) -> Iterator[_T]:
    """An extension of :func:`reversed` that supports all iterables."""
    try:
        return reversed(iterable)  # type: ignore[arg-type]
    except TypeError:
        return reversed(list(iterable))


def collapse(
    iterable: Iterable[_T],
    base_type: Optional[Any] = None,
    levels: Optional[int] = None,
) -> Iterator[Any]:
    """Flatten nested iterables into non-iterable values."""
    extra_types = () if base_type is None else base_type
    if not isinstance(extra_types, tuple):
        extra_types = (extra_types,)

    def walk(node: Any, level: int) -> Iterator[Any]:
        if levels is not None and level > levels:
            yield node
            return
        if isinstance(node, (str, bytes)) or isinstance(node, extra_types):
            yield node
            return
        try:
            tree = iter(node)
        except TypeError:
            yield node
            return
        for child in tree:
            yield from walk(child, level + 1)

    return walk(iterable, 0)


def side_effect(
    func: Callable[[Any], Any],
    iterable: Iterable[_T],
    chunk_size: Optional[int] = None,
    before: Optional[Callable[[], Any]] = None,
    after: Optional[Callable[[], Any]] = None,
) -> Iterator[_T]:
    """Invoke *func* for each item or chunk before yielding items."""
    if before is not None:
        before()
    try:
        if chunk_size is None:
            for item in iterable:
                func(item)
                yield item
        else:
            it = iter(iterable)
            while True:
                chunk = take(chunk_size, it)
                if not chunk:
                    return
                func(chunk)
                yield from chunk
    finally:
        if after is not None:
            after()


def intersperse(e: _U, iterable: Iterable[_T], n: int = 1) -> Iterator[Union[_T, _U]]:
    """Intersperse filler *e* among the items in *iterable*."""
    if n < 1:
        raise ValueError('n must be at least one')
    it = iter(iterable)
    try:
        yield next(it)
    except StopIteration:
        return
    for i, item in enumerate(it, 1):
        if i % n == 0:
            yield e
        yield item


def repeat_each(iterable: Iterable[_T], n: int = 2) -> Iterator[_T]:
    """Repeat each element in *iterable* *n* times."""
    return chain.from_iterable(map(repeat, iterable, repeat(n)))


def repeat_last(iterable: Iterable[_T], default: Any = None) -> Iterator[Any]:
    """After *iterable* is exhausted, keep yielding its last element."""
    it = iter(iterable)
    try:
        item = next(it)
    except StopIteration:
        yield from repeat(default)
        return
    yield item
    for item in it:
        yield item
    yield from repeat(item)


def padded(
    iterable: Iterable[_T],
    fillvalue: Any = None,
    n: Optional[int] = None,
    next_multiple: bool = False,
) -> Iterator[Any]:
    """Yield elements and then padding values."""
    count = 0
    for item in iterable:
        yield item
        count += 1
    if n is None:
        yield from repeat(fillvalue)
        return
    if next_multiple:
        target = ((count + n - 1) // n) * n if n > 0 else count
    else:
        target = n
    yield from repeat(fillvalue, max(0, target - count))


def zip_broadcast(
    *objects: Any,
    scalar_types: Optional[Tuple[type, ...]] = (str, bytes),
    strict: bool = False,
) -> Iterator[Tuple[Any, ...]]:
    """A version of :func:`zip` that broadcasts scalar arguments."""
    values: List[Any] = []
    iterables: List[Iterator[Any]] = []
    positions: List[Tuple[bool, int]] = []
    for obj in objects:
        if scalar_types is not None and isinstance(obj, scalar_types):
            is_scalar_obj = True
        else:
            try:
                iter(obj)
            except TypeError:
                is_scalar_obj = True
            else:
                is_scalar_obj = False
        if is_scalar_obj:
            positions.append((True, len(values)))
            values.append(obj)
        else:
            positions.append((False, len(iterables)))
            values.append(None)
            iterables.append(iter(obj))

    if not iterables:
        if objects:
            yield tuple(values)
        return

    sentinel = object()
    while True:
        row: List[Any] = [None] * len(objects)
        exhausted = 0
        any_value = False
        for i, (is_scalar, idx) in enumerate(positions):
            if is_scalar:
                row[i] = values[i]
            else:
                try:
                    row[i] = next(iterables[idx])
                    any_value = True
                except StopIteration:
                    exhausted += 1
                    row[i] = sentinel
        if exhausted == len(iterables):
            return
        if exhausted:
            if strict:
                raise ValueError('iterables have different lengths')
            return
        if any_value:
            yield tuple(row)


# ---------------------------------------------------------------------------
# Interleaving
# ---------------------------------------------------------------------------


def interleave(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Yield from each iterable in turn, until the shortest is exhausted."""
    return chain.from_iterable(zip(*iterables))


def interleave_longest(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Yield from each iterable in turn, skipping exhausted ones."""
    sentinel = object()
    for item in chain.from_iterable(zip_longest(*iterables, fillvalue=sentinel)):
        if item is not sentinel:
            yield item


def interleave_evenly(
    iterables: Iterable[Iterable[_T]], lengths: Optional[Iterable[int]] = None
) -> Iterator[_T]:
    """Interleave several iterables as evenly as possible."""
    seqs = list(iterables)
    if lengths is None:
        lengths_list = [len(seq) for seq in seqs]  # type: ignore[arg-type]
    else:
        lengths_list = list(lengths)
    if len(lengths_list) != len(seqs):
        raise ValueError('lengths must match the number of iterables')
    if not seqs:
        return
    if any(length < 0 for length in lengths_list):
        raise ValueError('lengths must be non-negative')
    total = sum(lengths_list)
    if total == 0:
        return

    # Each item i of a sequence of length n receives the normalized position
    # (i + 1) / n.  Sorting those positions produces a maximally even merge.
    # Ties are broken by the fractional part of total / n, which keeps
    # sequences with different strides from bunching at the end.
    schedule = []
    for index, length in enumerate(lengths_list):
        if not length:
            continue
        stride = total / length
        fractional_stride = stride - int(stride)
        for item_index in range(length):
            schedule.append(
                ((item_index + 1) / length, -fractional_stride, index)
            )
    schedule.sort()
    its = [iter(seq) for seq in seqs]
    for _, _, index in schedule:
        yield next(its[index])


def interleave_randomly(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Repeatedly choose a non-exhausted iterable at random and yield from it."""
    its = [iter(iterable) for iterable in iterables]
    while its:
        index = random.randrange(len(its))
        try:
            yield next(its[index])
        except StopIteration:
            if index != len(its) - 1:
                its[index] = its[-1]
            its.pop()


def substrings(iterable: Iterable[_T]) -> Iterator[Tuple[_T, ...]]:
    """Yield all of the substrings of *iterable*."""
    items = tuple(iterable)
    for length in range(1, len(items) + 1):
        for start in range(len(items) - length + 1):
            yield items[start : start + length]


def substrings_indexes(
    seq: Sequence[_T], reverse: bool = False
) -> Iterator[Tuple[Sequence[_T], int, int]]:
    """Yield all substrings and their positions in *seq*."""
    results = []
    for length in range(1, len(seq) + 1):
        for i in range(len(seq) - length + 1):
            results.append((seq[i : i + length], i, i + length))
    if reverse:
        results.reverse()
    yield from results


def count_cycle(iterable: Iterable[_T], n: Optional[int] = None) -> Iterator[Tuple[int, _T]]:
    """Cycle through items, yielding the completed-cycle count with each."""
    items = tuple(iterable)
    if not items:
        return
    if n is None:
        for index, item in enumerate(cycle(items)):
            yield index // len(items), item
    else:
        for cycle_number in range(n):
            for item in items:
                yield cycle_number, item


def mark_ends(iterable: Iterable[_T]) -> Iterator[Tuple[bool, bool, _T]]:
    """Yield ``(is_first, is_last, item)`` triples."""
    it = iter(iterable)
    try:
        previous = next(it)
    except StopIteration:
        return
    is_first = True
    for item in it:
        yield is_first, False, previous
        is_first = False
        previous = item
    yield is_first, True, previous


def longest_common_prefix(iterables: Iterable[Iterable[_T]]) -> Iterator[_T]:
    """Yield elements of the longest common prefix among *iterables*."""
    for items in zip(*iterables):
        first = items[0]
        if any(item != first for item in items[1:]):
            return
        yield first


def lstrip(iterable: Iterable[_T], pred: Callable[[_T], Any]) -> Iterator[_T]:
    """Strip items from the beginning for which *pred* is true."""
    return dropwhile(pred, iterable)


def rstrip(iterable: Iterable[_T], pred: Callable[[_T], Any]) -> Iterator[_T]:
    """Strip items from the end for which *pred* is true."""
    pending: List[_T] = []
    for item in iterable:
        if pred(item):
            pending.append(item)
        else:
            yield from pending
            pending = []
            yield item


def strip(iterable: Iterable[_T], pred: Callable[[_T], Any]) -> Iterator[_T]:
    """Strip items from both ends for which *pred* is true."""
    return rstrip(lstrip(iterable, pred), pred)


def consecutive_groups(
    iterable: Iterable[_T], ordering: Optional[Callable[[_T], int]] = None
) -> Iterator[Iterator[_T]]:
    """Yield groups of consecutive items."""
    if ordering is None:
        ordering = lambda x: x  # type: ignore[assignment]
    for _, group in groupby(
        enumerate(iterable), lambda pair: ordering(pair[1]) - pair[0]
    ):
        yield (item for _, item in group)


def exactly_n(
    iterable: Iterable[_T], n: int, predicate: Callable[[_T], Any] = bool
) -> bool:
    """Return ``True`` if exactly *n* items satisfy *predicate*."""
    count = 0
    for item in iterable:
        if predicate(item):
            count += 1
            if count > n:
                return False
    return count == n


def nth_product(index: int, *args: Iterable[_T]) -> Tuple[_T, ...]:
    """Equivalent to ``list(product(*args))[index]``."""
    pools = [tuple(pool) for pool in args]
    total = math.prod(len(pool) for pool in pools)
    if index < 0:
        index += total
    if index < 0 or index >= total:
        raise IndexError('index out of range')
    result: List[_T] = []
    for pool in reversed(pools):
        if not pool:
            raise IndexError('index out of range')
        index, remainder = divmod(index, len(pool))
        result.append(pool[remainder])
    return tuple(reversed(result))


def nth_permutation(iterable: Iterable[_T], r: int, index: int) -> Tuple[_T, ...]:
    """Equivalent to ``list(permutations(iterable, r))[index]``."""
    pool = list(iterable)
    n = len(pool)
    if r < 0 or r > n:
        raise ValueError('r must be between 0 and the length of iterable')
    total = math.perm(n, r)
    if index < 0:
        index += total
    if index < 0 or index >= total:
        raise IndexError('index out of range')
    available = list(range(n))
    result = []
    for i in range(r):
        block = math.perm(n - i - 1, r - i - 1)
        choice, index = divmod(index, block)
        result.append(pool[available.pop(choice)])
    return tuple(result)


def nth_combination_with_replacement(
    iterable: Iterable[_T], r: int, index: int
) -> Tuple[_T, ...]:
    """Equivalent to ``list(combinations_with_replacement(iterable, r))[index]``."""
    pool = tuple(iterable)
    n = len(pool)
    if r < 0 or (r and n == 0):
        raise ValueError('r must be between 0 and the length of iterable')
    total = 1 if r == 0 else math.comb(n + r - 1, r)
    if index < 0:
        index += total
    if index < 0 or index >= total:
        raise IndexError('index out of range')
    result: List[_T] = []
    start = 0
    remaining = r
    while remaining:
        for i in range(start, n):
            block = math.comb((n - 1 - i) + (remaining - 1), remaining - 1)
            if index < block:
                result.append(pool[i])
                start = i
                remaining -= 1
                break
            index -= block
    return tuple(result)


def value_chain(*args: Any) -> Iterator[Any]:
    """Yield arguments, flattening iterable ones one level."""
    for value in args:
        yield from always_iterable(value)


def product_index(element: Iterable[_T], *args: Iterable[_T]) -> int:
    """Equivalent to ``list(product(*args)).index(element)``."""
    pools = [tuple(pool) for pool in args]
    values = tuple(element)
    if len(values) != len(pools):
        raise ValueError('element is not in the product')
    index = 0
    for pool, value in zip(pools, values):
        try:
            position = pool.index(value)
        except ValueError:
            raise ValueError('element is not in the product') from None
        index = index * len(pool) + position
    return index


def combination_index(element: Iterable[_T], iterable: Iterable[_T]) -> int:
    """Equivalent to ``list(combinations(iterable, r)).index(element)``."""
    pool = list(iterable)
    values = list(element)
    n = len(pool)
    r = len(values)
    if r > n:
        raise ValueError('element is not a combination of iterable')
    positions = []
    start = 0
    for value in values:
        for i in range(start, n):
            if pool[i] == value:
                positions.append(i)
                start = i + 1
                break
        else:
            raise ValueError('element is not a combination of iterable')
    index = 0
    previous = -1
    for depth, position in enumerate(positions):
        for candidate in range(previous + 1, position):
            index += math.comb(n - candidate - 1, r - depth - 1)
        previous = position
    return index


def combination_with_replacement_index(
    element: Iterable[_T], iterable: Iterable[_T]
) -> int:
    """Equivalent to ``list(combinations_with_replacement(iterable, r)).index(element)``."""
    pool = list(iterable)
    values = list(element)
    n = len(pool)
    r = len(values)
    if r and n == 0:
        raise ValueError('element is not a combination of iterable')
    positions = []
    start = 0
    for value in values:
        for i in range(start, n):
            if pool[i] == value:
                positions.append(i)
                start = i
                break
        else:
            raise ValueError('element is not a combination with replacement')
    transformed = [position + depth for depth, position in enumerate(positions)]
    return combination_index(transformed, range(n + r - 1))


def permutation_index(element: Iterable[_T], iterable: Iterable[_T]) -> int:
    """Equivalent to ``list(permutations(iterable, r)).index(element)``."""
    pool = list(iterable)
    values = list(element)
    n = len(pool)
    r = len(values)
    if r > n:
        raise ValueError('element is not a permutation of iterable')
    available = list(range(n))
    index = 0
    for depth, value in enumerate(values):
        try:
            local_position = next(
                i for i, position in enumerate(available) if pool[position] == value
            )
        except StopIteration:
            raise ValueError('element is not a permutation of iterable') from None
        block = math.perm(n - depth - 1, r - depth - 1)
        index += local_position * block
        available.pop(local_position)
    return index


def join_mappings(**field_to_map: Dict[Any, Any]) -> Dict[Any, Dict[str, Any]]:
    """Join mappings together using their common keys."""
    if not field_to_map:
        return {}
    first_map = next(iter(field_to_map.values()))
    result: Dict[Any, Dict[str, Any]] = {}
    for key in first_map:
        if all(key in mapping for mapping in field_to_map.values()):
            result[key] = {field: mapping[key] for field, mapping in field_to_map.items()}
    return result


def doublestarmap(func: Callable[..., _U], iterable: Iterable[Dict[str, Any]]) -> Iterator[_U]:
    """Apply *func* to each mapping by double-star unpacking."""
    return (func(**mapping) for mapping in iterable)


def argmin(iterable: Iterable[_T], *, key: Optional[Callable[[_T], Any]] = None) -> int:
    """Index of the first occurrence of a minimum value."""
    it = iter(iterable)
    try:
        best_item = next(it)
    except StopIteration:
        raise ValueError('argmin() arg is an empty sequence') from None
    keyfunc = (lambda x: x) if key is None else key
    best_key = keyfunc(best_item)
    best_index = 0
    for index, item in enumerate(it, 1):
        item_key = keyfunc(item)
        if item_key < best_key:
            best_item, best_key, best_index = item, item_key, index
    return best_index


def argmax(iterable: Iterable[_T], *, key: Optional[Callable[[_T], Any]] = None) -> int:
    """Index of the first occurrence of a maximum value."""
    it = iter(iterable)
    try:
        best_item = next(it)
    except StopIteration:
        raise ValueError('argmax() arg is an empty sequence') from None
    keyfunc = (lambda x: x) if key is None else key
    best_key = keyfunc(best_item)
    best_index = 0
    for index, item in enumerate(it, 1):
        item_key = keyfunc(item)
        if item_key > best_key:
            best_item, best_key, best_index = item, item_key, index
    return best_index


def extract(iterable: Iterable[_T], indices: Iterable[int]) -> Iterator[_T]:
    """Yield values at the specified indices."""
    index_list = list(indices)
    if any(index < 0 for index in index_list):
        raise ValueError('indices must be non-negative')
    if not index_list:
        return
    max_index = max(index_list)
    cache: Dict[int, _T] = {}
    it = iter(iterable)
    for i in range(max_index + 1):
        try:
            cache[i] = next(it)
        except StopIteration:
            break
    for index in index_list:
        try:
            yield cache[index]
        except KeyError:
            raise IndexError('index out of range') from None


# ---------------------------------------------------------------------------
# Selection and classification
# ---------------------------------------------------------------------------


def unique_to_each(*iterables: Iterable[_T]) -> List[List[_T]]:
    """Return the elements unique to each input iterable."""
    items = [list(iterable) for iterable in iterables]
    sets = [set(values) for values in items]
    result = []
    for i, values in enumerate(items):
        others = set()
        for j, s in enumerate(sets):
            if i != j:
                others |= s
        result.append([item for item in values if item not in others])
    return result


def first(iterable: Iterable[_T], default: Any = _marker) -> _T:
    """Return the first item of *iterable*."""
    try:
        return next(iter(iterable))
    except StopIteration:
        if default is _marker:
            raise ValueError('first() was called on an empty iterable, and no default value was provided.') from None
        return default


def last(iterable: Iterable[_T], default: Any = _marker) -> _T:
    """Return the last item of *iterable*."""
    it = iter(iterable)
    try:
        item = next(it)
    except StopIteration:
        if default is _marker:
            raise ValueError('last() was called on an empty iterable, and no default value was provided.') from None
        return default
    for item in it:
        pass
    return item


def nth_or_last(iterable: Iterable[_T], n: int, default: Any = _marker) -> _T:
    """Return the nth item, or the last if the iterable is short."""
    if n < 0:
        raise ValueError('n must be non-negative')
    it = iter(iterable)
    try:
        item = next(it)
    except StopIteration:
        if default is _marker:
            raise ValueError('nth_or_last() was called on an empty iterable, and no default value was provided.') from None
        return default
    for i, item in enumerate(it, 1):
        if i > n:
            break
    return item


def one(
    iterable: Iterable[_T],
    too_short: Optional[Any] = None,
    too_long: Optional[Any] = None,
) -> _T:
    """Return the only item in *iterable*."""
    it = iter(iterable)
    try:
        item = next(it)
    except StopIteration:
        if too_short is None:
            raise ValueError('too few items in iterable (expected 1)') from None
        if isinstance(too_short, BaseException):
            raise too_short
        if callable(too_short):
            raise too_short()
        raise too_short

    try:
        second = next(it)
    except StopIteration:
        return item

    if too_long is None:
        raise ValueError(
            f"Expected exactly one item in iterable, but got {item!r}, {second!r}, and perhaps more."
        )
    if isinstance(too_long, BaseException):
        raise too_long
    if callable(too_long):
        raise too_long()
    raise too_long


def strictly_n(
    iterable: Iterable[_T],
    n: int,
    too_short: Optional[Callable[[int], Any]] = None,
    too_long: Optional[Callable[[int], Any]] = None,
) -> Iterator[_T]:
    """Validate that *iterable* has exactly *n* items."""
    it = iter(iterable)
    items = take(n, it)
    if len(items) < n:
        if too_short is None:
            raise ValueError(f'too few items in iterable (got {len(items)})')
        too_short(len(items))
        return
    try:
        next(it)
    except StopIteration:
        yield from items
        return
    if too_long is None:
        raise ValueError(f'too many items in iterable (got at least {n + 1})')
    too_long(n + 1)
    yield from items


def minmax(
    iterable_or_value: Any,
    *others: Any,
    key: Optional[Callable[[Any], Any]] = None,
    default: Any = _marker,
) -> Any:
    """Return both the smallest and largest item."""
    if others:
        iterator = chain((iterable_or_value,), others)
    else:
        try:
            iterator = iter(iterable_or_value)
        except TypeError:
            iterator = iter((iterable_or_value,))
    it = iter(iterator)
    try:
        first_item = next(it)
    except StopIteration:
        if default is _marker:
            raise ValueError('minmax() arg is an empty sequence') from None
        return default
    keyfunc = (lambda x: x) if key is None else key
    min_item = max_item = first_item
    min_key = max_key = keyfunc(first_item)
    for item in it:
        k = keyfunc(item)
        if k < min_key:
            min_item, min_key = item, k
        if k > max_key:
            max_item, max_key = item, k
    return min_item, max_item


def is_sorted(
    iterable: Iterable[_T],
    key: Optional[Callable[[_T], Any]] = None,
    reverse: bool = False,
    strict: bool = False,
) -> bool:
    """Return ``True`` if items are in sorted order."""
    keyfunc = (lambda x: x) if key is None else key
    it = iter(iterable)
    try:
        previous = keyfunc(next(it))
    except StopIteration:
        return True
    for item in it:
        current = keyfunc(item)
        if reverse:
            if current > previous or (strict and current == previous):
                return False
        else:
            if current < previous or (strict and current == previous):
                return False
        previous = current
    return True


def iequals(*iterables: Iterable[_T]) -> bool:
    """Return ``True`` if all iterables contain the same items in order."""
    if not iterables:
        return True
    sentinel = object()
    for values in zip_longest(*iterables, fillvalue=sentinel):
        if any(value is sentinel for value in values):
            return False
        if any(value != values[0] for value in values[1:]):
            return False
    return True


def all_unique(iterable: Iterable[_T], key: Optional[Callable[[_T], Any]] = None) -> bool:
    """Return ``True`` if every element is unique."""
    seen_set = set()
    seen_list: List[Any] = []
    for item in iterable:
        k = item if key is None else key(item)
        try:
            if k in seen_set:
                return False
            seen_set.add(k)
        except TypeError:
            if any(k == value for value in seen_list) or any(k == value for value in seen_set):
                return False
            seen_list.append(k)
    return True


def duplicates_everseen(
    iterable: Iterable[_T], key: Optional[Callable[[_T], Any]] = None
) -> Iterator[_T]:
    """Yield duplicate elements after their first appearance."""
    seen_set = set()
    seen_list: List[Any] = []
    for item in iterable:
        k = item if key is None else key(item)
        try:
            if k in seen_set:
                yield item
            else:
                seen_set.add(k)
        except TypeError:
            if any(k == value for value in seen_list) or any(k == value for value in seen_set):
                yield item
            else:
                seen_list.append(k)


def duplicates_justseen(
    iterable: Iterable[_T], key: Optional[Callable[[_T], Any]] = None
) -> Iterator[_T]:
    """Yield serially duplicate elements after their first appearance."""
    keyfunc = (lambda x: x) if key is None else key
    it = iter(iterable)
    try:
        previous = next(it)
    except StopIteration:
        return
    for item in it:
        if keyfunc(item) == keyfunc(previous):
            yield item
        previous = item


def classify_unique(
    iterable: Iterable[_T], key: Optional[Callable[[_T], Any]] = None
) -> Iterator[Tuple[_T, bool, bool]]:
    """Classify each element by adjacent and global uniqueness."""
    keyfunc = (lambda x: x) if key is None else key
    seen_set = set()
    seen_list: List[Any] = []
    previous = _marker
    for item in iterable:
        k = keyfunc(item)
        is_new_in_window = previous is _marker or k != previous
        try:
            is_new_globally = k not in seen_set
            seen_set.add(k)
        except TypeError:
            is_new_globally = not any(k == value for value in seen_list)
            if is_new_globally:
                seen_list.append(k)
        previous = k
        yield item, is_new_in_window, is_new_globally


def unique_in_window(
    iterable: Iterable[_T], n: int, key: Optional[Callable[[_T], Any]] = None
) -> Iterator[_T]:
    """Yield items that have not been yielded in the last window."""
    if n < 1:
        raise ValueError('n must be at least one')
    keyfunc = (lambda x: x) if key is None else key
    if n == 1:
        yield from iterable
        return
    window: Deque[Any] = deque(maxlen=n)
    for item in iterable:
        k = keyfunc(item)
        if k not in window:
            window.append(k)
            yield item


def constrained_batches(
    iterable: Iterable[_T],
    max_size: int,
    max_count: Optional[int] = None,
    get_len: Callable[[_T], int] = len,
    strict: bool = False,
) -> Iterator[Tuple[_T, ...]]:
    """Yield batches whose combined size does not exceed *max_size*."""
    if max_size < 0:
        raise ValueError('max_size must be non-negative')
    if max_count is not None and max_count < 1:
        raise ValueError('max_count must be positive')
    batch: List[_T] = []
    size = 0
    total = 0
    for item in iterable:
        item_len = get_len(item)
        if strict and item_len > max_size:
            raise ValueError('item is larger than max_size')
        if batch and (
            size + item_len > max_size
            or (max_count is not None and len(batch) >= max_count)
        ):
            yield tuple(batch)
            batch = []
            size = 0
        batch.append(item)
        size += item_len
        total += 1
    if batch:
        yield tuple(batch)


# ---------------------------------------------------------------------------
# Combinatorics
# ---------------------------------------------------------------------------


def _full(items: List[_T], r: Optional[int] = None) -> Iterator[Tuple[_T, ...]]:
    """Yield distinct permutations (full-length helper)."""
    n = len(items)
    r = n if r is None else r
    if r < 0 or r > n:
        return
    if r == 0:
        yield ()
        return
    indices = list(range(n))

    def rec(remaining: List[int], prefix: List[_T]) -> Iterator[Tuple[_T, ...]]:
        if len(prefix) == r:
            yield tuple(prefix)
            return
        seen_values: List[_T] = []
        for pos, index in enumerate(remaining):
            value = items[index]
            if any(value == seen for seen in seen_values):
                continue
            seen_values.append(value)
            yield from rec(remaining[:pos] + remaining[pos + 1 :], prefix + [value])

    yield from rec(indices, [])


def _partial(items: List[_T], r: int) -> Iterator[Tuple[_T, ...]]:
    """Yield distinct partial permutations (helper)."""
    yield from _full(items, r)


def distinct_permutations(
    iterable: Iterable[_T], r: Optional[int] = None
) -> Iterator[Tuple[_T, ...]]:
    """Yield successive distinct permutations of *iterable*."""
    items = list(iterable)
    yield from _full(items, r)


def distinct_combinations(iterable: Iterable[_T], r: int) -> Iterator[Tuple[_T, ...]]:
    """Yield distinct combinations of *r* items from *iterable*."""
    items = list(iterable)
    n = len(items)
    if r < 0 or r > n:
        return
    if r == 0:
        yield ()
        return

    def rec(start: int, prefix: List[_T]) -> Iterator[Tuple[_T, ...]]:
        if len(prefix) == r:
            yield tuple(prefix)
            return
        previous = _marker
        for i in range(start, n):
            value = items[i]
            if previous is not _marker and value == previous:
                continue
            previous = value
            yield from rec(i + 1, prefix + [value])

    yield from rec(0, [])


def derangements(
    iterable: Iterable[_T], r: Optional[int] = None
) -> Iterator[Tuple[_T, ...]]:
    """Yield successive derangements of *iterable*."""
    items = list(iterable)
    n = len(items)
    r = n if r is None else r
    if r < 0 or r > n:
        return
    for indices in permutations(range(n), r):
        if all(index != position for position, index in enumerate(indices)):
            yield tuple(items[index] for index in indices)


def random_derangement(iterable: Iterable[_T]) -> Tuple[_T, ...]:
    """Return a random derangement of *iterable*."""
    items = list(iterable)
    n = len(items)
    if n == 0:
        return ()
    if n == 1:
        raise ValueError('A derangement requires at least two items')
    indices = list(range(n))
    while True:
        random.shuffle(indices)
        if all(index != position for position, index in enumerate(indices)):
            return tuple(items[index] for index in indices)


def circular_shifts(iterable: Iterable[_T], steps: int = 1) -> Iterator[Tuple[_T, ...]]:
    """Yield the circular shifts of *iterable*."""
    items = tuple(iterable)
    n = len(items)
    if n == 0:
        yield ()
        return
    if steps == 0:
        yield items
        return
    if steps > 0:
        for i in range(0, n, steps):
            yield items[i:] + items[:i]
    else:
        for i in range(0, -n, steps):
            yield items[i:] + items[:i]


def powerset_of_sets(
    iterable: Iterable[_T], *, baseset: Callable[[Iterable[_T]], Any] = set
) -> Iterator[Any]:
    """Yield all subsets of *iterable* as set instances."""
    items = list(dict.fromkeys(iterable))
    for r in range(len(items) + 1):
        for combo in combinations(items, r):
            yield baseset(combo)


def gray_product(*iterables: Iterable[_T]) -> Iterator[Tuple[_T, ...]]:
    """Like :func:`itertools.product`, but successive tuples differ by one item."""
    seqs = [tuple(iterable) for iterable in iterables]
    if not seqs:
        yield ()
        return
    if any(len(seq) < 2 for seq in seqs):
        raise ValueError('all iterables must contain at least two items')

    def gray(dimensions: List[Tuple[_T, ...]]) -> Iterator[Tuple[_T, ...]]:
        if not dimensions:
            yield ()
            return
        last = dimensions[-1]
        sub = list(gray(dimensions[:-1]))
        for value_index, value in enumerate(last):
            chunk = [suffix + (value,) for suffix in sub]
            if value_index % 2:
                chunk.reverse()
            yield from chunk

    yield from gray(seqs)


def partial_product(*iterables: Iterable[_T]) -> Iterator[Tuple[Any, ...]]:
    """Yield tuples, advancing one iterator at a time until exhausted."""
    its = [iter(iterable) for iterable in iterables]
    try:
        current = [next(it) for it in its]
    except StopIteration:
        return
    yield tuple(current)
    for i, it in enumerate(its):
        for item in it:
            current[i] = item
            yield tuple(current)


def takewhile_inclusive(
    predicate: Callable[[_T], Any], iterable: Iterable[_T]
) -> Iterator[_T]:
    """A variant of :func:`takewhile` that yields one extra element."""
    for item in iterable:
        yield item
        if not predicate(item):
            return


def outer_product(
    func: Callable[..., _U],
    xs: Iterable[_T],
    ys: Iterable[_T],
    *args: Any,
    **kwargs: Any,
) -> Iterator[Tuple[_U, ...]]:
    """Apply *func* to every pair of items from *xs* and *ys*."""
    ys = tuple(ys)
    return (
        tuple(func(x, y, *args, **kwargs) for y in ys)
        for x in xs
    )


def iter_suppress(
    iterable: Iterable[_T], *exceptions: type
) -> Iterator[_T]:
    """Yield items, suppressing selected exceptions raised by iteration."""
    it = iter(iterable)
    while True:
        try:
            yield next(it)
        except StopIteration:
            return
        except exceptions:
            return


def filter_map(
    func: Callable[[_T], Optional[_U]], iterable: Iterable[_T]
) -> Iterator[_U]:
    """Map *func* over *iterable*, yielding non-``None`` results."""
    for item in iterable:
        result = func(item)
        if result is not None:
            yield result


def filter_except(
    validator: Callable[[_T], Any],
    iterable: Iterable[_T],
    *exceptions: type,
) -> Iterator[_T]:
    """Yield items for which *validator* does not raise."""
    for item in iterable:
        try:
            validator(item)
        except exceptions:
            continue
        yield item


def map_except(
    function: Callable[[_T], _U],
    iterable: Iterable[_T],
    *exceptions: type,
) -> Iterator[_U]:
    """Map *function* over items, skipping selected exceptions."""
    for item in iterable:
        try:
            yield function(item)
        except exceptions:
            continue


def map_if(
    iterable: Iterable[_T],
    pred: Callable[[_T], Any],
    func: Callable[[_T], _U],
    func_else: Optional[Callable[[_T], _U]] = None,
) -> Iterator[_U]:
    """Map with two functions selected by *pred*."""
    if func_else is None:
        func_else = lambda x: x  # type: ignore[assignment,return-value]
    return (func(x) if pred(x) else func_else(x) for x in iterable)


def map_reduce(
    iterable: Iterable[_T],
    keyfunc: Callable[[_T], _U],
    valuefunc: Optional[Callable[[_T], _V]] = None,
    reducefunc: Optional[Callable[[Iterator[_V]], _W]] = None,
) -> Dict[_U, Any]:
    """Map items to categories and optionally reduce each category."""
    if valuefunc is None:
        valuefunc = lambda x: x  # type: ignore[assignment]
    grouped: Dict[_U, List[_V]] = defaultdict(list)
    for item in iterable:
        key = keyfunc(item)
        grouped[key].append(valuefunc(item))  # type: ignore[arg-type]
    if reducefunc is None:
        return defaultdict(None, grouped)
    return defaultdict(None, {key: reducefunc(iter(values)) for key, values in grouped.items()})


def rlocate(
    iterable: Iterable[_T],
    pred: Callable[..., Any] = bool,
    window_size: Optional[int] = None,
) -> Iterator[int]:
    """Yield indexes for matching items, from right to left."""
    seq = list(iterable)
    if window_size is None:
        for i in range(len(seq) - 1, -1, -1):
            if pred(seq[i]):
                yield i
    else:
        for i in range(len(seq) - window_size, -1, -1):
            if pred(*seq[i : i + window_size]):
                yield i


def locate(
    iterable: Iterable[_T],
    pred: Callable[..., Any] = bool,
    window_size: Optional[int] = None,
) -> Iterator[int]:
    """Yield indexes for matching items, from left to right."""
    it = iter(iterable)
    if window_size is None:
        for i, item in enumerate(it):
            if pred(item):
                yield i
        return
    window = deque(islice(it, window_size), maxlen=window_size)
    if len(window) != window_size:
        return
    index = 0
    while True:
        if pred(*window):
            yield index
        try:
            window.append(next(it))
        except StopIteration:
            return
        index += 1


def partitions(iterable: Iterable[_T]) -> Iterator[List[Tuple[_T, ...]]]:
    """Yield all possible order-preserving partitions of *iterable*."""
    items = tuple(iterable)
    n = len(items)
    if n == 0:
        yield []
        return
    for num_cuts in range(n):
        for cuts in combinations(range(1, n), num_cuts):
            boundaries = (0,) + cuts + (n,)
            yield [items[a:b] for a, b in zip(boundaries, boundaries[1:])]


def _set_partitions_helper(items: List[_T], k: int) -> Iterator[List[List[_T]]]:
    n = len(items)
    if k == 0:
        if n == 0:
            yield []
        return
    if k == 1:
        yield [items[:]]
        return
    if n < k:
        return
    if n == k:
        yield [[item] for item in items]
        return
    first = items[0]
    rest = items[1:]
    # Put the first item in its own block.
    for partition in _set_partitions_helper(rest, k - 1):
        yield [[first]] + partition
    # Add the first item to each block in a partition of the rest.
    for partition in _set_partitions_helper(rest, k):
        for i in range(len(partition)):
            yield partition[:i] + [[first] + partition[i]] + partition[i + 1 :]


def set_partitions(
    iterable: Iterable[_T],
    k: Optional[int] = None,
    min_size: Optional[int] = None,
    max_size: Optional[int] = None,
) -> Iterator[List[List[_T]]]:
    """Yield the set partitions of *iterable*."""
    items = list(iterable)
    n = len(items)
    if k is not None and k < 0:
        return
    if min_size is not None and min_size < 1:
        raise ValueError('min_size must be at least 1')
    if max_size is not None and max_size < 1:
        raise ValueError('max_size must be at least 1')
    if min_size is not None and max_size is not None and min_size > max_size:
        raise ValueError('min_size must not exceed max_size')

    ks = [k] if k is not None else range(0 if n == 0 else 1, n + 1)
    for block_count in ks:
        if block_count > n:
            continue
        for partition in _set_partitions_helper(items, block_count):
            if all(
                (min_size is None or len(block) >= min_size)
                and (max_size is None or len(block) <= max_size)
                for block in partition
            ):
                yield partition


# ---------------------------------------------------------------------------
# Numeric range and extended slicing
# ---------------------------------------------------------------------------


class numeric_range(Sequence[_T]):
    """An extension of :func:`range` for arbitrary orderable numeric types."""

    def __init__(self, *args: Any) -> None:
        if not 1 <= len(args) <= 3:
            raise TypeError(f'numeric_range expected 1 to 3 arguments, got {len(args)}')
        if len(args) == 1:
            self._start = args[0] - args[0]
            self._stop = args[0]
            self._step = self._start + 1
        elif len(args) == 2:
            self._start, self._stop = args
            self._step = (self._start - self._start) + 1
        else:
            self._start, self._stop, self._step = args
        zero = self._step - self._step
        if self._step == zero:
            raise ValueError('numeric_range() arg 3 must not be zero')

    def __len__(self) -> int:
        zero = self._step - self._step
        if self._step > zero:
            difference = self._stop - self._start
            if difference <= 0 * difference:
                return 0
            quotient, remainder = divmod(difference, self._step)
            return int(quotient + (1 if remainder else 0))
        difference = self._start - self._stop
        step = -self._step
        if difference <= 0 * difference:
            return 0
        quotient, remainder = divmod(difference, step)
        return int(quotient + (1 if remainder else 0))

    def __iter__(self) -> TypingIterator[_T]:
        zero = self._step - self._step
        value = self._start + zero
        if self._step > zero:
            while value < self._stop:
                yield value
                value += self._step
        else:
            while value > self._stop:
                yield value
                value += self._step

    def __reversed__(self) -> TypingIterator[_T]:
        if len(self) == 0:
            return iter(())
        last = self._start + self._step * (len(self) - 1)
        return numeric_range(last, self._start - self._step, -self._step).__iter__()

    def __bool__(self) -> bool:
        return len(self) > 0

    def __contains__(self, elem: object) -> bool:
        try:
            zero = self._step - self._step
            if self._step > zero:
                if not (self._start <= elem < self._stop):
                    return False
            else:
                if not (self._stop < elem <= self._start):
                    return False
            return (elem - self._start) % self._step == zero
        except (TypeError, ZeroDivisionError):
            return False

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, slice):
            start, stop, step = key.indices(len(self))
            return type(self)(
                self._start + self._step * start,
                self._start + self._step * stop,
                self._step * step,
            )
        if isinstance(key, int):
            length = len(self)
            original = key
            if key < 0:
                key += length
            if key < 0 or key >= length:
                raise IndexError('numeric_range object index out of range')
            return self._start + self._step * key
        raise TypeError('numeric_range indices must be integers or slices')

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, numeric_range):
            return NotImplemented
        if len(self) != len(other):
            return False
        if len(self) == 0:
            return True
        return self._start == other._start and self._step == other._step

    def __hash__(self) -> int:
        return hash((self._start, self._stop, self._step))

    def __reduce__(self) -> Tuple[Any, Tuple[Any, ...]]:
        return type(self), (self._start, self._stop, self._step)

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self._start!r}, {self._stop!r}, {self._step!r})'

    def count(self, value: _T) -> int:
        return int(value in self)

    def index(self, value: _T) -> int:
        if value not in self:
            raise ValueError(f'{value!r} is not in numeric_range')
        return int((value - self._start) // self._step)


def _islice_helper(it: Iterator[_T], s: slice) -> Iterator[_T]:
    """Normalize slice semantics for :class:`islice_extended`."""
    start, stop, step = s.start, s.stop, s.step
    if step is None:
        step = 1
    if step == 0:
        raise ValueError('Step for islice() must be a positive integer or None.')

    if step > 0 and (start is None or start >= 0) and (stop is None or stop >= 0):
        yield from islice(it, start, stop, step)
        return

    if step < 0 and start is not None and start >= 0 and stop is not None and stop >= 0:
        # Forward-only source, but a negative step over a positive range can
        # be served by buffering only through the requested start position.
        window = list(islice(it, start + 1))
        if len(window) <= start:
            # The source ended before the requested start.  Python's slice
            # rules clamp the start to the final available item.
            yield from window[s]
            return
        for index in range(start, stop, step):
            yield window[index]
        return


    # General negative-index slices need the tail (or the entire remaining
    # iterator).  Materialization is unavoidable without a sized source.
    remainder = list(it)
    yield from remainder[s]


class islice_extended(Generic[_T], Iterator[_T]):
    """An extension of :func:`itertools.islice` supporting negative indices."""

    def __init__(self, iterable: Iterable[_T], *args: Optional[int]) -> None:
        self._it = iter(iterable)
        if not args:
            self._iterator: Iterator[_T] = self._it
        else:
            if len(args) > 3:
                raise TypeError(f'islice expected at most 3 arguments, got {len(args)}')
            self._iterator = _islice_helper(self._it, slice(*args))

    def __iter__(self) -> 'islice_extended[_T]':
        return self

    def __next__(self) -> _T:
        return next(self._iterator)

    def __getitem__(self, index: slice) -> 'islice_extended[_T]':
        if not isinstance(index, slice):
            raise TypeError('islice_extended indices must be slices')
        return islice_extended(self, index.start, index.stop, index.step)


# ---------------------------------------------------------------------------
# Decorators and wrappers
# ---------------------------------------------------------------------------


def make_decorator(
    wrapping_func: Callable[..., Any], result_index: int = 0
) -> Callable[..., Any]:
    """Return a decorator version of *wrapping_func*."""
    def decorator(*decorator_args: Any, **decorator_kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def outer_wrapper(func: Callable[..., Any]) -> Callable[..., Any]:
            @wraps(func)
            def inner_wrapper(*args: Any, **kwargs: Any) -> Any:
                result = func(*args, **kwargs)
                call_args = list(decorator_args)
                call_args.insert(result_index, result)
                return wrapping_func(*call_args, **decorator_kwargs)

            return inner_wrapper

        return outer_wrapper

    return decorator


def consumer(func: _GenFn) -> _GenFn:
    """Prime a PEP-342-style consumer generator."""
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        gen = func(*args, **kwargs)
        next(gen)
        return gen

    return wrapper  # type: ignore[return-value]


def raise_(exception: type, *args: Any) -> None:
    """Raise ``exception(*args)``."""
    raise exception(*args)


# ---------------------------------------------------------------------------
# Miscellaneous stateful utilities
# ---------------------------------------------------------------------------


def spy(iterable: Iterable[_T], n: int = 1) -> Tuple[List[_T], Iterator[_T]]:
    """Return a preview list and an iterator over the original items."""
    copies = tee(iterable, 2)
    return take(n, copies[0]), copies[1]


def with_iter(context_manager: Any) -> Iterator[Any]:
    """Wrap an iterable in a ``with`` statement."""
    with context_manager as iterable:
        yield from iterable


def ilen(iterable: Iterable[_T]) -> int:
    """Return the number of items in *iterable*."""
    counter = count()
    deque(zip(iterable, counter), maxlen=0)
    return next(counter)


class run_length(Generic[_T]):
    """Run-length encoding and decoding."""

    @staticmethod
    def encode(iterable: Iterable[_T]) -> Iterator[Tuple[_T, int]]:
        for item, group in groupby(iterable):
            yield item, sum(1 for _ in group)

    @staticmethod
    def decode(iterable: Iterable[Tuple[_T, int]]) -> Iterator[_T]:
        return chain.from_iterable(starmap(repeat, iterable))


class time_limited(Generic[_T], Iterator[_T]):
    """Yield items from *iterable* until a time limit expires."""

    def __init__(self, limit_seconds: float, iterable: Iterable[_T]) -> None:
        self.limit_seconds = limit_seconds
        self._it = iter(iterable)
        self._start = time.monotonic()
        self.timed_out = False

    def __iter__(self) -> 'time_limited[_T]':
        return self

    def __next__(self) -> _T:
        if self.timed_out:
            raise StopIteration
        if self.limit_seconds <= 0:
            self.timed_out = True
            raise StopIteration
        if time.monotonic() - self._start > self.limit_seconds:
            self.timed_out = True
            raise StopIteration
        try:
            item = next(self._it)
        except StopIteration:
            raise
        if time.monotonic() - self._start > self.limit_seconds:
            self.timed_out = True
            raise StopIteration
        return item


class AbortThread(BaseException):
    """Signal that a background callback loop was aborted early."""


class callback_iter(Generic[_T], Iterator[_T]):
    """Convert a callback-taking function into an iterator."""

    def __init__(
        self,
        func: Callable[..., Any],
        callback_kwd: str = 'callback',
        wait_seconds: float = 0.1,
    ) -> None:
        self._func = func
        self._callback_kwd = callback_kwd
        self._wait_seconds = wait_seconds
        self._queue: Any = __import__('queue').Queue()
        self._sentinel = object()
        self._thread: Optional[threading.Thread] = None
        self._exception: Optional[BaseException] = None
        self._result: Any = _marker
        self._in_context = False
        self._aborted = False

    def __enter__(self) -> 'callback_iter[_T]':
        self._in_context = True
        self._thread = threading.Thread(target=self._runner, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> bool:
        self._in_context = False
        if self._thread is not None and self._thread.is_alive():
            self._aborted = True
            self._thread.join(self._wait_seconds)
        return False

    def _runner(self) -> None:
        def callback(*args: Any, **kwargs: Any) -> None:
            self._queue.put((args, kwargs))

        try:
            self._result = self._func(**{self._callback_kwd: callback})
        except BaseException as exc:  # noqa: BLE001 - re-raised to the caller
            self._exception = exc
        finally:
            self._queue.put(self._sentinel)

    def __iter__(self) -> 'callback_iter[_T]':
        return self

    def __next__(self) -> _T:
        if self._thread is None:
            self.__enter__()
        while True:
            if self._aborted and self._thread is not None and self._thread.is_alive():
                raise AbortThread()
            try:
                item = self._queue.get(timeout=self._wait_seconds)
            except Exception:
                if self._thread is not None and not self._thread.is_alive() and self._queue.empty():
                    raise StopIteration from None
                continue
            if item is self._sentinel:
                if self._exception is not None:
                    raise self._exception
                raise StopIteration
            return item  # type: ignore[return-value]

    @property
    def done(self) -> bool:
        return self._thread is not None and not self._thread.is_alive()

    @property
    def result(self) -> Any:
        if self._thread is not None and self._thread.is_alive():
            if self._in_context:
                raise RuntimeError('Function is still running')
            raise AbortThread()
        if self._exception is not None:
            raise self._exception
        if self._result is _marker:
            raise RuntimeError('Function has not completed')
        return self._result


class countable(Generic[_T], Iterator[_T]):
    """Wrap an iterable and count how many items have been consumed."""

    def __init__(self, iterable: Iterable[_T]) -> None:
        self._it = iter(iterable)
        self.items_seen = 0

    def __iter__(self) -> 'countable[_T]':
        return self

    def __next__(self) -> _T:
        item = next(self._it)
        self.items_seen += 1
        return item


# ---------------------------------------------------------------------------
# Sampling
# ---------------------------------------------------------------------------


def _sample_unweighted(
    iterator: Iterator[_T], k: int, strict: bool = False
) -> List[_T]:
    """Reservoir sampling helper (uniform, without replacement)."""
    if k < 0:
        raise ValueError('k must be non-negative')
    reservoir = list(islice(iterator, k))
    if strict and len(reservoir) < k:
        raise ValueError('Sample larger than population')
    for index, item in enumerate(iterator, start=k):
        j = random.randrange(index + 1)
        if j < k:
            reservoir[j] = item
    return reservoir


def _sample_weighted(
    iterator: Iterator[_T],
    k: int,
    weights: Any = None,
    strict: bool = False,
) -> List[_T]:
    """Weighted reservoir sampling helper."""
    if k < 0:
        raise ValueError('k must be non-negative')
    if k == 0:
        return []
    items = []
    keys = []
    weight_iter = None if callable(weights) or weights is None else iter(weights)
    for item in iterator:
        if callable(weights):
            weight = weights(item)
        elif weights is None:
            weight = 1
        else:
            try:
                weight = next(weight_iter)  # type: ignore[arg-type]
            except StopIteration:
                break
        if weight < 0:
            raise ValueError('weights must be non-negative')
        if weight == 0:
            continue
        item_key = random.random() ** (1.0 / weight)
        if len(items) < k:
            items.append(item)
            keys.append(item_key)
        elif item_key > min(keys):
            index = keys.index(min(keys))
            items[index] = item
            keys[index] = item_key
    if strict and len(items) < k:
        raise ValueError('Sample larger than population')
    return items


def _sample_counted(
    population: Iterable[_T],
    k: int,
    counts: Iterable[int],
    strict: bool = False,
) -> List[_T]:
    """Reservoir sample with per-item occurrence counts."""
    if k < 0:
        raise ValueError('k must be non-negative')
    reservoir: List[_T] = []
    seen = 0
    for item, count in zip(population, counts):
        if count < 0:
            raise ValueError('counts must be non-negative')
        for _ in range(count):
            seen += 1
            if len(reservoir) < k:
                reservoir.append(item)
            else:
                j = random.randrange(seen)
                if j < k:
                    reservoir[j] = item
    if strict and len(reservoir) < k:
        raise ValueError('Sample larger than population')
    return reservoir


def sample(iterable: Iterable[_T], k: int, *, strict: bool = False) -> List[_T]:
    """Return a random sample of *k* items from *iterable*."""
    return _sample_unweighted(iter(iterable), k, strict)


def weighted_sample(
    iterable: Iterable[_T],
    k: int,
    weights: Any = None,
    *,
    strict: bool = False,
) -> List[_T]:
    """Return a weighted random sample of *k* items."""
    return _sample_weighted(iter(iterable), k, weights, strict)


def counted_sample(
    iterable: Iterable[_T],
    k: int,
    counts: Iterable[int],
    *,
    strict: bool = False,
) -> List[_T]:
    """Return a sample honoring per-item occurrence counts."""
    return _sample_counted(iterable, k, counts, strict)


# ---------------------------------------------------------------------------
# Additional small helpers
# ---------------------------------------------------------------------------


def only(
    iterable: Iterable[_T], default: Any = _marker, too_long: Optional[Any] = None
) -> _T:
    """Return the only item in *iterable* or *default* if empty."""
    it = iter(iterable)
    try:
        item = next(it)
    except StopIteration:
        if default is _marker:
            raise ValueError('only() was called on an empty iterable')
        return default
    try:
        next(it)
    except StopIteration:
        return item
    if too_long is None:
        raise ValueError('Expected exactly one item in iterable')
    if isinstance(too_long, BaseException):
        raise too_long
    raise too_long()


def iterate(func: Callable[[_T], _T], start: _T) -> Iterator[_T]:
    """Yield ``start``, ``func(start)``, ``func(func(start))``, ..."""
    item = start
    while True:
        yield item
        item = func(item)


def is_sliceable(obj: Any) -> bool:
    """Return ``True`` if *obj* supports slicing."""
    return hasattr(type(obj), '__getitem__') and hasattr(obj, '__len__')


def _nth_prime_bounds_wrapper(n: int) -> Tuple[float, float]:
    return _nth_prime_bounds(n)


__version__ = '10.8.0'


__all__ = [
    # Lookahead
    'peekable',
    'seekable',
    'SequenceView',
    'spy',
    # Chunking
    'chunked',
    'ichunked',
    'chunked_even',
    'sliced',
    'divide',
    'distribute',
    'split_at',
    'split_before',
    'split_after',
    'split_into',
    'split_when',
    'bucket',
    'adjacent',
    'groupby_transform',
    # Windows
    'windowed',
    'windowed_complete',
    'stagger',
    'zip_offset',
    'unzip',
    'sort_together',
    'interleave',
    'interleave_longest',
    'interleave_evenly',
    'interleave_randomly',
    'zip_broadcast',
    # Generic transformations
    'always_iterable',
    'always_reversible',
    'collapse',
    'side_effect',
    'intersperse',
    'repeat_each',
    'repeat_last',
    'padded',
    'unique_to_each',
    'first',
    'last',
    'nth_or_last',
    'one',
    'only',
    'strictly_n',
    'minmax',
    'is_sorted',
    'iequals',
    'all_unique',
    'duplicates_everseen',
    'duplicates_justseen',
    'classify_unique',
    'unique_in_window',
    'constrained_batches',
    # Combinatorics
    'distinct_permutations',
    'distinct_combinations',
    'derangements',
    'random_derangement',
    'circular_shifts',
    'powerset_of_sets',
    'gray_product',
    'partial_product',
    'takewhile_inclusive',
    'outer_product',
    'partitions',
    'set_partitions',
    # Numeric and classes
    'numeric_range',
    'islice_extended',
    'run_length',
    'time_limited',
    'AbortThread',
    'callback_iter',
    'countable',
    'make_decorator',
    'consumer',
    'raise_',
    'with_iter',
    'ilen',
    # Filters/maps
    'filter_except',
    'map_except',
    'map_if',
    'map_reduce',
    'iter_suppress',
    'filter_map',
    # Sampling
    'sample',
    'weighted_sample',
    'counted_sample',
    '_sample_unweighted',
    '_sample_weighted',
    '_sample_counted',
    # Additional recipes
    'substrings',
    'substrings_indexes',
    'count_cycle',
    'mark_ends',
    'longest_common_prefix',
    'lstrip',
    'rstrip',
    'strip',
    'consecutive_groups',
    'exactly_n',
    'nth_product',
    'nth_permutation',
    'nth_combination_with_replacement',
    'value_chain',
    'product_index',
    'combination_index',
    'combination_with_replacement_index',
    'permutation_index',
    'join_mappings',
    'doublestarmap',
    'argmin',
    'argmax',
    'extract',
    # Helpers
    '_ichunk',
    '_islice_helper',
    'locate',
    'rlocate',
    'iterate',
    'is_sliceable',
    # Re-exported recipes
    'take',
    'tabulate',
    'tail',
    'consume',
    'nth',
    'all_equal',
    'quantify',
    'padnone',
    'pad_none',
    'ncycles',
    'dotproduct',
    'flatten',
    'repeatfunc',
    'pairwise',
    'triplewise',
    'grouper',
    'roundrobin',
    'partition',
    'powerset',
    'unique_everseen',
    'unique_justseen',
    'first_true',
    'random_product',
    'random_permutation',
    'random_combination',
    'random_combination_with_replacement',
    'nth_combination',
    'sliding_window',
    'subslices',
    'polynomial_from_roots',
    'iter_index',
    'sieve',
    'is_prime',
    'factor',
    'totient',
    'nth_prime',
    'loops',
    'multinomial',
    'running_median',
    'convolve',
    'before_and_after',
    'batched',
    '_batched',
    'dft',
    'idft',
    'polynomial_eval',
    'sum_of_squares',
    'polynomial_derivative',
    'reshape',
    'matmul',
    '_complex_sumprod',
    '_factor_pollard',
    '_factor_trial',
    '_shift_to_odd',
    '_strong_probable_prime',
    '_nth_prime_bounds',
    '_nth_prime_ub',
    '_is_scalar',
    '_flatten_tensor',
    '_sliding_window_islice',
    '_sliding_window_deque',
    '_primes_below_211',
    '_perfect_tests',
    '_private_randrange',
    '_SizedIterable',
    '_SizedReversible',
    '_SupportsSlicing',
    '_SupportsLessThan',
    '_SupportsLessThanT',
    '__version__',
]
