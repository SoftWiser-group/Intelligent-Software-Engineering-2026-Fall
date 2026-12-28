"""Split and group streams while retaining their input order."""
from collections import defaultdict, deque
from functools import partial
from itertools import count, groupby, islice, tee
from operator import itemgetter

from ._common import take


def chunked(iterable, n, strict=False):
    """Yield successive lists of up to n items. Strict chunks must be full."""
    chunks = iter(partial(take, n, iter(iterable)), [])
    if not strict:
        return chunks
    if n is None:
        raise ValueError('n must not be None when using strict mode.')

    def checked():
        for chunk in chunks:
            if len(chunk) != n:
                raise ValueError('iterable is not divisible by n.')
            yield chunk
    return checked()


def _ichunk(iterator, n):
    remaining = islice(iterator, n)
    cache = deque()

    def materialize(size=1):
        cache.extend(islice(remaining, size))
        return len(cache)

    def read():
        while cache or materialize():
            yield cache.popleft()
    return read(), materialize


def ichunked(iterable, n):
    """Yield chunk iterators. Only unread items in earlier chunks need caching."""
    source = iter(iterable)
    while True:
        chunk, materialize = _ichunk(source, n)
        if not materialize():
            return
        yield chunk
        materialize(None)


def sliced(seq, n, strict=False):
    """Yield successive slices, retaining the slice type of seq."""
    for start in count(0, n):
        part = seq[start:start + n]
        if not len(part):
            return
        if strict and len(part) != n:
            raise ValueError('seq is not divisible by n.')
        yield part


def split_at(iterable, pred, maxsplit=-1, keep_separator=False):
    group = []
    for item in iterable:
        if maxsplit and pred(item):
            yield group
            if keep_separator:
                yield [item]
            group = []
            maxsplit -= 1
        else:
            group.append(item)
    yield group


def split_before(iterable, pred, maxsplit=-1):
    group = []
    for item in iterable:
        if maxsplit and pred(item) and group:
            yield group
            group = []
            maxsplit -= 1
        group.append(item)
    if group:
        yield group


def split_after(iterable, pred, maxsplit=-1):
    group = []
    for item in iterable:
        group.append(item)
        if maxsplit and pred(item):
            yield group
            group = []
            maxsplit -= 1
    if group:
        yield group


def split_when(iterable, pred, maxsplit=-1):
    group = []
    for item in iterable:
        if group and maxsplit and pred(group[-1], item):
            yield group
            group = []
            maxsplit -= 1
        group.append(item)
    if group:
        yield group


def split_into(iterable, sizes):
    source = iter(iterable)
    for size in sizes:
        yield take(size, source)
        if size is None:
            return


def distribute(n, iterable):
    if n < 1:
        raise ValueError('n must be positive')
    return [islice(it, i, None, n) for i, it in enumerate(tee(iterable, n))]


def divide(n, iterable):
    if n < 1:
        raise ValueError('n must be positive')
    items = tuple(iterable)
    small, extra = divmod(len(items), n)
    parts = []
    start = 0
    for i in range(n):
        stop = start + small + (i < extra)
        parts.append(iter(items[start:stop]))
        start = stop
    return parts


def chunked_even(iterable, n):
    """Yield balanced chunks using at most O(n squared) lookahead."""
    if n < 1:
        raise ValueError('n must be positive')
    source = iter(iterable)
    # At this length even the least favorable remainder allows a full chunk.
    threshold = max(1, (n - 1) * (n - 1) + 1)
    buffer = deque(islice(source, threshold))
    while len(buffer) >= max(n, threshold):
        yield [buffer.popleft() for _ in range(n)]
        buffer.extend(islice(source, n))
    if buffer:
        yield from map(list, divide((len(buffer) + n - 1) // n, buffer))


def groupby_transform(iterable, keyfunc=None, valuefunc=None, reducefunc=None):
    for key, group in groupby(iterable, keyfunc):
        values = group if valuefunc is None else map(valuefunc, group)
        yield key, values if reducefunc is None else reducefunc(values)


def consecutive_groups(iterable, ordering=None):
    def offset(pair):
        index, value = pair
        return index - (value if ordering is None else ordering(value))
    for _, group in groupby(enumerate(iterable), offset):
        yield map(itemgetter(1), group)


class bucket:
    """Route a shared input into independently consumable, keyed streams."""
    def __init__(self, iterable, key, validator=None):
        self._source = iter(iterable)
        self._key = key
        self._valid = validator if validator is not None else lambda _: True
        self._groups = defaultdict(deque)

    def _keys(self):
        for item in self._source:
            key = self._key(item)
            if self._valid(key):
                self._groups[key].append(item)
                yield key

    def __iter__(self):
        for _ in self._keys():
            pass
        return iter(self._groups)

    def __contains__(self, value):
        if not self._valid(value):
            return False
        return bool(self._groups.get(value)) or any(key == value for key in self._keys())

    def __getitem__(self, value):
        while value in self:
            yield self._groups[value].popleft()


def constrained_batches(iterable, max_size, max_count=None, get_len=len, strict=True):
    if max_size < 1 or (max_count is not None and max_count < 1):
        raise ValueError('batch limits must be positive')
    group = []
    size = 0
    for item in iterable:
        weight = get_len(item)
        if strict and weight > max_size:
            raise ValueError('item exceeds maximum size')
        if group and (size + weight > max_size or len(group) == max_count):
            yield tuple(group)
            group = []
            size = 0
        group.append(item)
        size += weight
    if group:
        yield tuple(group)
