"""Align, combine and interleave multiple input streams."""
from collections import Counter, deque
from itertools import chain, islice, repeat, tee, zip_longest
from random import randrange

from ._common import _marker, strict_zip
from .lookahead import spy


def zip_offset(*iterables, offsets, longest=False, fillvalue=None):
    streams = []
    for source, offset in strict_zip(iterables, offsets):
        if offset < 0:
            streams.append(chain(repeat(fillvalue, -offset), source))
        else:
            streams.append(islice(source, offset, None))
    return zip_longest(*streams, fillvalue=fillvalue) if longest else zip(*streams)


def stagger(iterable, offsets=(-1, 0, 1), longest=False, fillvalue=None):
    offsets = tuple(offsets)
    return zip_offset(*tee(iterable, len(offsets)), offsets=offsets,
                      longest=longest, fillvalue=fillvalue)


def unzip(iterable):
    head, rows = spy(iterable)
    width = len(head[0]) if head else 0

    def column(i, stream):
        for row in stream:
            try:
                value = row[i]
            except IndexError:
                return
            yield value
    return tuple(column(i, stream) for i, stream in enumerate(tee(rows, width)))


def sort_together(iterables, key_list=(0,), key=None, reverse=False, strict=False):
    columns = strict_zip if strict else zip
    keys = tuple(key_list)

    def order(row):
        values = tuple(row[i] for i in keys)
        return values if key is None else key(*values)
    return list(zip(*sorted(columns(*iterables), key=order, reverse=reverse)))


def interleave(*iterables):
    return chain.from_iterable(zip(*iterables))


def roundrobin(*iterables):
    active = deque(map(iter, iterables))
    while active:
        stream = active.popleft()
        item = next(stream, _marker)
        if item is not _marker:
            yield item
            active.append(stream)


interleave_longest = roundrobin


def interleave_evenly(iterables, lengths=None):
    streams = list(iterables)
    sizes = list(map(len, streams)) if lengths is None else list(lengths)
    if len(streams) != len(sizes) or any(n < 0 for n in sizes):
        raise ValueError('expected one nonnegative length per iterable')
    order = sorted(range(len(sizes)), key=sizes.__getitem__, reverse=True)
    if not order or not sizes[order[0]]:
        return
    streams = list(map(iter, streams))
    width = sizes[order[0]]
    errors = [(width - 1) // 2] * len(streams)
    for _ in range(width):
        for i in order:
            errors[i] += sizes[i]
            if errors[i] >= width:
                errors[i] -= width
                yield next(streams[i])


def interleave_randomly(*iterables):
    streams = list(map(iter, iterables))
    while streams:
        i = randrange(len(streams))
        item = next(streams[i], _marker)
        if item is _marker:
            streams.pop(i)
        else:
            yield item


def unique_to_each(*iterables):
    groups = list(map(list, iterables))
    counts = Counter(item for group in groups for item in set(group))
    return [[item for item in group if counts[item] == 1] for group in groups]


def _is_scalar(value, stringlike=(str, bytes)):
    if stringlike is not None and isinstance(value, stringlike):
        return True
    try:
        iter(value)
    except TypeError:
        return True
    return False


def zip_broadcast(*objects, scalar_types=(str, bytes), strict=False):
    positions = [i for i, obj in enumerate(objects) if not _is_scalar(obj, scalar_types)]
    row = list(objects)
    if not positions:
        if objects:
            yield tuple(row)
        return
    zipper = strict_zip if strict else zip
    for items in zipper(*(objects[i] for i in positions)):
        for i, item in zip(positions, items):
            row[i] = item
        yield tuple(row)


def join_mappings(**field_to_map):
    result = {}
    for field, mapping in field_to_map.items():
        for key, value in mapping.items():
            result.setdefault(key, {})[field] = value
    return result
