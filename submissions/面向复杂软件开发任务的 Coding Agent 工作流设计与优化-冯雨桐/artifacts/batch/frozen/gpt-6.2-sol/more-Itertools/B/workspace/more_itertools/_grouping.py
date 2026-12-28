"""Grouping, batching, and parallel iteration."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sized
from itertools import chain, groupby, islice, repeat, tee, zip_longest
from operator import index, itemgetter
from random import randrange
from typing import Any, Generic, Protocol, Reversible, TypeVar

__all__ = [
    'bucket', 'chunked_even', 'consecutive_groups', 'constrained_batches',
    'distribute', 'divide', 'groupby_transform', 'interleave', 'interleave_evenly',
    'interleave_longest', 'interleave_randomly', 'intersperse', 'join_mappings',
    'map_reduce', 'sort_together', 'stagger', 'unique_to_each', 'unzip',
    'zip_broadcast', 'zip_offset',
]

_T = TypeVar('_T')
_T_co = TypeVar('_T_co', covariant=True)
_K = TypeVar('_K', bound=Hashable)
_missing = object()


class _SizedIterable(Sized, Iterable[_T_co], Protocol):
    """An iterable with a known length."""


class _SizedReversible(Sized, Reversible[_T_co], Protocol):
    """A reversible iterable with a known length."""


def _zip_strict(*iterables: Iterable[Any]) -> Iterator[tuple[Any, ...]]:
    for row in zip_longest(*iterables, fillvalue=_missing):
        if any(item is _missing for item in row):
            raise ValueError('iterables have different lengths')
        yield row


class bucket(Iterable[_K], Generic[_T, _K]):
    """Route items by key into lazily consumed child iterators."""

    def __init__(self, iterable: Iterable[_T], key: Callable[[_T], _K],
                 validator: Callable[[_K], object] | None = None) -> None:
        self._source = iter(iterable)
        self._key = key
        self._validator = validator
        self._cache: dict[_K, deque[_T]] = {}

    def _valid(self, value: _K) -> bool:
        return self._validator is None or bool(self._validator(value))

    def __contains__(self, value: _K) -> bool:
        for item in self[value]:
            self._cache[value].appendleft(item)
            return True
        return False

    def __iter__(self) -> Iterator[_K]:
        for item in self._source:
            key = self._key(item)
            if self._valid(key):
                self._cache.setdefault(key, deque()).append(item)
        return iter(self._cache)

    def __getitem__(self, value: _K) -> Iterator[_T]:
        if not self._valid(value):
            return
        while True:
            cache = self._cache.get(value)
            if cache:
                yield cache.popleft()
                continue
            for item in self._source:
                key = self._key(item)
                if key == value:
                    self._cache.setdefault(key, deque())
                    yield item
                    break
                if self._valid(key):
                    self._cache.setdefault(key, deque()).append(item)
            else:
                return


def chunked_even(iterable: Iterable[_T], n: int) -> Iterator[list[_T]]:
    """Yield contiguous chunks with lengths differing by at most one."""
    n = index(n)
    if n < 1:
        raise ValueError('n must be positive')
    source = iter(iterable)
    if isinstance(iterable, Sized):
        length = len(iterable)
        count = (length + n - 1) // n
        if count:
            size, extras = divmod(length, count)
            for i in range(count):
                yield list(islice(source, size + (i < extras)))
        return

    pending: deque[_T] = deque()
    # Beyond this length, the first group must have n elements regardless
    # of how much more data arrives. Keep only the undecided suffix.
    threshold = n * (n - 1) + 1
    for item in source:
        pending.append(item)
        if len(pending) == threshold:
            yield [pending.popleft() for _ in range(n)]
    count = (len(pending) + n - 1) // n
    if count:
        size, extras = divmod(len(pending), count)
        for i in range(count):
            yield [pending.popleft() for _ in range(size + (i < extras))]


def constrained_batches(
    iterable: Iterable[_T], max_size: int, max_count: int | None = None,
    get_len: Callable[[_T], int] = len, strict: bool = True,
) -> Iterator[tuple[_T, ...]]:
    """Yield batches obeying size and optional item-count limits."""
    if max_size < 1 or (max_count is not None and max_count < 1):
        raise ValueError('batch limits must be positive')
    batch: list[_T] = []
    total = 0
    for item in iterable:
        size = get_len(item)
        if strict and size > max_size:
            raise ValueError('item exceeds max_size')
        if batch and (total + size > max_size or len(batch) == max_count):
            yield tuple(batch)
            batch.clear()
            total = 0
        if size > max_size:
            yield (item,)
        else:
            batch.append(item)
            total += size
    if batch:
        yield tuple(batch)


def distribute(n: int, iterable: Iterable[_T]) -> list[Iterator[_T]]:
    """Assign items in round-robin order to *n* lazy children."""
    if n < 1:
        raise ValueError('n must be positive')
    return [islice(source, i, None, n) for i, source in enumerate(tee(iterable, n))]


def divide(n: int, iterable: Iterable[_T]) -> list[Iterator[_T]]:
    """Divide the input into *n* contiguous, nearly equal groups."""
    if n < 1:
        raise ValueError('n must be positive')
    pool = tuple(iterable)
    size, extras = divmod(len(pool), n)
    result = []
    start = 0
    for i in range(n):
        stop = start + size + (i < extras)
        result.append(iter(pool[start:stop]))
        start = stop
    return result


def groupby_transform(iterable: Iterable[_T], keyfunc: Callable[[_T], Any] | None = None,
                      valuefunc: Callable[[_T], Any] | None = None,
                      reducefunc: Callable[[Iterator[Any]], Any] | None = None,
                      ) -> Iterator[tuple[Any, Any]]:
    """Group adjacent items by key and optionally map or reduce each group."""
    for key, group in groupby(iterable, keyfunc):
        values = group if valuefunc is None else map(valuefunc, group)
        yield key, values if reducefunc is None else reducefunc(values)


def consecutive_groups(iterable: Iterable[_T], ordering: Callable[[_T], Any] | None = None,
                       ) -> Iterator[Iterator[_T]]:
    """Yield shared-source iterators over consecutive runs."""
    for _, group in groupby(enumerate(iterable),
                            lambda pair: pair[0] - (pair[1] if ordering is None else ordering(pair[1]))):
        yield map(itemgetter(1), group)


def interleave(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Interleave items up to the shortest iterable."""
    return chain.from_iterable(zip(*iterables))


