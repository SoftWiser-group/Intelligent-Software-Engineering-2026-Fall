"""Combine multiple streams, align columns, or distribute their rows."""

import random
from collections import Counter, deque
from itertools import chain, islice, repeat, tee, zip_longest
from operator import itemgetter


def interleave(*iterables):
    return chain.from_iterable(zip(*iterables))


def roundrobin(*iterables):
    pending = deque(map(iter, iterables))
    while pending:
        source = pending.popleft()
        try:
            item = next(source)
        except StopIteration:
            continue
        yield item
        pending.append(source)


def interleave_longest(*iterables):
    """Visit each active stream once per round until all are exhausted."""
    return roundrobin(*iterables)


def interleave_randomly(*iterables):
    sources = list(map(iter, iterables))
    while sources:
        i = random.randrange(len(sources))
        try:
            yield next(sources[i])
        except StopIteration:
            sources.pop(i)


def interleave_evenly(iterables, lengths=None):
    sources = list(iterables)
    lengths = list(map(len, sources)) if lengths is None else list(lengths)
    if len(sources) != len(lengths) or any(n < 0 for n in lengths):
        raise ValueError('provide one nonnegative length per iterable')
    if not any(lengths):
        return
    order = sorted(range(len(sources)), key=lengths.__getitem__, reverse=True)
    streams = [iter(sources[i]) for i in order]
    sizes = [lengths[i] for i in order]
    period = sizes[0]
    errors = [period // 2] * len(streams)
    for _ in range(period):
        for i, stream in enumerate(streams):
            errors[i] -= sizes[i]
            if errors[i] < 0:
                try:
                    yield next(stream)
                except StopIteration:
                    raise ValueError('iterable shorter than declared length') from None
                errors[i] += period


def zip_offset(*iterables, offsets, longest=False, fillvalue=None):
    offsets = tuple(offsets)
    if len(offsets) != len(iterables):
        raise ValueError('one offset required per iterable')
    shifted = [chain(repeat(fillvalue, -n), source) if n < 0 else islice(source, n, None)
               for n, source in zip(offsets, iterables)]
    return zip_longest(*shifted, fillvalue=fillvalue) if longest else zip(*shifted)


def stagger(iterable, offsets=(-1, 0, 1), longest=False, fillvalue=None):
    offsets = tuple(offsets)
    return zip_offset(*tee(iterable, len(offsets)), offsets=offsets,
                      longest=longest, fillvalue=fillvalue)


def unzip(iterable):
    source = iter(iterable)
    try:
        first = next(source)
    except StopIteration:
        return ()
    rows = tee(chain((first,), source), len(first))
    def column(i, rows):
        for row in rows:
            if len(row) <= i:
                return
            yield row[i]
    return tuple(column(i, stream) for i, stream in enumerate(rows))


def _rows(iterables, strict):
    if not strict:
        yield from zip(*iterables)
        return
    missing = object()
    for row in zip_longest(*iterables, fillvalue=missing):
        if any(x is missing for x in row):
            raise ValueError('iterables have different lengths')
        yield row


def sort_together(iterables, key_list=(0,), key=None, reverse=False, strict=False):
    indices = tuple(key_list)
    def row_key(row):
        parts = tuple(row[i] for i in indices)
        return parts if key is None else key(*parts)
    return list(zip(*sorted(_rows(iterables, strict), key=row_key, reverse=reverse)))


def _is_scalar(value, stringlike=(str, bytes)):
    if stringlike is not None and isinstance(value, stringlike):
        return True
    try:
        iter(value)
    except TypeError:
        return True
    return False


def zip_broadcast(*objects, scalar_types=(str, bytes), strict=False):
    columns = [i for i, obj in enumerate(objects) if not _is_scalar(obj, scalar_types)]
    row = list(objects)
    if not columns:
        if row:
            yield tuple(row)
        return
    for values in _rows([objects[i] for i in columns], strict):
        for i, x in zip(columns, values):
            row[i] = x
        yield tuple(row)


def distribute(n, iterable):
    if n < 1:
        raise ValueError('n must be positive')
    return [islice(source, i, None, n) for i, source in enumerate(tee(iterable, n))]


def divide(n, iterable):
    if n < 1:
        raise ValueError('n must be positive')
    pool = tuple(iterable)
    width, extra = divmod(len(pool), n)
    start = 0
    result = []
    for i in range(n):
        end = start + width + (i < extra)
        result.append(iter(pool[start:end]))
        start = end
    return result


def unique_to_each(*iterables):
    pools = list(map(list, iterables))
    owners = Counter(x for pool in pools for x in set(pool))
    return [[x for x in pool if owners[x] == 1] for pool in pools]


def longest_common_prefix(iterables):
    for row in zip(*iterables):
        if any(x != row[0] for x in row[1:]):
            break
        yield row[0]


def iequals(*iterables):
    if len(iterables) < 2:
        return True
    marker = object()
    return all(all(x == row[0] for x in row[1:]) for row in
               zip_longest(*iterables, fillvalue=marker))


def join_mappings(**field_to_map):
    result = {}
    for name, mapping in field_to_map.items():
        for key, value in mapping.items():
            result.setdefault(key, {})[name] = value
    return result
