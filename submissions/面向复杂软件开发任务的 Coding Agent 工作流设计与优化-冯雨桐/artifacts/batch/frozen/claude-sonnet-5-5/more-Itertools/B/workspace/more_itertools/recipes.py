"""Itertools recipes and numeric helpers."""

import math
import operator
from bisect import insort
from collections import deque
from collections.abc import Sequence
from functools import lru_cache, reduce
from itertools import (
    chain, combinations, compress, count, cycle, groupby, islice, repeat,
    starmap, takewhile, tee, zip_longest,
)
from itertools import filterfalse

__all__ = [
    'all_equal', 'before_and_after', 'consume', 'convolve', 'dotproduct',
    'factor', 'first_true', 'flatten', 'grouper', 'is_prime', 'iter_except',
    'iter_index', 'loops', 'matmul', 'multinomial', 'ncycles', 'nth',
    'nth_prime', 'pad_none', 'padnone', 'pairwise', 'partition',
    'polynomial_derivative', 'polynomial_eval', 'polynomial_from_roots',
    'powerset', 'quantify', 'reshape', 'repeatfunc', 'roundrobin',
    'running_median', 'sieve', 'sliding_window', 'subslices',
    'sum_of_squares', 'tabulate', 'tail', 'take', 'totient', 'transpose',
    'triplewise', 'unique_everseen', 'unique_justseen',
]

_marker = object()

try:
    from itertools import batched as _batched
except ImportError:  # Python < 3.12

    def _batched(iterable, n, *, strict=False):
        if n < 1:
            raise ValueError('n must be at least one')
        it = iter(iterable)
        while batch := tuple(islice(it, n)):
            if strict and len(batch) != n:
                raise ValueError('batched(): incomplete batch')
            yield batch


if hasattr(math, 'sumprod'):
    _sumprod = math.sumprod
else:

    def _sumprod(p, q):
        return sum(map(operator.mul, p, q))


def take(n, iterable):
    """Return first *n* items of *iterable* as a list.

    >>> take(3, range(10))
    [0, 1, 2]
    """
    return list(islice(iterable, n))


def tabulate(function, start=0):
    """Yield ``function(start)``, ``function(start + 1)``, ...

    >>> take(4, tabulate(lambda x: x ** 2, -3))
    [9, 4, 1, 0]
    """
    return map(function, count(start))


def tail(n, iterable):
    """Return an iterator over the last *n* items.

    >>> list(tail(3, 'ABCDEFG'))
    ['E', 'F', 'G']
    """
    try:
        size = len(iterable)
    except TypeError:
        return iter(deque(iterable, maxlen=n))
    return islice(iterable, max(0, size - n), None)


def consume(iterator, n=None):
    """Advance *iterator* by *n* items, or exhaust it if *n* is None."""
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def nth(iterable, n, default=None):
    """Return the item at index *n*, or *default*.

    >>> nth('abc', 1)
    'b'
    """
    return next(islice(iterable, n, None), default)


def all_equal(iterable, key=None):
    """Return True if all elements are equal.

    >>> all_equal('aaaa'), all_equal('aaab')
    (True, False)
    >>> all_equal('AaaA', key=str.casefold)
    True
    """
    iterator = groupby(iterable, key)
    for first in iterator:
        for second in iterator:
            return False
        return True
    return True


def quantify(iterable, pred=bool):
    """Count how many times *pred* is true.

    >>> quantify([True, False, True])
    2
    """
    return sum(map(pred, iterable))


def pad_none(iterable):
    """Yield items, then ``None`` forever.

    >>> take(5, pad_none(range(3)))
    [0, 1, 2, None, None]
    """
    return chain(iterable, repeat(None))


padnone = pad_none


def ncycles(iterable, n):
    """Return the items *n* times.

    >>> list(ncycles(["a", "b"], 3))
    ['a', 'b', 'a', 'b', 'a', 'b']
    """
    return chain.from_iterable(repeat(tuple(iterable), n))


def dotproduct(vec1, vec2):
    """Return the dot product.

    >>> dotproduct([10, 15, 12], [0.65, 0.80, 1.25])
    33.5
    """
    return _sumprod(vec1, vec2)


