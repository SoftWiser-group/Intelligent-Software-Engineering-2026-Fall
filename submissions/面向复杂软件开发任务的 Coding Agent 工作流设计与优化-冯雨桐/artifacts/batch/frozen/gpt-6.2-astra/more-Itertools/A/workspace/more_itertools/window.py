"""Overlapping windows, surrounding context and contiguous subsequences."""
from collections import deque
from itertools import chain, islice, repeat, tee
from math import gcd


def windowed(seq, n, fillvalue=None, step=1):
    """Yield stepped windows, padding a short first or final window."""
    if n < 0 or step < 1:
        raise ValueError('width must be nonnegative and step must be positive')
    if not n:
        yield ()
        return
    it = iter(seq)
    window = deque(islice(it, n), maxlen=n)
    if not window:
        return
    if len(window) < n:
        yield tuple(window) + (fillvalue,) * (n - len(window))
        return
    yield tuple(window)
    # Padding may finish a step only if that step reached new input.
    padding = min(step - 1, n - 1)
    for i, item in enumerate(chain(it, repeat(fillvalue, padding)), 1):
        window.append(item)
        if i % step == 0:
            yield tuple(window)


def _sliding_window_deque(iterable, n):
    if n < 1:
        raise ValueError('n must be positive')
    source = iter(iterable)
    window = deque(islice(source, n - 1), maxlen=n)
    for item in source:
        window.append(item)
        yield tuple(window)


def _sliding_window_islice(iterable, n):
    if n < 1:
        raise ValueError('n must be positive')
    return zip(*(islice(it, i, None) for i, it in enumerate(tee(iterable, n))))


def sliding_window(iterable, n):
    """Yield complete windows, moving one position at a time."""
    return _sliding_window_deque(iterable, n)


def pairwise(iterable):
    return sliding_window(iterable, 2)


def triplewise(iterable):
    return sliding_window(iterable, 3)


def adjacent(predicate, iterable, distance=1):
    if distance < 0:
        raise ValueError('distance must be nonnegative')
    # Advance the predicate stream only as far as the current right edge.
    checks, values = tee(iterable)
    flags = chain(map(bool, map(predicate, checks)), repeat(False, distance))
    last_match = -2 * distance - 1
    for right, matched in enumerate(flags):
        if matched:
            last_match = right
        if right >= distance:
            yield right - last_match <= 2 * distance, next(values)


def windowed_complete(iterable, n):
    data = tuple(iterable)
    if not 0 <= n <= len(data):
        raise ValueError('window width outside sequence')
    for i in range(len(data) - n + 1):
        yield data[:i], data[i:i+n], data[i+n:]


def substrings(iterable):
    data = []
    for item in iterable:
        data.append(item)
        yield (item,)
    for n in range(2, len(data) + 1):
        for i in range(len(data) - n + 1):
            yield tuple(data[i:i+n])


def substrings_indexes(seq, reverse=False):
    widths = range(1, len(seq) + 1)
    for n in reversed(widths) if reverse else widths:
        for i in range(len(seq) - n + 1):
            yield seq[i:i+n], i, i+n


def circular_shifts(iterable, steps=1):
    if not steps:
        raise ValueError('steps must be nonzero')
    ring = deque(iterable)
    if ring:
        for _ in range(len(ring) // gcd(len(ring), steps)):
            yield tuple(ring)
            ring.rotate(-steps)
