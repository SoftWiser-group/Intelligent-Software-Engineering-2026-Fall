"""Small iterator recipes built on the Python standard library."""

from collections import deque
from itertools import (chain, combinations, compress, count, islice, repeat,
                       starmap, tee, zip_longest)
from operator import index
import sys

from .selection import first_true, unique_everseen, unique_justseen
from .summary import all_equal, quantify
from .combination import _is_scalar, roundrobin
from .combinatorics import (nth_combination, powerset, random_combination,
                            random_combination_with_replacement, random_permutation,
                            random_product)
from .mathematics import (
    _complex_sumprod, _factor_pollard, _factor_trial, _nth_prime_bounds,
    _perfect_tests, _primes_below_211, _private_randrange,
    _running_median_minheap_and_maxheap, _running_median_minheap_only,
    _running_median_windowed, _shift_to_odd, _strong_probable_prime,
    convolve, dft, dotproduct, factor, idft, is_prime, matmul, multinomial,
    nth_prime, outer_product, polynomial_derivative, polynomial_eval,
    polynomial_from_roots, running_median, sieve, sum_of_squares, totient,
)

__all__ = '''take pairwise triplewise consume nth tabulate all_equal quantify
pad_none padnone ncycles dotproduct repeatfunc partition unique_justseen
iter_except random_product random_permutation random_combination
random_combination_with_replacement convolve before_and_after sliding_window
subslices polynomial_from_roots iter_index batched reshape matmul factor
polynomial_eval sum_of_squares polynomial_derivative totient is_prime loops
multinomial running_median sieve nth_prime grouper roundrobin powerset
unique_everseen first_true nth_combination dft idft outer_product'''.split()


def take(n, iterable):
    """Collect up to n items into a list. None collects the entire input."""
    return list(islice(iterable, n))


def pairwise(iterable):
    """Yield overlapping pairs from one pass through iterable."""
    source = iter(iterable)
    try:
        previous = next(source)
    except StopIteration:
        return
    for current in source:
        yield previous, current
        previous = current


def triplewise(iterable):
    """Yield overlapping triples, skipping any incomplete tail."""
    source = iter(iterable)
    try:
        first = next(source)
        second = next(source)
    except StopIteration:
        return
    for third in source:
        yield first, second, third
        first, second = second, third


def grouper(iterable, n, incomplete='fill', fillvalue=None):
    if n < 1:
        raise ValueError('n must be positive')
    sources = [iter(iterable)] * n
    if incomplete == 'fill':
        return zip_longest(*sources, fillvalue=fillvalue)
    if incomplete == 'ignore':
        return zip(*sources)
    if incomplete == 'strict':
        return _batched(sources[0], n, strict=True)
    raise ValueError('unknown incomplete group policy')


def _batched(iterable, n, *, strict=False):
    if n < 1:
        raise ValueError('n must be positive')
    source = iter(iterable)
    while batch := tuple(islice(source, n)):
        if strict and len(batch) != n:
            raise ValueError('incomplete batch')
        yield batch


if sys.version_info >= (3, 13):
    from itertools import batched
else:
    batched = _batched


def consume(iterator, n=None):
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def nth(iterable, n, default=None):
    return next(islice(iterable, n, None), default)


def tabulate(function, start=0):
    return map(function, count(start))


def pad_none(iterable):
    return chain(iterable, repeat(None))


padnone = pad_none


def ncycles(iterable, n):
    return chain.from_iterable(repeat(tuple(iterable), n))


def repeatfunc(func, times=None, *args):
    calls = repeat(args) if times is None else repeat(args, times)
    return starmap(func, calls)


def loops(n):
    return repeat(None, n)


def partition(pred, iterable):
    if pred is None:
        pred = bool
    pairs = ((bool(pred(x)), x) for x in iterable)
    left, right = tee(pairs)
    return (x for flag, x in left if not flag), (x for flag, x in right if flag)


def iter_except(func, exception, first=None):
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        return


def before_and_after(predicate, it):
    source = iter(it)
    boundary = []
    def prefix():
        for x in source:
            if not predicate(x):
                boundary.append(x)
                break
            yield x
    return prefix(), chain(boundary, source)


def _sliding_window_islice(iterable, n):
    return zip(*(islice(s, i, None) for i, s in enumerate(tee(iterable, n))))


def _sliding_window_deque(iterable, n):
    source = iter(iterable)
    window = deque(islice(source, n - 1), maxlen=n)
    for item in source:
        window.append(item)
        yield tuple(window)


def sliding_window(iterable, n):
    if n <= 0:
        raise ValueError('window size must be positive')
    if n <= 8:
        return _sliding_window_islice(iterable, n)
    return _sliding_window_deque(iterable, n)


def subslices(iterable):
    pool = list(iterable)
    for a, b in combinations(range(len(pool) + 1), 2):
        yield pool[a:b]


def iter_index(iterable, value, start=0, stop=None):
    if isinstance(iterable, (str, bytes, bytearray)):
        end = len(iterable) if stop is None else stop
        while True:
            pos = iterable.find(value, start, end)
            if pos == -1:
                break
            yield pos
            start = pos + 1
    else:
        for i, item in enumerate(islice(iterable, start, stop), start):
            if item is value or item == value:
                yield i


def _flatten_tensor(tensor):
    if _is_scalar(tensor):
        yield tensor
    else:
        for item in tensor:
            yield from _flatten_tensor(item)


def reshape(matrix, shape):
    if isinstance(shape, int):
        return batched(chain.from_iterable(matrix), shape)
    dimensions = tuple(map(index, shape))
    if not dimensions or any(d < 0 for d in dimensions):
        raise ValueError('expected a shape of nonnegative dimensions')
    if 0 in dimensions:
        return iter(())
    source = _flatten_tensor(matrix)
    for size in reversed(dimensions[1:]):
        source = batched(source, size)
    return islice(source, dimensions[0])

