"""Small iterator recipes, combinatorial selections and mathematical operations."""
import random
import sys
from collections import deque
from itertools import chain, count, groupby, islice, repeat, starmap, tee, zip_longest

from ._common import _marker, duplicates, strict_zip, take
from .combination import _is_scalar, roundrobin
from .combinatorics import nth_combination, powerset
from .mathematics import (
    _factor_pollard, _factor_trial, _perfect_tests, _primes_below_211,
    _private_randrange, _running_median_minheap_and_maxheap,
    _running_median_minheap_only, _running_median_windowed, _shift_to_odd,
    _strong_probable_prime, convolve, dotproduct, factor, is_prime, matmul,
    multinomial, polynomial_derivative, polynomial_eval, polynomial_from_roots,
    running_median, sieve, sum_of_squares, totient,
)
from .summary import all_equal
from .window import (
    _sliding_window_deque, _sliding_window_islice, pairwise, sliding_window,
    triplewise,
)


def consume(iterator, n=None):
    """Advance the iterator by n places or exhaust it."""
    deque(iterator if n is None else islice(iterator, n), maxlen=0)


def nth(iterable, n, default=None):
    return next(islice(iterable, n, None), default)


def flatten(list_of_lists):
    return chain.from_iterable(list_of_lists)


def tabulate(function, start=0):
    return map(function, count(start))


def quantify(iterable, pred=bool):
    return sum(1 for item in iterable if pred(item))


def pad_none(iterable):
    return chain(iterable, repeat(None))


padnone = pad_none


def ncycles(iterable, n):
    return flatten(repeat(tuple(iterable), n))


def repeatfunc(func, times=None, *args):
    return starmap(func, repeat(args) if times is None else repeat(args, times))


def grouper(iterable, n, incomplete='fill', fillvalue=None):
    if n < 1:
        raise ValueError('n must be positive')
    streams = [iter(iterable)] * n
    if incomplete == 'fill':
        return zip_longest(*streams, fillvalue=fillvalue)
    if incomplete == 'ignore':
        return zip(*streams)
    if incomplete == 'strict':
        return strict_zip(*streams)
    raise ValueError('unknown incomplete-group policy')


def partition(pred, iterable):
    classify = bool if pred is None else pred
    pairs = ((bool(classify(x)), x) for x in iterable)
    left, right = tee(pairs)
    return (x for flag, x in left if not flag), (x for flag, x in right if flag)


def unique_everseen(iterable, key=None):
    return (item for item, _, fresh in duplicates(iterable, key) if fresh)


def unique_justseen(iterable, key=None):
    return (next(group) for _, group in groupby(iterable, key))


def first_true(iterable, default=None, pred=None):
    return next(filter(pred, iterable), default)


def iter_except(func, exception, first=None):
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        return


def random_product(*args, repeat=1):
    return tuple(random.choice(pool) for pool in list(map(tuple, args)) * repeat)


def random_permutation(iterable, r=None):
    pool = tuple(iterable)
    return tuple(random.sample(pool, len(pool) if r is None else r))


def random_combination(iterable, r):
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(random.sample(range(len(pool)), r)))


def random_combination_with_replacement(iterable, r):
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(random.randrange(len(pool)) for _ in range(r)))


def before_and_after(predicate, it):
    source = iter(it)
    transition = []

    def prefix():
        for item in source:
            if not predicate(item):
                transition.append(item)
                break
            yield item
    return prefix(), chain(transition, source)


def subslices(iterable):
    data = list(iterable)
    for i in range(len(data)):
        for stop in range(i+1, len(data)+1):
            yield data[i:stop]


def iter_index(iterable, value, start=0, stop=None):
    if isinstance(iterable, (str, bytes, bytearray)):
        end = len(iterable) if stop is None else stop
        pos = start
        while pos <= len(iterable):
            pos = iterable.find(value, pos, end)
            if pos < 0:
                break
            yield pos
            pos += 1
    else:
        for i, item in enumerate(islice(iterable, start, stop), start):
            if item is value or item == value:
                yield i


def _batched(iterable, n, *, strict=False):
    if n < 1:
        raise ValueError('n must be positive')
    source = iter(iterable)
    while group := tuple(islice(source, n)):
        if strict and len(group) != n:
            raise ValueError('incomplete batch')
        yield group


if sys.version_info >= (3, 13):
    from itertools import batched
else:
    batched = _batched


def _flatten_tensor(tensor):
    """Use the first item at each level to distinguish arrays from scalars."""
    stream = iter(tensor)
    first = next(stream, _marker)
    if first is _marker:
        return
    items = chain((first,), stream)
    if _is_scalar(first):
        yield from items
    else:
        for part in items:
            yield from _flatten_tensor(part)


def reshape(matrix, shape):
    if isinstance(shape, int):
        return batched(flatten(matrix), shape)
    sizes = tuple(shape)
    if not sizes or min(sizes) < 1:
        raise ValueError('shape must contain positive dimensions')
    result = _flatten_tensor(matrix)
    for width in reversed(sizes[1:]):
        result = batched(result, width)
    return islice(result, sizes[0])


def loops(n):
    return repeat(None, n)


__all__ = '''take consume nth flatten tabulate quantify pad_none padnone ncycles
repeatfunc grouper partition unique_everseen unique_justseen first_true iter_except
random_product random_permutation random_combination random_combination_with_replacement
before_and_after subslices iter_index batched reshape loops roundrobin nth_combination
powerset convolve dotproduct factor is_prime matmul multinomial polynomial_derivative
polynomial_eval polynomial_from_roots running_median sieve sum_of_squares totient
all_equal pairwise sliding_window triplewise'''.split()