def flatten(listOfLists):
    """Flatten one level of nesting.

    >>> list(flatten([[1, 2], [3]]))
    [1, 2, 3]
    """
    return chain.from_iterable(listOfLists)


def repeatfunc(func, times=None, *args):
    """Call *func* with *args* repeatedly.

    >>> from operator import add
    >>> list(repeatfunc(add, 4, 3, 5))
    [8, 8, 8, 8]
    """
    if times is None:
        return starmap(func, repeat(args))
    return starmap(func, repeat(args, times))


if hasattr(__import__('itertools'), 'pairwise'):
    from itertools import pairwise
else:

    def pairwise(iterable):
        """Return overlapping pairs.

        >>> list(pairwise('ABCD'))
        [('A', 'B'), ('B', 'C'), ('C', 'D')]
        """
        a, b = tee(iterable)
        next(b, None)
        return zip(a, b)


def grouper(iterable, n, incomplete='fill', fillvalue=None):
    """Group items into fixed-length groups of *n*.

    >>> list(grouper('ABCDEF', 3))
    [('A', 'B', 'C'), ('D', 'E', 'F')]
    >>> list(grouper('ABCDEFG', 3, incomplete='fill', fillvalue='x'))
    [('A', 'B', 'C'), ('D', 'E', 'F'), ('G', 'x', 'x')]
    >>> list(grouper('ABCDEFG', 3, incomplete='ignore'))
    [('A', 'B', 'C'), ('D', 'E', 'F')]
    """
    iterators = [iter(iterable)] * n
    if incomplete == 'fill':
        return zip_longest(*iterators, fillvalue=fillvalue)
    if incomplete == 'strict':
        return zip(*iterators, strict=True)
    if incomplete == 'ignore':
        return zip(*iterators)
    raise ValueError('Expected fill, strict, or ignore')


def roundrobin(*iterables):
    """Visit iterables in a cycle until all are exhausted.

    >>> list(roundrobin('ABC', 'D', 'EF'))
    ['A', 'D', 'E', 'B', 'F', 'C']
    """
    iterators = map(iter, iterables)
    for num_active in range(len(iterables), 0, -1):
        iterators = cycle(islice(iterators, num_active))
        yield from map(next, iterators)


def partition(pred, iterable):
    """Return (false_items, true_items).

    >>> a, b = partition(lambda x: x % 2, range(10))
    >>> list(a), list(b)
    ([0, 2, 4, 6, 8], [1, 3, 5, 7, 9])
    """
    if pred is None:
        pred = bool
    t1, t2, p = tee(iterable, 3)
    p1, p2 = tee(map(pred, p))
    return (compress(t1, map(operator.not_, p1)), compress(t2, p2))


def powerset(iterable):
    """Yield all subsets.

    >>> list(powerset([1, 2, 3]))
    [(), (1,), (2,), (3,), (1, 2), (1, 3), (2, 3), (1, 2, 3)]
    """
    s = list(iterable)
    return chain.from_iterable(combinations(s, r) for r in range(len(s) + 1))


def _is_hashable_key(k):
    try:
        hash(k)
        return True
    except TypeError:
        return False


def unique_everseen(iterable, key=None):
    """Yield unique elements, preserving order.

    >>> list(unique_everseen('AAAABBBCCDAABBB'))
    ['A', 'B', 'C', 'D']
    >>> list(unique_everseen('ABBCcAD', str.lower))
    ['A', 'B', 'C', 'D']
    >>> list(unique_everseen(([1, 2], [2, 3], [1, 2])))
    [[1, 2], [2, 3]]
    """
    seenset = set()
    seenlist = []
    use_key = key is not None
    for element in iterable:
        k = key(element) if use_key else element
        try:
            if k not in seenset:
                seenset.add(k)
                yield element
        except TypeError:
            if k not in seenlist:
                seenlist.append(k)
                yield element


def unique_justseen(iterable, key=None):
    """Yield elements, ignoring serial duplicates.

    >>> list(unique_justseen('AAAABBBCCDAABBB'))
    ['A', 'B', 'C', 'D', 'A', 'B']
    """
    if key is None:
        return map(operator.itemgetter(0), groupby(iterable))
    return map(next, map(operator.itemgetter(1), groupby(iterable, key)))


