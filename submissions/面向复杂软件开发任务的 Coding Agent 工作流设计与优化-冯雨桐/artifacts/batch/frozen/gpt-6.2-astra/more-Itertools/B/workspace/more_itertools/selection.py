"""Extract items, indices, and ordered selections from streams."""

from collections import deque
from itertools import dropwhile, groupby, islice
from operator import itemgetter
from ._common import _marker


def first(iterable, default=_marker):
    it = iter(iterable)
    try:
        return next(it)
    except StopIteration:
        if default is _marker:
            raise ValueError('first() requires a nonempty iterable') from None
        return default


def last(iterable, default=_marker):
    try:
        return first(reversed(iterable), default)
    except TypeError:
        return first(deque(iterable, maxlen=1), default)


def nth_or_last(iterable, n, default=_marker):
    return last(islice(iterable, n + 1), default)


def one(iterable, too_short=None, too_long=None):
    source = iter(iterable)
    item = next(source, _marker)
    if item is _marker:
        raise too_short if too_short is not None else ValueError('too few items in iterable (expected 1)')
    other = next(source, _marker)
    if other is not _marker:
        raise too_long if too_long is not None else ValueError(f'Expected exactly one item, got {item!r}, {other!r}, and perhaps more.')
    return item


def strictly_n(iterable, n, too_short=None, too_long=None):
    source = iter(iterable)
    count = 0
    for item in islice(source, n):
        count += 1
        yield item
    if count < n:
        if too_short is None:
            raise ValueError(f'too few items in iterable (got {count})')
        too_short(count)
    elif next(source, _marker) is not _marker:
        if too_long is None:
            raise ValueError(f'too many items in iterable (got at least {n + 1})')
        too_long(n + 1)


def first_true(iterable, default=None, pred=None):
    return next(filter(pred, iterable), default)


def _novelty(iterable, key):
    seen, unhashable = set(), []
    for item in iterable:
        value = item if key is None else key(item)
        try:
            hash(value)
        except TypeError:
            fresh = (value not in unhashable and
                     not any(previous is value or previous == value for previous in seen))
            if fresh:
                unhashable.append(value)
        else:
            fresh = value not in seen and value not in unhashable
            if fresh:
                seen.add(value)
        yield item, value, fresh


def unique_everseen(iterable, key=None):
    return (item for item, _, fresh in _novelty(iterable, key) if fresh)


def duplicates_everseen(iterable, key=None):
    return (item for item, _, fresh in _novelty(iterable, key) if not fresh)


def all_unique(iterable, key=None):
    return all(fresh for _, _, fresh in _novelty(iterable, key))


def classify_unique(iterable, key=None):
    previous = _marker
    for item, value, fresh in _novelty(iterable, key):
        yield item, value != previous, fresh
        previous = value


def unique_justseen(iterable, key=None):
    return (next(group) for _, group in groupby(iterable, key))


def duplicates_justseen(iterable, key=None):
    for _, group in groupby(iterable, key):
        next(group)
        yield from group


def unique_in_window(iterable, n, key=None):
    if n <= 0:
        raise ValueError('window must be positive')
    history = deque(maxlen=n - 1)
    for item in iterable:
        value = item if key is None else key(item)
        if value not in history:
            yield item
        history.append(value)


def locate(iterable, pred=bool, window_size=None):
    if window_size is None:
        return (i for i, x in enumerate(iterable) if pred(x))
    if window_size < 1:
        raise ValueError('window_size must be positive')
    from .window import windowed
    return (i for i, row in enumerate(windowed(iterable, window_size, _marker)) if pred(*row))


def rlocate(iterable, pred=bool, window_size=None):
    if window_size is None:
        try:
            n, reverse = len(iterable), reversed(iterable)
        except TypeError:
            pass
        else:
            return (n - i - 1 for i, x in enumerate(reverse) if pred(x))
    return reversed(list(locate(iterable, pred, window_size)))


def extract(iterable, indices):
    indices = tuple(indices)
    if any(i < 0 for i in indices):
        raise ValueError('negative index')
    wanted = set(indices)

    def items():
        cache = {}
        source = enumerate(iterable)
        for index in indices:
            if index not in cache:
                for i, item in source:
                    if i in wanted:
                        cache[i] = item
                    if i == index:
                        break
                else:
                    raise IndexError('index beyond iterable')
            yield cache[index]

    return items()


def lstrip(iterable, pred):
    return dropwhile(pred, iterable)


def rstrip(iterable, pred):
    pending = []
    for item in iterable:
        if pred(item):
            pending.append(item)
        else:
            yield from pending
            pending.clear()
            yield item


def strip(iterable, pred):
    return rstrip(lstrip(iterable, pred), pred)


def filter_except(validator, iterable, *exceptions):
    for item in iterable:
        try:
            validator(item)
        except exceptions:
            continue
        yield item


def map_except(function, iterable, *exceptions):
    for item in iterable:
        try:
            result = function(item)
        except exceptions:
            continue
        yield result


def filter_map(func, iterable):
    return (value for value in map(func, iterable) if value is not None)


def takewhile_inclusive(predicate, iterable):
    for item in iterable:
        yield item
        if not predicate(item):
            break
