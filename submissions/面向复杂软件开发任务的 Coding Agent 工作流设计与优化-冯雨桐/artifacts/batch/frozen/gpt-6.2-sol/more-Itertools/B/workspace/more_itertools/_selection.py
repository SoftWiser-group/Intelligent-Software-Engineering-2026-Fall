"""Selection, summaries, uniqueness, and sampling for iterator streams."""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Callable, Iterable, Iterator
from heapq import heappush, heapreplace
from itertools import chain, groupby, islice, repeat, zip_longest
from math import log, log1p
from operator import index, itemgetter
from random import random, randrange, sample as _random_sample, shuffle
from typing import Any, Protocol, TypeVar, Union, overload

__all__ = [
    'all_equal', 'all_unique', 'argmax', 'argmin', 'classify_unique',
    'duplicates_everseen', 'duplicates_justseen', 'exactly_n', 'extract', 'first',
    'first_true', 'iequals', 'ilen', 'is_sorted', 'last', 'locate', 'longest_common_prefix',
    'minmax', 'nth', 'nth_or_last', 'one', 'quantify', 'rlocate', 'sample',
    'strictly_n', 'unique_everseen', 'unique_in_window', 'unique_justseen',
]

_T = TypeVar('_T')
_U = TypeVar('_U')
_marker = object()
_Raisable = Union[type[BaseException], BaseException]