def iter_except(func, exception, first=None):
    """Call *func* until *exception* is raised.

    >>> l = [0, 1, 2]
    >>> list(iter_except(l.pop, IndexError))
    [2, 1, 0]
    """
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        pass


def first_true(iterable, default=None, pred=None):
    """Return the first true value, or *default*.

    >>> first_true(range(10))
    1
    >>> first_true(range(10), pred=lambda x: x > 5)
    6
    """
    return next(filter(pred, iterable), default)


def _sliding_window_islice(iterable, n):
    iterators = tee(iterable, n)
    iterators = (consume(it, i) or it for i, it in enumerate(iterators))
    return zip(*iterators)


def _sliding_window_deque(iterable, n):
    iterator = iter(iterable)
    window = deque(islice(iterator, n - 1), maxlen=n)
    for x in iterator:
        window.append(x)
        yield tuple(window)


def sliding_window(iterable, n):
    """Return a sliding window of width *n*.

    >>> list(sliding_window(range(6), 4))
    [(0, 1, 2, 3), (1, 2, 3, 4), (2, 3, 4, 5)]
    >>> list(sliding_window(range(3), 4))
    []
    """
    if n > 20:
        return _sliding_window_deque(iterable, n)
    if n > 0:
        return _sliding_window_islice(iterable, n)
    if n == 0:
        return iter([()])
    raise ValueError(f'n should be at least zero, not {n}')


def triplewise(iterable):
    """Return overlapping triplets.

    >>> list(triplewise('ABCDE'))
    [('A', 'B', 'C'), ('B', 'C', 'D'), ('C', 'D', 'E')]
    """
    for (a, _), (b, c) in pairwise(pairwise(iterable)):
        yield a, b, c


def subslices(iterable):
    """Return all contiguous non-empty subslices.

    >>> list(subslices('ABC'))
    [['A'], ['A', 'B'], ['A', 'B', 'C'], ['B'], ['B', 'C'], ['C']]
    """
    seq = list(iterable)
    slices = starmap(slice, combinations(range(len(seq) + 1), 2))
    return map(operator.getitem, repeat(seq), slices)


def before_and_after(predicate, it):
    """Variant of takewhile that keeps the remainder.

    >>> all_upper, remainder = before_and_after(str.isupper, iter('ABCdEf'))
    >>> ''.join(all_upper), ''.join(remainder)
    ('ABC', 'dEf')
    """
    trues, after = tee(it)
    trues = compress(takewhile(predicate, trues), zip(after))
    transition = []

    def true_iterator():
        for elem in it:
            if predicate(elem):
                yield elem
            else:
                transition.append(elem)
                return

    def remainder_iterator():
        yield from transition
        yield from it

    return true_iterator(), remainder_iterator()


def iter_index(iterable, value, start=0, stop=None):
    """Yield indexes where *value* occurs.

    >>> list(iter_index('AABCADEAF', 'A', 1, 7))
    [1, 4]
    >>> list(iter_index('ABCDABCD', 'AB'))
    [0, 4]
    """
    seq_index = getattr(iterable, 'index', None)
    if seq_index is None:
        stop_ = stop
        it = islice(iterable, start, stop_)
        for i, element in enumerate(it, start):
            if element is value or element == value:
                yield i
    else:
        stop = len(iterable) if stop is None else stop
        i = start - 1
        try:
            while True:
                yield (i := seq_index(value, i + 1, stop))
        except ValueError:
            pass


def loops(n):
    """Return an iterable of *n* items without creating ints.

    >>> sum(1 for _ in loops(5))
    5
    """
    return repeat(None, n)


def transpose(it):
    """Swap rows and columns.

    >>> list(transpose([(1, 2, 3), (11, 22, 33)]))
    [(1, 11), (2, 22), (3, 33)]
    """
    return zip(*it, strict=True)


