"""Overlapping views of streams."""

from collections import deque
from itertools import chain, islice, repeat

from .recipes import pairwise, triplewise

__all__ = ['windowed', 'pairwise', 'triplewise']


def windowed(seq, n, fillvalue=None, step=1):
    """Yield width-n tuples every step items, padding a short final window."""
    if n < 0:
        raise ValueError('n must be nonnegative')
    if step < 1:
        raise ValueError('step must be positive')
    if n == 0:
        yield ()
        return
    source = iter(seq)
    window = deque(islice(source, n), maxlen=n)
    if not window:
        return
    if len(window) < n:
        window.extend(repeat(fillvalue, n - len(window)))
        yield tuple(window)
        return
    yield tuple(window)
    # Enough padding to finish a started step, never a whole extra window.
    tail = chain(source, repeat(fillvalue, min(n, step) - 1))
    for i, item in enumerate(tail, 1):
        window.append(item)
        if i % step == 0:
            yield tuple(window)