class _SupportsLessThan(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...


_SupportsLessThanT = TypeVar('_SupportsLessThanT', bound=_SupportsLessThan)


def _empty(default: Any, operation: str) -> Any:
    if default is _marker:
        raise ValueError(f'{operation}() received an empty iterable')
    return default


@overload
def first(iterable: Iterable[_T]) -> _T: ...


@overload
def first(iterable: Iterable[_T], default: _U) -> _T | _U: ...


def first(iterable: Iterable[_T], default: Any = _marker) -> Any:
    """Return the first item or the supplied default."""
    for item in iterable:
        return item
    return _empty(default, 'first')


@overload
def last(iterable: Iterable[_T]) -> _T: ...


@overload
def last(iterable: Iterable[_T], default: _U) -> _T | _U: ...


def last(iterable: Iterable[_T], default: Any = _marker) -> Any:
    """Return the last item or the supplied default."""
    try:
        source = reversed(iterable)
    except TypeError:
        return first(deque(iterable, maxlen=1), default)
    item = next(source, _marker)
    return _empty(default, 'last') if item is _marker else item


def nth(iterable: Iterable[_T], n: int, default: _U | None = None) -> _T | _U | None:
    """Return the zero-based *n*th item, or *default* when missing."""
    return next(islice(iterable, n, None), default)


def nth_or_last(iterable: Iterable[_T], n: int, default: Any = _marker) -> Any:
    """Return item *n*, the last available item, or the supplied default."""
    n = index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    return last(islice(iterable, n + 1), default)


def one(iterable: Iterable[_T], too_short: _Raisable | None = None,
        too_long: _Raisable | None = None) -> _T:
    """Return the sole item, checking up to two items for cardinality."""
    source = iter(iterable)
    try:
        item = next(source)
    except StopIteration:
        raise (too_short if too_short is not None else ValueError('too few items in iterable (expected 1)')) from None
    try:
        extra = next(source)
    except StopIteration:
        return item
    if too_long is not None:
        raise too_long
    raise ValueError(f'Expected exactly one item in iterable, but got {item!r}, {extra!r}, and perhaps more.')


def strictly_n(iterable: Iterable[_T], n: int, too_short: Callable[[int], object] | None = None,
               too_long: Callable[[int], object] | None = None) -> Iterator[_T]:
    """Yield up to *n* items and report a length mismatch during iteration."""
    n = index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    source = iter(iterable)
    for i in range(n):
        try:
            item = next(source)
        except StopIteration:
            if too_short is None:
                raise ValueError(f'too few items in iterable (got {i})') from None
            too_short(i)
            return
        yield item
    for _ in source:
        if too_long is None:
            raise ValueError(f'too many items in iterable (got at least {n + 1})')
        too_long(n + 1)
        return


def first_true(iterable: Iterable[_T], default: _U | None = None,
               pred: Callable[[_T], object] | None = None) -> _T | _U | None:
    """Return the first item accepted by the predicate, or the default."""
    return next(filter(pred, iterable), default)


def ilen(iterable: Iterable[object]) -> int:
    """Count items while consuming an iterable in constant space."""
    from itertools import count

    tally = count()
    deque(zip(iterable, tally), maxlen=0)
    return next(tally)


def quantify(iterable: Iterable[_T], pred: Callable[[_T], object] = bool) -> int:
    """Return the number of items accepted by *pred*."""
    return ilen(filter(pred, iterable))


def exactly_n(iterable: Iterable[_T], n: int, predicate: Callable[[_T], object] = bool) -> bool:
    """Test for exactly *n* predicate matches, stopping after any excess."""
    n = index(n)
    if n < 0:
        return False
    return ilen(islice(filter(predicate, iterable), n + 1)) == n


def argmin(iterable: Iterable[_T], *, key: Callable[[_T], Any] | None = None) -> int:
    """Return the first index at which the minimum occurs."""
    if key is None:
        return min(enumerate(iterable), key=itemgetter(1))[0]
    return min(enumerate(iterable), key=lambda p: key(p[1]))[0]


def argmax(iterable: Iterable[_T], *, key: Callable[[_T], Any] | None = None) -> int:
    """Return the first index at which the maximum occurs."""
    if key is None:
        return max(enumerate(iterable), key=itemgetter(1))[0]
    return max(enumerate(iterable), key=lambda p: key(p[1]))[0]


def minmax(iterable_or_value: Any, *others: _T, key: Callable[[Any], Any] | None = None,
           default: Any = _marker) -> Any:
    """Return the minimum and maximum using one pass and paired comparisons."""
    if others:
        if default is not _marker:
            raise TypeError('default is only valid with one iterable argument')
        source = iter((iterable_or_value, *others))
    else:
        source = iter(iterable_or_value)
    low = high = next(source, _marker)
    if low is _marker:
        return _empty(default, 'minmax')
    transform = (lambda item: item) if key is None else key
    lo_key = hi_key = transform(low)
    for a in source:
        a_key = transform(a)
        try:
            b = next(source)
        except StopIteration:
            if a_key < lo_key:
                low = a
            if hi_key < a_key:
                high = a
            break
        b_key = transform(b)
        if b_key < a_key:
            a, b = b, a
            a_key, b_key = b_key, a_key
        if a_key < lo_key:
            low, lo_key = a, a_key
        if hi_key < b_key:
            high, hi_key = b, b_key
    return low, high


def is_sorted(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None,
              reverse: bool = False, strict: bool = False) -> bool:
    """Check monotonic order and stop at the first violation."""
    from .recipes import pairwise

    transformed = iterable if key is None else map(key, iterable)
    for a, b in pairwise(transformed):
        if reverse:
            a, b = b, a
        if strict:
            if not a < b:
                return False
        elif b < a:
            return False
    return True


def all_equal(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None) -> bool:
    """Return whether all items have the same value or key."""
    return len(list(islice(groupby(iterable, key), 2))) < 2


def iequals(*iterables: Iterable[Any]) -> bool:
    """Compare iterable contents, stopping at the first unequal row."""
    for row in zip_longest(*iterables, fillvalue=_marker):
        if any(item is _marker for item in row) or not all_equal(row):
            return False
    return True


def longest_common_prefix(iterables: Iterable[Iterable[_T]]) -> Iterator[_T]:
    """Yield the shared initial items of all the given streams."""
    for row in zip(*iterables):
        if not all_equal(row):
            break
        yield row[0]


class _Seen:
    """Track hashable and unhashable keys while preserving cross-type equality."""

    def __init__(self) -> None:
        self._hashed: set[Any] = set()
        self._unhashed: list[Any] = []

    def add(self, value: Any) -> bool:
        """Return whether the key was new."""
        try:
            if value in self._hashed or value in self._unhashed:
                return False
            self._hashed.add(value)
        except TypeError:
            if value in self._unhashed or any(value is k or k == value for k in self._hashed):
                return False
            self._unhashed.append(value)
        return True


def all_unique(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None) -> bool:
    """Return false at the first repeated key."""
    seen = _Seen()
    return all(seen.add(item if key is None else key(item)) for item in iterable)


def unique_everseen(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None) -> Iterator[_T]:
    """Yield the first item for each distinct key in input order."""
    seen = _Seen()
    for item in iterable:
        if seen.add(item if key is None else key(item)):
            yield item


def duplicates_everseen(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None) -> Iterator[_T]:
    """Yield each item after its key has first appeared."""
    seen = _Seen()
    for item in iterable:
        if not seen.add(item if key is None else key(item)):
            yield item


def unique_justseen(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None) -> Iterator[_T]:
    """Yield the first item of each run of equal keys."""
    for _, group in groupby(iterable, key):
        yield next(group)


def duplicates_justseen(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None) -> Iterator[_T]:
    """Yield all but the first item of each run of equal keys."""
    for _, group in groupby(iterable, key):
        next(group)
        yield from group


def classify_unique(iterable: Iterable[_T], key: Callable[[_T], Any] | None = None) -> Iterator[tuple[_T, bool, bool]]:
    """Report whether each item's key is new in its run and in the stream."""
    seen = _Seen()
    for value, group in groupby(iterable, key):
        yield next(group), True, seen.add(value)
        for item in group:
            yield item, False, False


def unique_in_window(iterable: Iterable[_T], n: int, key: Callable[[_T], Any] | None = None) -> Iterator[_T]:
    """Yield items whose keys are unique in a window of the last *n* items."""
    if n < 1:
        raise ValueError('n must be positive')
    items: deque[Any] = deque()
    counts: Counter[Any] = Counter()
    for item in iterable:
        value = item if key is None else key(item)
        if len(items) == n:
            old = items.popleft()
            counts[old] -= 1
            if not counts[old]:
                del counts[old]
        items.append(value)
        counts[value] += 1
        if counts[value] == 1:
            yield item


def locate(iterable: Iterable[_T], pred: Callable[..., object] = bool,
           window_size: int | None = None) -> Iterator[int]:
    """Yield matching indices, with each predicate call receiving one window if specified."""
    if window_size is None:
        for i, item in enumerate(iterable):
            if pred(item):
                yield i
    else:
        if window_size < 1:
            raise ValueError('window_size must be positive')
        from .more import windowed

        for i, row in enumerate(windowed(iterable, window_size)):
            if pred(*row):
                yield i


def rlocate(iterable: Iterable[_T], pred: Callable[..., object] = bool,
            window_size: int | None = None) -> Iterator[int]:
    """Yield matching indices from right to left."""
    try:
        reverse = reversed(iterable)
        size = len(iterable)
    except TypeError:
        yield from reversed(list(locate(iterable, pred, window_size)))
        return
    if window_size is None:
        for i in locate(reverse, pred):
            yield size - i - 1
    elif size < window_size:
        yield from locate(iterable, pred, window_size)
    else:
        for i in locate(reverse, lambda *args: pred(*reversed(args)), window_size):
            yield size - i - window_size


def extract(iterable: Iterable[_T], indices: Iterable[int]) -> Iterator[_T]:
    """Lazily yield items in the order of the supplied nonnegative indices."""
    targets = list(map(index, indices))
    if any(i < 0 for i in targets):
        raise ValueError('indices must be nonnegative')
    remaining = Counter(targets)

    def read() -> Iterator[_T]:
        source = enumerate(iterable)
        cache: dict[int, _T] = {}
        for target in targets:
            if target not in cache:
                for i, item in source:
                    if i in remaining:
                        cache[i] = item
                    if i == target:
                        break
                else:
                    raise IndexError('index out of range')
            value = cache[target]
            remaining[target] -= 1
            if not remaining[target]:
                del remaining[target]
                del cache[target]
            yield value

    return read()


def _sample_unweighted(iterator: Iterator[_T], k: int, strict: bool) -> list[_T]:
    reservoir = list(islice(iterator, k))
    if len(reservoir) < k and strict:
        raise ValueError('sample larger than population')
    for i, item in enumerate(iterator, k + 1):
        j = randrange(i)
        if j < k:
            reservoir[j] = item
    shuffle(reservoir)
    return reservoir


def _sample_weighted(iterator: Iterator[_T], k: int, weights: Iterable[float], strict: bool) -> list[_T]:
    reservoir: list[tuple[float, int, _T]] = []
    for i, (item, weight) in enumerate(zip(iterator, weights)):
        if weight == 0:
            continue
        if not weight > 0:
            raise ValueError('weights must be nonnegative')
        # The logarithm of an exponential-race priority avoids dividing
        # by extremely small or large weights.
        draw = random()
        priority = log(weight) - log(-log1p(-draw)) if draw else float('inf')
        entry = (priority, i, item)
        if len(reservoir) < k:
            heappush(reservoir, entry)
        elif k and entry > reservoir[0]:
            heapreplace(reservoir, entry)
    if len(reservoir) < k and strict:
        raise ValueError('sample larger than population')
    return [item for _, _, item in sorted(reservoir, reverse=True)]


def _sample_counted(population: Iterable[_T], k: int, counts: Iterable[int], strict: bool) -> list[_T]:
    reservoir: list[_T] = []
    total = 0
    for item, count in zip(population, counts):
        count = index(count)
        if count < 0:
            raise ValueError('counts must be nonnegative')
        if not count:
            continue
        total += count
        if total <= k:
            reservoir.extend(repeat(item, count))
            continue
        # Hypergeometric draw for the number of entries from this run.
        fresh = 0
        available = count
        for remaining in range(total, total - k, -1):
            if randrange(remaining) < available:
                available -= 1
                fresh += 1
        reservoir = _random_sample(reservoir, k - fresh)
        reservoir.extend(repeat(item, fresh))
    if len(reservoir) < k and strict:
        raise ValueError('sample larger than population')
    shuffle(reservoir)
    return reservoir


def sample(iterable: Iterable[_T], k: int, weights: Iterable[float] | None = None, *,
           counts: Iterable[int] | None = None, strict: bool = False) -> list[_T]:
    """Sample without replacement using bounded reservoir storage."""
    k = index(k)
    if k < 0:
        raise ValueError('k must be nonnegative')
    if weights is not None and counts is not None:
        raise TypeError('weights and counts are mutually exclusive')
    if k == 0:
        return []
    if counts is not None:
        return _sample_counted(iterable, k, counts, strict)
    iterator = iter(iterable)
    if weights is not None:
        return _sample_weighted(iterator, k, weights, strict)
    return _sample_unweighted(iterator, k, strict)