def sieve(n):
    """Yield the primes less than *n*.

    >>> list(sieve(30))
    [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    """
    if n > 2:
        yield 2
    start = 3
    data = bytearray((0, 1)) * (n // 2)
    for p in iter_index(data, 1, start, math.isqrt(n) + 1):
        yield from iter_index(data, 1, start, p * p)
        data[p * p : n : p + p] = bytes(len(range(p * p, n, p + p)))
        start = p * p
    yield from iter_index(data, 1, start)


def convolve(signal, kernel):
    """Discrete linear convolution.

    >>> list(convolve([1, -1, -20], [1, -3]))
    [1, -4, -17, 60]
    """
    kernel = tuple(kernel)[::-1]
    n = len(kernel)
    padded = chain(repeat(0, n - 1), signal, repeat(0, n - 1))
    for window in _sliding_window_deque(padded, n):
        yield _sumprod(kernel, window)


def polynomial_from_roots(roots):
    """Coefficients (descending power) from roots.

    >>> polynomial_from_roots([5, -4, 3])
    [1, -4, -17, 60]
    """
    factors = zip(repeat(1), map(operator.neg, roots))
    return list(reduce(convolve, factors, [1]))


def polynomial_eval(coefficients, x):
    """Evaluate a polynomial at *x*.

    >>> polynomial_eval([1, -4, -17, 60], 2.5)
    8.125
    """
    coefficients = list(coefficients)
    if not coefficients:
        return type(x)(0)
    n = len(coefficients)
    if n == 1:
        return coefficients[0] * x ** 0
    return _sumprod(coefficients, map(operator.pow, repeat(x), reversed(range(n))))


def sum_of_squares(it):
    """Sum of squares.

    >>> sum_of_squares([10, 20, 30])
    1400
    """
    return _sumprod(*tee(it))


def polynomial_derivative(coefficients):
    """First derivative of a polynomial.

    >>> polynomial_derivative([1, -4, -17, 60])
    [3, -8, -17]
    """
    coefficients = list(coefficients)
    n = len(coefficients)
    powers = reversed(range(1, n))
    return list(map(operator.mul, coefficients, powers))


def matmul(m1, m2):
    """Multiply two matrices.

    >>> list(matmul([(7, 5), (3, 5)], [(2, 5), (7, 9)]))
    [(49, 80), (41, 60)]
    """
    n = len(m2[0]) if isinstance(m2, Sequence) else None
    m2 = list(m2)
    n = len(m2[0])
    return batched_rows(starmap(_sumprod, product_rows(m1, m2)), n)


def product_rows(m1, m2):
    cols = list(zip(*m2))
    for row in m1:
        for col in cols:
            yield row, col


def batched_rows(it, n):
    return _batched(it, n)


def _is_scalar(value, stringlike=(str, bytes)):
    "Scalars are bytes, strings, and non-iterables."
    return isinstance(value, stringlike) or not hasattr(type(value), '__iter__')


def _flatten_tensor(tensor):
    "Depth-first iterator over scalars in a tensor."
    for item in tensor:
        if _is_scalar(item):
            yield item
        else:
            yield from _flatten_tensor(item)


def reshape(matrix, shape):
    """Change the shape of a *matrix*.

    >>> list(reshape([(0, 1), (2, 3), (4, 5)], 3))
    [(0, 1, 2), (3, 4, 5)]
    >>> list(reshape([(0, 1), (2, 3), (4, 5)], (2, 3)))
    [(0, 1, 2), (3, 4, 5)]
    >>> list(reshape([(0, 1), (2, 3), (4, 5)], (6,)))
    [0, 1, 2, 3, 4, 5]
    """
    if isinstance(shape, int):
        return _batched(chain.from_iterable(matrix), shape)
    first_dim, *dims = shape
    scalar_stream = _flatten_tensor(matrix)
    reshaped = reduce(lambda it, d: _batched(it, d), reversed(dims), scalar_stream)
    return islice(reshaped, first_dim)


_primes_below_211 = tuple(sieve(211))
_perfect_tests = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)


@lru_cache
def _shift_to_odd(n):
    'Return s, d such that 2**s * d == n'
    s = ((n - 1) ^ n).bit_length() - 1
    return s, n >> s


def _strong_probable_prime(n, base):
    assert (n > 2) and (n & 1) and (2 <= base < n)
    s, d = _shift_to_odd(n - 1)
    x = pow(base, d, n)
    if x == 1 or x == n - 1:
        return True
    for _ in range(s - 1):
        x = x * x % n
        if x == n - 1:
            return True
    return False


