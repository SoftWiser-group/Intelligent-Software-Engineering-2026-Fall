"""Transformations that compose with ordinary Python iterators."""
from collections import deque
from itertools import count, dropwhile, groupby, repeat

from ._common import _marker, duplicates
from .combination import _is_scalar


def always_iterable(obj, base_type=(str, bytes)):
    if obj is None:
        return iter(())
    return iter((obj,)) if _is_scalar(obj, base_type) else iter(obj)


def always_reversible(iterable):
    try:
        return reversed(iterable)
    except TypeError:
        return reversed(list(iterable))


def value_chain(*args):
    for item in args:
        if _is_scalar(item):
            yield item
        else:
            yield from item


def collapse(iterable, base_type=None, levels=None):
    stack = [iter((iterable,))]
    while stack:
        item = next(stack[-1], _marker)
        if item is _marker:
            stack.pop()
        elif ((levels is not None and len(stack) > levels + 1)
              or (base_type is not None and isinstance(item, base_type)) or _is_scalar(item)):
            yield item
        else:
            stack.append(iter(item))


def padded(iterable, fillvalue=None, n=None, next_multiple=False):
    if n is None:
        yield from iterable
        yield from repeat(fillvalue)
    elif n < 1:
        raise ValueError('n must be positive')
    else:
        size = 0
        for size, item in enumerate(iterable, 1):
            yield item
        extra = (-size) % n if next_multiple and size else max(0, n - size)
        yield from repeat(fillvalue, extra)


def repeat_each(iterable, n=2):
    for item in iterable:
        yield from repeat(item, n)


def repeat_last(iterable, default=None):
    item = default
    for item in iterable:
        yield item
    yield from repeat(item)


def intersperse(e, iterable, n=1):
    if n < 1:
        raise ValueError('n must be positive')
    for i, item in enumerate(iterable):
        if i and i % n == 0:
            yield e
        yield item


def count_cycle(iterable, n=None):
    if n is not None and n <= 0:
        return
    saved = []
    for item in iterable:
        saved.append(item)
        yield 0, item
    if saved:
        for i in count(1) if n is None else range(1, n):
            for item in saved:
                yield i, item


def mark_ends(iterable):
    source = iter(iterable)
    previous = next(source, _marker)
    if previous is _marker:
        return
    first = True
    for item in source:
        yield first, False, previous
        previous, first = item, False
    yield first, True, previous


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


class run_length:
    @staticmethod
    def encode(iterable):
        for key, group in groupby(iterable):
            yield key, sum(1 for _ in group)

    @staticmethod
    def decode(iterable):
        for key, size in iterable:
            yield from repeat(key, size)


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
            value = function(item)
        except exceptions:
            continue
        yield value


def map_if(iterable, pred, func, func_else=None):
    for item in iterable:
        if pred(item):
            yield func(item)
        else:
            yield item if func_else is None else func_else(item)


def filter_map(func, iterable):
    return (value for value in map(func, iterable) if value is not None)


def doublestarmap(func, iterable):
    return (func(**mapping) for mapping in iterable)


def takewhile_inclusive(predicate, iterable):
    for item in iterable:
        yield item
        if not predicate(item):
            return


def iter_suppress(iterable, *exceptions):
    try:
        yield from iterable
    except exceptions:
        return


def classify_unique(iterable, key=None):
    previous = _marker
    for item, value, fresh in duplicates(iterable, key):
        yield item, value != previous, fresh
        previous = value


def duplicates_everseen(iterable, key=None):
    return (item for item, _, fresh in duplicates(iterable, key) if not fresh)


def duplicates_justseen(iterable, key=None):
    for _, group in groupby(iterable, key):
        next(group)
        yield from group


def unique_in_window(iterable, n, key=None):
    if n < 1:
        raise ValueError('n must be positive')
    window = deque()
    counts = {}
    for item in iterable:
        value = key(item) if key is not None else item
        if len(window) == n:
            old = window.popleft()
            counts[old] -= 1
            if not counts[old]:
                del counts[old]
        window.append(value)
        counts[value] = counts.get(value, 0) + 1
        if counts[value] == 1:
            yield item
