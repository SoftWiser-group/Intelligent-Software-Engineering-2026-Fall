"""Counts, extrema, and reductions over iterables."""

from collections import defaultdict
from itertools import groupby, islice
from operator import itemgetter
from ._common import _marker


def ilen(iterable):
    return sum(1 for _ in iterable)


def exactly_n(iterable, n, predicate=bool):
    return ilen(islice(filter(predicate, iterable), n + 1)) == n


def quantify(iterable, pred=bool):
    return ilen(filter(pred, iterable))


def all_equal(iterable, key=None):
    groups = groupby(iterable, key)
    next(groups, None)
    return next(groups, None) is None


def minmax(iterable_or_value, *others, key=None, default=_marker):
    items = iter((iterable_or_value, *others) if others else iterable_or_value)
    def keyed(x):
        return (key(x) if key is not None else x), x
    try:
        low_key, low = high_key, high = keyed(next(items))
    except StopIteration:
        if default is _marker:
            raise ValueError('minmax requires a nonempty iterable') from None
        return default
    for a in items:
        ka, a = keyed(a)
        b = next(items, _marker)
        kb, b = (ka, a) if b is _marker else keyed(b)
        if kb < ka:
            ka, a, kb, b = kb, b, ka, a
        if ka < low_key:
            low_key, low = ka, a
        if high_key < kb:
            high_key, high = kb, b
    return low, high


def argmin(iterable, *, key=None):
    values = iterable if key is None else map(key, iterable)
    return min(enumerate(values), key=itemgetter(1))[0]


def argmax(iterable, *, key=None):
    values = iterable if key is None else map(key, iterable)
    return max(enumerate(values), key=itemgetter(1))[0]


def is_sorted(iterable, key=None, reverse=False, strict=False):
    values = iter(iterable if key is None else map(key, iterable))
    previous = next(values, _marker)
    for current in values:
        left, right = (current, previous) if reverse else (previous, current)
        if (not left < right) if strict else right < left:
            return False
        previous = current
    return True


def map_reduce(iterable, keyfunc, valuefunc=None, reducefunc=None):
    result = defaultdict(list)
    for item in iterable:
        result[keyfunc(item)].append(item if valuefunc is None else valuefunc(item))
    result.default_factory = None
    if reducefunc is not None:
        for key, values in result.items():
            result[key] = reducefunc(values)
    return result


def groupby_transform(iterable, keyfunc=None, valuefunc=None, reducefunc=None):
    for key, group in groupby(iterable, keyfunc):
        values = group if valuefunc is None else map(valuefunc, group)
        yield key, values if reducefunc is None else reducefunc(values)