def is_prime(n):
    """Return True if *n* is prime.

    >>> is_prime(37), is_prime(39), is_prime(18_446_744_073_709_551_557)
    (True, False, True)
    """
    if n < 2:
        return False
    for p in _primes_below_211:
        if n % p == 0:
            return n == p
    if n < 211 * 211:
        return True
    return all(_strong_probable_prime(n, b) for b in _perfect_tests if b < n)


def _factor_trial(n):
    for prime in _primes_below_211:
        if prime * prime > n:
            break
        while not n % prime:
            yield prime
            n //= prime
    if n > 1:
        yield n


def _factor_pollard(n):
    # Return a factor of n using Pollard's rho algorithm.
    for c in count(1):
        x = y = 2
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
        if d != n:
            return d


def factor(n):
    """Yield the prime factors of n.

    >>> list(factor(360))
    [2, 2, 2, 3, 3, 5]
    """
    for prime in _primes_below_211:
        if prime * prime > n:
            break
        while not n % prime:
            yield prime
            n //= prime
    if n == 1:
        return
    stack = [n] if n > 1 else []
    found = []
    while stack:
        m = stack.pop()
        if m == 1:
            continue
        if is_prime(m):
            found.append(m)
        else:
            d = _factor_pollard(m)
            stack.extend((d, m // d))
    yield from sorted(found)


def totient(n):
    """Count of integers up to *n* coprime with *n*.

    >>> totient(9)
    6
    """
    for p in set(factor(n)):
        n -= n // p
    return n


def multinomial(*counts):
    """Number of distinct arrangements of a multiset.

    >>> multinomial(3, 4, 2)
    1260
    >>> multinomial(5, 2, 2, 1, 1)
    83160
    """
    result = 1
    total = 0
    for c in counts:
        total += c
        result *= math.comb(total, c)
    return result


def nth_prime(n, *, approximate=False):
    """Return the nth prime (counting from 0).

    >>> nth_prime(0), nth_prime(100)
    (2, 547)
    """
    if n < 0:
        raise ValueError('n must be non-negative')
    k = n + 1
    if k < 6:
        return (2, 3, 5, 7, 11)[n]
    lg = math.log(k)
    llg = math.log(lg)
    est = k * (lg + llg - 1 + (llg - 2) / lg)
    if approximate:
        cand = int(est) | 1
        while not is_prime(cand):
            cand += 2
        return cand
    ub = int(k * (lg + llg)) + 1
    return next(islice(sieve(ub), n, None))


def _running_median_minheap_only(iterator):
    "Backport of non-windowed running_median() for Python 3.13 and prior."
    data = []
    for x in iterator:
        insort(data, x)
        yield _median_sorted(data)


def _median_sorted(data):
    n = len(data)
    mid = n // 2
    return data[mid] if n % 2 else (data[mid - 1] + data[mid]) / 2


def _running_median_minheap_and_maxheap(iterator):  # pragma: no cover
    "Non-windowed running_median() for Python 3.14+"
    yield from _running_median_minheap_only(iterator)


def _running_median_windowed(iterator, maxlen):
    "Yield median of values in a sliding window."
    from bisect import bisect_left
    window = deque()
    data = []
    for x in iterator:
        window.append(x)
        insort(data, x)
        if len(window) > maxlen:
            old = window.popleft()
            del data[bisect_left(data, old)]
        yield _median_sorted(data)


def running_median(iterable, *, maxlen=None):
    """Cumulative or windowed median.

    >>> list(running_median([5.0, 9.0, 4.0, 12.0, 8.0, 9.0]))
    [5.0, 7.0, 5.0, 7.0, 8.0, 8.5]
    >>> list(running_median([5.0, 9.0, 4.0, 12.0, 8.0, 9.0], maxlen=3))
    [5.0, 7.0, 5.0, 9.0, 8.0, 9.0]
    """
    iterator = iter(iterable)
    if maxlen is None:
        return _running_median_minheap_only(iterator)
    if maxlen <= 0:
        raise ValueError('maxlen must be positive')
    return _running_median_windowed(iterator, maxlen)
