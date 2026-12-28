"""Divide iterables into independent chunks, slices, and fields."""

from collections import deque
from functools import partial
from itertools import islice

from .recipes import take


def chunked(iterable, n, strict=False):
    """Yield lists of up to n items. Strict mode rejects a short final list."""
    if strict and n is None:
        raise ValueError('n must not be None when using strict mode.')
    chunks = iter(partial(take, n, iter(iterable)), [])
    if not strict:
        return chunks

    def checked():
        for chunk in chunks:
            if len(chunk) != n:
                raise ValueError('iterable is not divisible by n.')
            yield chunk

    return checked()


def sliced(seq, n, strict=False):
    """Yield successive seq slices, preserving the sequence's slice type."""
    if n < 0:
        raise ValueError('n must be nonnegative')
    start = 0
    while True:
        part = seq[start:start + n]
        if not len(part):
            return
        if strict and len(part) != n:
            raise ValueError('iterable is not divisible by n.')
        yield part
        start += n


def _ichunk(iterator, n):
    remaining = islice(iterator, n)
    cache = deque()

    def materialize_next(count=1):
        cache.extend(islice(remaining, count))
        return len(cache)

    def items():
        # The parent may fill the cache while this generator is suspended.
        while True:
            if cache:
                yield cache.popleft()
            else:
                try:
                    item = next(remaining)
                except StopIteration:
                    return
                yield item
    return items(), materialize_next


def ichunked(iterable, n):
    """Yield child iterators. Advancing the parent buffers unread child items."""
    source = iter(iterable)
    while True:
        child, load = _ichunk(source, n)
        if not load():
            return
        yield child
        load(None)


def split_at(iterable, pred, maxsplit=-1, keep_separator=False):
    """Yield list fields, including empty ones on either side of a delimiter."""
    field = []
    for item in iterable:
        if maxsplit and pred(item):
            yield field
            if keep_separator:
                yield [item]
            field = []
            maxsplit -= 1
        else:
            field.append(item)
    yield field


def split_before(iterable, pred, maxsplit=-1):
    """Start a new list at each matching item after the first."""
    field = []
    for item in iterable:
        if maxsplit and pred(item) and field:
            yield field
            field = []
            maxsplit -= 1
        field.append(item)
    if field or maxsplit == 0:
        yield field


def split_after(iterable, pred, maxsplit=-1):
    """Close the current list after each matching item."""
    field = []
    for item in iterable:
        field.append(item)
        if maxsplit and pred(item):
            yield field
            field = []
            maxsplit -= 1
    if field:
        yield field


def split_when(iterable, pred, maxsplit=-1):
    """Split between adjacent items for which pred(left, right) is true."""
    field = []
    for item in iterable:
        if maxsplit and field and pred(field[-1], item):
            yield field
            field = []
            maxsplit -= 1
        field.append(item)
    if field or maxsplit == 0:
        yield field


def split_into(iterable, sizes):
    """Yield one list per size. None collects the remaining input and stops."""
    source = iter(iterable)
    for size in sizes:
        yield take(size, source)
        if size is None:
            return