def interleave_longest(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Interleave items and skip exhausted inputs."""
    return (item for row in zip_longest(*iterables, fillvalue=_missing) for item in row
            if item is not _missing)


def interleave_randomly(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Randomly select a source at each step, preserving its item order."""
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


def interleave_evenly(iterables: Iterable[Iterable[_T]], lengths: Iterable[int] | None = None) -> Iterator[_T]:
    """Interleave known-length streams in proportion to their lengths."""
    iterables = list(iterables)
    if lengths is None:
        try:
            sizes = [len(it) for it in iterables]
        except TypeError:
            raise ValueError('lengths must be supplied for unsized iterables') from None
    else:
        sizes = list(map(index, lengths))
        if len(sizes) != len(iterables):
            raise ValueError('lengths must match iterables')
    if any(size < 0 for size in sizes):
        raise ValueError('lengths must not be negative')
    pairs = sorted(zip(sizes, iterables), key=itemgetter(0), reverse=True)
    if not pairs or not pairs[0][0]:
        return
    (width, longest), *rest = pairs
    others = [(size, iter(it)) for size, it in rest if size]
    errors = [(width - 1) // 2] * len(others)
    for item in islice(longest, width):
        yield item
        for i, (size, source) in enumerate(others):
            errors[i] += size
            if errors[i] >= width:
                errors[i] -= width
                try:
                    value = next(source)
                except StopIteration:
                    raise ValueError('input shorter than its specified length') from None
                yield value


def intersperse(e: Any, iterable: Iterable[_T], n: int = 1) -> Iterator[Any]:
    """Insert a separator between each group of *n* items."""
    if n < 1:
        raise ValueError('n must be positive')
    for i, item in enumerate(iterable):
        if i and i % n == 0:
            yield e
        yield item


def zip_offset(*iterables: Iterable[Any], offsets: Iterable[int], longest: bool = False,
               fillvalue: Any = None) -> Iterator[tuple[Any, ...]]:
    """Zip streams with leading padding or skipped items according to offsets."""
    offsets = tuple(offsets)
    if len(iterables) != len(offsets):
        raise ValueError('one offset is required per iterable')
    shifted = [chain(repeat(fillvalue, -i), it) if i < 0 else islice(it, i, None)
               for it, i in zip(iterables, offsets)]
    return zip_longest(*shifted, fillvalue=fillvalue) if longest else zip(*shifted)


def stagger(iterable: Iterable[_T], offsets: Iterable[int] = (-1, 0, 1),
            longest: bool = False, fillvalue: Any = None) -> Iterator[tuple[Any, ...]]:
    """Zip independent offsets into a single stream."""
    offsets = tuple(offsets)
    return zip_offset(*tee(iterable, len(offsets)), offsets=offsets,
                      longest=longest, fillvalue=fillvalue)


def unzip(iterable: Iterable[Iterable[_T]]) -> tuple[Iterator[_T], ...]:
    """Transpose rows into lazy columns, using the first row's width."""
    source = iter(iterable)
    for first in source:
        row = tuple(first)
        copies = tee(chain((row,), source), len(row))

        def column(i: int, rows: Iterable[Any]) -> Iterator[_T]:
            for values in rows:
                try:
                    yield values[i]
                except IndexError:
                    return

        return tuple(column(i, it) for i, it in enumerate(copies))
    return ()


def sort_together(iterables: Iterable[Iterable[Any]], key_list: Iterable[int] = (0,),
                  key: Callable[..., Any] | None = None, reverse: bool = False,
                  strict: bool = False) -> list[tuple[Any, ...]]:
    """Sort columns together using the designated columns as sort keys."""
    indices = tuple(key_list)
    rows = (_zip_strict if strict else zip)(*iterables)

    def sort_key(row: tuple[Any, ...]) -> Any:
        selected = tuple(row[i] for i in indices)
        return selected if key is None else key(*selected)

    return list(zip(*sorted(rows, key=sort_key, reverse=reverse)))


def unique_to_each(*iterables: Iterable[_T]) -> list[list[_T]]:
    """Return ordered items that occur in exactly one input iterable."""
    pools = list(map(list, iterables))
    counts: Counter[_T] = Counter()
    for pool in pools:
        counts.update(set(pool))
    return [[item for item in pool if counts[item] == 1] for pool in pools]


def zip_broadcast(*objects: Any, scalar_types: type | tuple[type, ...] | None = (str, bytes),
                  strict: bool = False) -> Iterator[tuple[Any, ...]]:
    """Zip iterable arguments, repeating scalar values in each output row."""
    columns = []
    for i, obj in enumerate(objects):
        if scalar_types is not None and isinstance(obj, scalar_types):
            continue
        try:
            source = iter(obj)
        except TypeError:
            continue
        columns.append((i, source))
    if not columns:
        if objects:
            yield objects
        return
    rows = (_zip_strict if strict else zip)(*(source for _, source in columns))
    row = list(objects)
    for values in rows:
        for (i, _), value in zip(columns, values):
            row[i] = value
        yield tuple(row)


def join_mappings(**field_to_map: Mapping[_K, Any]) -> dict[_K, dict[str, Any]]:
    """Join fields by key, retaining keys and fields that appear in any input."""
    result: dict[_K, dict[str, Any]] = {}
    for field, mapping in field_to_map.items():
        for key, value in mapping.items():
            result.setdefault(key, {})[field] = value
    return result


def map_reduce(iterable: Iterable[_T], keyfunc: Callable[[_T], _K],
               valuefunc: Callable[[_T], Any] | None = None,
               reducefunc: Callable[[list[Any]], Any] | None = None) -> defaultdict[_K, Any]:
    """Group items by key, optionally mapping values and reducing groups."""
    result: defaultdict[_K, Any] = defaultdict(list)
    for item in iterable:
        result[keyfunc(item)].append(item if valuefunc is None else valuefunc(item))
    if reducefunc is not None:
        for key, group in result.items():
            result[key] = reducefunc(group)
    result.default_factory = None
    return result
