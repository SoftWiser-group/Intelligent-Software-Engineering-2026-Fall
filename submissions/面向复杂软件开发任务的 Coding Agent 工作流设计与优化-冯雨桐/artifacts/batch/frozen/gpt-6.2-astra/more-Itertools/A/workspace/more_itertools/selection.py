"""Select stream elements by position, predicate or sampling weight."""
from collections import deque
from heapq import heappush, heapreplace
from itertools import islice
from math import log1p
from operator import index as to_index, itemgetter
import random

from ._common import _marker
from .window import windowed


def first(iterable, default=_marker):
    item = next(iter(iterable), default)
    if item is _marker:
        raise ValueError('first() called on an empty iterable')
    return item


def last(iterable, default=_marker):
    try:
        return first(reversed(iterable), default)
    except TypeError:
        return first(deque(iterable, maxlen=1), default)


def nth_or_last(iterable, n, default=_marker):
    if n < 0:
        raise ValueError('n must be nonnegative')
    return last(islice(iterable, n + 1), default)


def one(iterable, too_short=None, too_long=None):
    it = iter(iterable)
    item = next(it, _marker)
    if item is _marker:
        raise too_short if too_short is not None else ValueError('too few items in iterable (expected 1)')
    other = next(it, _marker)
    if other is not _marker:
        if too_long is not None:
            raise too_long
        raise ValueError(f'Expected exactly one item in iterable, but got {item!r}, {other!r}, and perhaps more.')
    return item


def strictly_n(iterable, n, too_short=None, too_long=None):
    it = iter(iterable)
    for i in range(n):
        item = next(it, _marker)
        if item is _marker:
            if too_short is None:
                raise ValueError(f'too few items in iterable (got {i})')
            too_short(i)
            return
        yield item
    if next(it, _marker) is not _marker:
        if too_long is None:
            raise ValueError(f'too many items in iterable (got at least {n + 1})')
        too_long(n + 1)


def locate(iterable, pred=bool, window_size=None):
    if window_size is None:
        return (i for i, item in enumerate(iterable) if pred(item))
    if window_size < 1:
        raise ValueError('window_size must be positive')
    return (i for i, row in enumerate(windowed(iterable, window_size, _marker)) if pred(*row))


def rlocate(iterable, pred=bool, window_size=None):
    if window_size is None:
        try:
            rev = reversed(iterable)
            end = len(iterable) - 1
        except TypeError:
            pass
        else:
            return (end - i for i, item in enumerate(rev) if pred(item))
    return reversed(list(locate(iterable, pred, window_size)))


def argmin(iterable, *, key=None):
    values = iterable if key is None else map(key, iterable)
    return min(enumerate(values), key=itemgetter(1))[0]


def argmax(iterable, *, key=None):
    values = iterable if key is None else map(key, iterable)
    return max(enumerate(values), key=itemgetter(1))[0]


def extract(iterable, indices):
    indices = tuple(map(to_index, indices))
    wanted = set(indices)
    if any(i < 0 for i in wanted):
        raise ValueError('negative index')
    source = enumerate(iterable)
    saved = {}
    for i in indices:
        if i not in saved:
            for j, value in source:
                if j in wanted:
                    saved[j] = value
                if i == j:
                    break
            else:
                raise IndexError(i)
        yield saved[i]


def _sample_unweighted(iterator, k, strict):
    it = iter(iterator)
    result = list(islice(it, k))
    if strict and len(result) < k:
        raise ValueError('sample larger than population')
    if k:
        for i, item in enumerate(it, k + 1):
            j = random.randrange(i)
            if j < k:
                result[j] = item
    random.shuffle(result)
    return result


def _sample_weighted(iterator, k, weights, strict):
    reservoir = []
    if not k:
        return []
    for i, (value, weight) in enumerate(zip(iterator, weights)):
        if weight <= 0:
            raise ValueError('weights must be positive')
        entry = (log1p(-random.random()) / weight, i, value)
        if len(reservoir) < k:
            heappush(reservoir, entry)
        elif entry[0] > reservoir[0][0]:
            heapreplace(reservoir, entry)
    if strict and len(reservoir) < k:
        raise ValueError('sample larger than population')
    return [value for _, _, value in sorted(reservoir, reverse=True)]


def _sample_counted(population, k, counts, strict):
    # Merge each run into the reservoir. A uniform sample of positions in
    # the enlarged population determines how many old items survive. Their
    # identities can be sampled from the previous uniform reservoir.
    reservoir = []
    total = 0
    for value, count in zip(population, counts):
        count = to_index(count)
        if count < 0:
            raise ValueError('negative multiplicity')
        size = total + count
        if size <= k:
            reservoir.extend([value] * count)
        elif count:
            keep = sum(i < total for i in random.sample(range(size), k))
            reservoir = random.sample(reservoir, keep) + [value] * (k - keep)
        total = size
    if strict and k > total:
        raise ValueError('sample larger than population')
    random.shuffle(reservoir)
    return reservoir


def sample(iterable, k, weights=None, *, counts=None, strict=False):
    if k < 0 or (weights is not None and counts is not None):
        raise ValueError('invalid sampling parameters')
    if not k:
        return []
    if counts is not None:
        return _sample_counted(iterable, k, counts, strict)
    if weights is not None:
        return _sample_weighted(iterable, k, weights, strict)
    return _sample_unweighted(iterable, k, strict)
