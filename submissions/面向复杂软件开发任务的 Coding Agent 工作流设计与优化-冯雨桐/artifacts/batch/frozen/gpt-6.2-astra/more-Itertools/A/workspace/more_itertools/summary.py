"""Aggregate and compare streams in input order."""
from collections import defaultdict
from itertools import groupby, islice, zip_longest
from operator import lt

from ._common import _marker, duplicates
from .window import pairwise


def ilen(iterable):
    return sum(1 for _ in iterable)


def minmax(iterable_or_value, *others, key=None, default=_marker):
    it = iter((iterable_or_value, *others) if others else iterable_or_value)
    low = high = next(it, _marker)
    if low is _marker:
        if default is _marker:
            raise ValueError('minmax() called on an empty iterable')
        return default
    low_key = high_key = low if key is None else key(low)
    for a in it:
        b = next(it, _marker)
        ka = a if key is None else key(a)
        if b is _marker:
            b, kb = a, ka
        else:
            kb = b if key is None else key(b)
            if kb < ka:
                a, b, ka, kb = b, a, kb, ka
        if ka < low_key:
            low, low_key = a, ka
        if high_key < kb:
            high, high_key = b, kb
    return low, high


def map_reduce(iterable, keyfunc, valuefunc=None, reducefunc=None):
    groups = defaultdict(list)
    for item in iterable:
        groups[keyfunc(item)].append(item if valuefunc is None else valuefunc(item))
    if reducefunc is not None:
        for key, group in groups.items():
            groups[key] = reducefunc(group)
    groups.default_factory = None
    return groups


def exactly_n(iterable, n, predicate=bool):
    return n >= 0 and ilen(islice(filter(predicate, iterable), n + 1)) == n


def all_equal(iterable, key=None):
    groups = groupby(iterable, key)
    next(groups, None)
    return next(groups, None) is None


def iequals(*iterables):
    return all(all_equal(row) for row in zip_longest(*iterables, fillvalue=_marker))


def longest_common_prefix(iterables):
    for row in zip(*iterables):
        if not all_equal(row):
            break
        yield row[0]


def is_sorted(iterable, key=None, reverse=False, strict=False):
    values = iterable if key is None else map(key, iterable)
    for left, right in pairwise(values):
        if reverse:
            left, right = right, left
        ordered = left < right if strict else not right < left
        if not ordered:
            return False
    return True


def all_unique(iterable, key=None):
    return all(fresh for _, _, fresh in duplicates(iterable, key))
