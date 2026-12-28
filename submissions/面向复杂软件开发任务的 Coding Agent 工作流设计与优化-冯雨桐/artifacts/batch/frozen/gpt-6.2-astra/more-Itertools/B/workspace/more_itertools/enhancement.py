"""Stream transformations, contextual annotations, and variable-size grouping."""

from collections import defaultdict, deque
from itertools import chain, count, groupby, islice, repeat, tee
from math import gcd
from operator import itemgetter
from .combination import _is_scalar, divide
from ._common import _marker
from .window import windowed


def padded(iterable, fillvalue=None, n=None, next_multiple=False):
    if n is None:
        yield from iterable
        yield from repeat(fillvalue)
        return
    if n < 1:
        raise ValueError('n must be positive')
    size = 0
    for size, item in enumerate(iterable, 1):
        yield item
    padding = -size % n if next_multiple and size else max(0, n - size)
    yield from repeat(fillvalue, padding)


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


def always_iterable(obj, base_type=(str, bytes)):
    if obj is None:
        return iter(())
    if _is_scalar(obj, base_type):
        return iter((obj,))
    return iter(obj)


def value_chain(*args):
    for obj in args:
        if _is_scalar(obj):
            yield obj
        else:
            yield from obj


def always_reversible(iterable):
    try:
        return reversed(iterable)
    except TypeError:
        return reversed(list(iterable))


def collapse(iterable, base_type=None, levels=None):
    stack = [iter((iterable,))]
    while stack:
        item = next(stack[-1], _marker)
        if item is _marker:
            stack.pop()
        elif ((levels is not None and len(stack) > levels + 1) or
              (base_type is not None and isinstance(item, base_type)) or _is_scalar(item)):
            yield item
        else:
            stack.append(iter(item))


def adjacent(predicate, iterable, distance=1):
    if distance < 0:
        raise ValueError('distance must be nonnegative')
    flags, values = tee(iterable)
    padded_flags = chain(repeat(False, distance), map(predicate, flags), repeat(False, distance))
    return zip(map(any, windowed(padded_flags, 2 * distance + 1)), values)


def mark_ends(iterable):
    source = iter(iterable)
    previous = next(source, _marker)
    if previous is _marker:
        return
    first = True
    for item in source:
        yield first, False, previous
        previous = item
        first = False
    yield first, True, previous


def count_cycle(iterable, n=None):
    if n is not None and n <= 0:
        return
    cache = []
    for item in iterable:
        yield 0, item
        cache.append(item)
    if cache:
        for i in (count(1) if n is None else range(1, n)):
            for item in cache:
                yield i, item


def map_if(iterable, pred, func, func_else=None):
    for item in iterable:
        if pred(item):
            yield func(item)
        else:
            yield item if func_else is None else func_else(item)


def doublestarmap(func, iterable):
    return (func(**row) for row in iterable)


def iter_suppress(iterable, *exceptions):
    try:
        yield from iterable
    except exceptions:
        return


def consecutive_groups(iterable, ordering=None):
    def difference(pair):
        i, value = pair
        return i - (value if ordering is None else ordering(value))
    for _, rows in groupby(enumerate(iterable), difference):
        yield map(itemgetter(1), rows)


def circular_shifts(iterable, steps=1):
    if steps == 0:
        raise ValueError('steps must be nonzero')
    items = deque(iterable)
    for _ in range(len(items) // gcd(len(items), steps)):
        yield tuple(items)
        items.rotate(-steps)


def windowed_complete(iterable, n):
    pool = tuple(iterable)
    if not 0 <= n <= len(pool):
        raise ValueError('n outside sequence length')
    for i in range(len(pool) - n + 1):
        yield pool[:i], pool[i:i+n], pool[i+n:]


def substrings_indexes(seq, reverse=False):
    n = len(seq)
    lengths = range(n, 0, -1) if reverse else range(1, n + 1)
    for width in lengths:
        for i in range(n - width + 1):
            yield seq[i:i+width], i, i + width


def substrings(iterable):
    pool = []
    for item in iterable:
        pool.append(item)
        yield (item,)
    for width in range(2, len(pool) + 1):
        for i in range(len(pool) - width + 1):
            yield tuple(pool[i:i+width])


def constrained_batches(iterable, max_size, max_count=None, get_len=len, strict=True):
    if max_size < 1 or (max_count is not None and max_count < 1):
        raise ValueError('batch limits must be positive')
    batch = []
    size = 0
    for item in iterable:
        length = get_len(item)
        if strict and length > max_size:
            raise ValueError('item exceeds max_size')
        if batch and (size + length > max_size or len(batch) == max_count):
            yield tuple(batch)
            size = 0
            batch = []
        batch.append(item)
        size += length
    if batch:
        yield tuple(batch)


def chunked_even(iterable, n):
    if n < 1:
        raise ValueError('n must be positive')
    # At n*(n-1) items any further full chunk is safe to emit.
    source = iter(iterable)
    pending = deque(islice(source, n * (n - 1)))
    while True:
        extra = list(islice(source, n))
        pending.extend(extra)
        if len(extra) < n:
            break
        yield [pending.popleft() for _ in range(n)]
    if pending:
        yield from map(list, divide((len(pending) + n - 1) // n, pending))


class bucket:
    """Demultiplex one source into lazily consumed keyed streams."""

    def __init__(self, iterable, key, validator=None):
        self._source = iter(iterable)
        self._key = key
        self._valid = validator if validator is not None else lambda k: True
        self._groups = defaultdict(deque)

    def _read(self):
        for item in self._source:
            key = self._key(item)
            if self._valid(key):
                self._groups[key].append(item)
                yield key

    def __iter__(self):
        for _ in self._read():
            pass
        return iter(self._groups)

    def __contains__(self, value):
        if not self._valid(value):
            return False
        return bool(self._groups.get(value)) or any(k == value for k in self._read())

    def __getitem__(self, value):
        while value in self:
            yield self._groups[value].popleft()
