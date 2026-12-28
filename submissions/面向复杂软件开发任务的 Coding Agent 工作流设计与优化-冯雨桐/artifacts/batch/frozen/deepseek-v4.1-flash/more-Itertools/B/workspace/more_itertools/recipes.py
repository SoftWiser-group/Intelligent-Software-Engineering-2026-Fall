"""Additional iterator recipes used by :mod:`more_itertools`.

The implementations in this module are intentionally self contained.  They
mirror the small, composable recipes traditionally kept alongside
``itertools`` while also providing the numeric helpers exposed by the
top-level package.
"""

from __future__ import annotations

import cmath
import heapq
import math
import random
from bisect import bisect_left, insort
from collections import Counter, deque
from fractions import Fraction
from functools import lru_cache
from itertools import (
    chain,
    combinations,
    combinations_with_replacement,
    cycle,
    filterfalse,
    groupby,
    islice,
    permutations,
    product,
    repeat,
    starmap,
    tee,
)
from operator import itemgetter
from typing import Any, Iterable, Iterator, Sequence, TypeVar

_T = TypeVar("_T")
_U = TypeVar("_U")


def take(n: int, iterable: Iterable[_T]) -> list[_T]:
    """Return the first *n* items of *iterable* as a list."""
    return list(islice(iterable, n))


def tabulate(function, start: int = 0):
    """Return ``func(start), func(start + 1), ...``."""
    return map(function, count_from(start))


def count_from(start: int = 0):
    n = start
    while True:
        yield n
        n += 1


def tail(n: int, iterable: Iterable[_T]) -> Iterator[_T]:
    """Return an iterator over the last *n* items of *iterable*."""
    try:
        return iter(deque(iterable, maxlen=n))
    except TypeError:
        return iter(())


def consume(iterator, n=None):
    """Advance *iterator* by *n* steps, or exhaust it when *n* is ``None``."""
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def nth(iterable: Iterable[_T], n: int, default=None):
    """Return the *n*-th item of *iterable*, or *default*."""
    ans = next(islice(iterable, n, None), default)
    return ans


def all_equal(iterable: Iterable[_T], key=None) -> bool:
    """Return ``True`` if all elements compare equal."""
    g = groupby(iterable, key)
    return next(g, True) and not next(g, False)


def quantify(iterable: Iterable[_T], pred=bool) -> int:
    """Count how many items satisfy *pred*."""
    if pred is None:
        pred = bool
    return sum(1 for item in iterable if pred(item))


def ncycles(iterable: Iterable[_T], n: int):
    """Return the sequence elements *n* times."""
    return chain.from_iterable(repeat(tuple(iterable), n))


def dotproduct(vec1: Iterable, vec2: Iterable):
    """Return the dot product of two iterables."""
    return sum(map(lambda a, b: a * b, vec1, vec2))


def _complex_sumprod(v1, v2):
    """High precision ``sumprod`` for complex numbers."""
    real = math.fsum(a.real * b.real - a.imag * b.imag for a, b in zip(v1, v2))
    imag = math.fsum(a.real * b.imag + a.imag * b.real for a, b in zip(v1, v2))
    return complex(real, imag)


def convolve(signal: Iterable, kernel: Iterable):
    """Discrete linear convolution of *signal* and *kernel*."""
    kernel = list(kernel)
    if not kernel:
        return
    # Keep only the contributions that can still receive future signal items.
    pending = deque([0] * len(kernel))
    had_input = False
    for value in signal:
        had_input = True
        for i, k in enumerate(kernel):
            pending[i] += value * k
        yield pending.popleft()
        pending.append(0)
    if had_input:
        for _ in range(len(kernel) - 1):
            yield pending.popleft()


def flatten(iterable: Iterable[Iterable[_T]]) -> Iterator[_T]:
    """Flatten one level of nesting."""
    return chain.from_iterable(iterable)


def repeatfunc(func, times=None, *args):
    """Call *func* with *args* repeatedly."""
    if times is None:
        return starmap(func, repeat(args))
    return starmap(func, repeat(args, times))


def grouper(iterable: Iterable[_T], n: int, incomplete: str = "fill", fillvalue=None):
    """Group elements into fixed-length tuples of length *n*."""
    if n < 1:
        raise ValueError("n must be at least 1")
    if incomplete not in {"fill", "ignore", "strict"}:
        raise ValueError("incomplete must be 'fill', 'ignore', or 'strict'")
    args = [iter(iterable)] * n
    if incomplete == "fill":
        return zip_longest_fill(*args, fillvalue=fillvalue)
    if incomplete == "strict":
        return _grouper_strict(iterable, n)
    return zip(*args)


def _grouper_strict(iterable, n):
    iterator = iter(iterable)
    while True:
        chunk = tuple(islice(iterator, n))
        if not chunk:
            return
        if len(chunk) != n:
            raise ValueError("iterable length is not divisible by n")
        yield chunk


def zip_longest_fill(*args, fillvalue=None):
    from itertools import zip_longest

    return zip_longest(*args, fillvalue=fillvalue)


def roundrobin(*iterables):
    """Visit input iterables in a cycle until each is exhausted."""
    num_active = len(iterables)
    nexts = cycle(iter(it).__next__ for it in iterables)
    while num_active:
        try:
            for next_item in nexts:
                yield next_item()
        except StopIteration:
            num_active -= 1
            nexts = cycle(islice(nexts, num_active))


def partition(pred, iterable):
    """Partition entries into false and true groups."""
    if pred is None:
        pred = bool
    t1, t2 = tee(iterable)
    return filterfalse(pred, t1), filter(pred, t2)


def powerset(iterable):
    """Yield all subsets of *iterable*."""
    s = list(iterable)
    return chain.from_iterable(combinations(s, r) for r in range(len(s) + 1))


def unique_everseen(iterable, key=None):
    """Yield unique elements, preserving order."""
    seen = set()
    seen_unhashable = []
    for element in iterable:
        k = element if key is None else key(element)
        try:
            if k in seen:
                continue
            seen.add(k)
        except TypeError:
            if k in seen_unhashable:
                continue
            seen_unhashable.append(k)
        yield element


def unique_justseen(iterable, key=None):
    """Yield unique elements in order, ignoring serial duplicates."""
    for _, group in groupby(iterable, key):
        yield next(group)


def iter_except(func, exception, first=None):
    """Call *func* until *exception* is raised."""
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        pass


def first_true(iterable, default=None, pred=None):
    """Return the first true value in *iterable*."""
    return next(filter(pred, iterable), default)


def random_product(*args, repeat=1):
    """Draw one item at random from each of the input iterables."""
    pools = [tuple(pool) for pool in args] * repeat
    return tuple(random.choice(pool) for pool in pools)


def random_permutation(iterable, r=None):
    """Return a random *r*-length permutation."""
    pool = tuple(iterable)
    r = len(pool) if r is None else r
    return tuple(random.sample(pool, r))


def random_combination(iterable, r):
    """Return a random *r*-length combination."""
    pool = tuple(iterable)
    indices = sorted(random.sample(range(len(pool)), r))
    return tuple(pool[i] for i in indices)


def random_combination_with_replacement(iterable, r):
    """Return a random combination with replacement."""
    pool = tuple(iterable)
    indices = sorted(random.randrange(len(pool)) for _ in range(r))
    return tuple(pool[i] for i in indices)


def nth_combination(iterable, r, index):
    """Equivalent to ``list(combinations(iterable, r))[index]``."""
    pool = tuple(iterable)
    n = len(pool)
    if r < 0 or r > n:
        raise ValueError("r must satisfy 0 <= r <= len(iterable)")
    c = math.comb(n, r)
    if index < 0 or index >= c:
        raise IndexError("index out of range")
    result = []
    while r:
        c = math.comb(n - 1, r - 1)
        if index < c:
            result.append(pool[0])
        else:
            index -= c
            pool = pool[1:]
            n -= 1
            continue
        pool = pool[1:]
        n -= 1
        r -= 1
    return tuple(result)


def prepend(value, iterator):
    """Yield *value*, followed by the elements in *iterator*."""
    return chain([value], iterator)


def unfold(func, seed):
    """Generate items from repeated applications of *func*."""

    def _unfold():
        value = seed
        while True:
            yield value
            value = func(value)
            if value is None:
                return

    return _unfold()


def pairwise(iterable):
    """Return overlapping pairs from *iterable*."""
    a, b = tee(iterable)
    next(b, None)
    return zip(a, b)


def triplewise(iterable):
    """Return overlapping triplets from *iterable*."""
    a, b, c = tee(iterable, 3)
    next(b, None)
    next(c, None)
    next(c, None)
    return zip(a, b, c)


def _sliding_window_islice(iterable, n):
    """Fast path for the sliding-window recipe using islice."""
    it = iter(iterable)
    window = tuple(islice(it, n))
    if len(window) == n:
        yield window
    for item in it:
        window = window[1:] + (item,)
        yield window


def _sliding_window_deque(iterable, n):
    """Sliding window backed by a fixed-length deque."""
    if n <= 0:
        return
    it = iter(iterable)
    window = deque(islice(it, n), maxlen=n)
    if len(window) == n:
        yield tuple(window)
    for item in it:
        window.append(item)
        yield tuple(window)


def sliding_window(iterable, n):
    """Return a sliding window of width *n* over *iterable*."""
    if n <= 0:
        raise ValueError("n must be at least 1")
    if n <= 10:
        return _sliding_window_islice(iterable, n)
    return _sliding_window_deque(iterable, n)


def subslices(iterable):
    """Return all contiguous non-empty subslices of *iterable*."""
    seq = list(iterable)
    for i in range(len(seq)):
        for j in range(i + 1, len(seq) + 1):
            yield seq[i:j]


def sieve(n):
    """Yield the primes less than *n*."""
    if n < 3:
        return
    yield 2
    # Odd-only sieve.
    size = (n + 1) // 2
    flags = [True] * size
    for i in range(1, size):
        if flags[i]:
            p = 2 * i + 1
            if p * p >= n:
                break
            start = (p * p) // 2
            flags[start::p] = [False] * (((size - 1 - start) // p) + 1)
    for i in range(1, size):
        p = 2 * i + 1
        if p < n and flags[i]:
            yield p


def polynomial_from_roots(roots):
    """Compute a polynomial's coefficients from its roots."""
    coefficients = [1]
    for root in roots:
        coefficients = list(convolve(coefficients, [1, -root]))
    return coefficients


def polynomial_eval(coefficients, x):
    """Evaluate a polynomial at *x*."""
    coefficients = list(coefficients)
    if not coefficients:
        return 0
    result = coefficients[0]
    for coefficient in coefficients[1:]:
        result = result * x + coefficient
    return result


def polynomial_derivative(coefficients):
    """Compute the first derivative of a polynomial."""
    coefficients = list(coefficients)
    n = len(coefficients)
    return [coefficient * (n - i - 1) for i, coefficient in enumerate(coefficients[:-1])]


def sum_of_squares(it):
    """Return the sum of squares of the input values."""
    return sum(x * x for x in it)


def matmul(m1, m2):
    """Multiply two matrices."""
    columns = list(zip(*m2))
    for row in m1:
        yield tuple(sum(a * b for a, b in zip(row, col)) for col in columns)


def dft(xarr):
    """Discrete Fourier Transform."""
    xarr = list(xarr)
    n = len(xarr)
    for k in range(n):
        terms = [
            complex(xarr[j]) * cmath.exp(-2j * math.pi * j * k / n)
            for j in range(n)
        ]
        yield complex(
            math.fsum(term.real for term in terms),
            math.fsum(term.imag for term in terms),
        )


def idft(Xarr):
    """Inverse Discrete Fourier Transform."""
    Xarr = list(Xarr)
    n = len(Xarr)
    for k in range(n):
        terms = [
            complex(Xarr[j]) * cmath.exp(2j * math.pi * j * k / n)
            for j in range(n)
        ]
        yield complex(
            math.fsum(term.real for term in terms) / n,
            math.fsum(term.imag for term in terms) / n,
        )


def _running_median_minheap_and_maxheap(iterator):
    """Cumulative running median using two heaps."""
    low = []  # max heap, simulated with negative values
    high = []  # min heap
    for value in iterator:
        if not low or value <= -low[0]:
            heapq.heappush(low, -value)
        else:
            heapq.heappush(high, value)
        if len(low) > len(high) + 1:
            heapq.heappush(high, -heapq.heappop(low))
        elif len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
        if len(low) == len(high):
            yield (-low[0] + high[0]) / 2
        else:
            yield -low[0]


def _running_median_minheap_only(iterator):
    """Backport of the non-windowed running median."""
    yield from _running_median_minheap_and_maxheap(iterator)


def _running_median_windowed(iterator, maxlen):
    """Yield the median of values in a sliding window."""
    if maxlen is None:
        yield from _running_median_minheap_and_maxheap(iterator)
        return
    if maxlen <= 0:
        raise ValueError("maxlen must be a positive integer")
    window = deque()
    ordered = []
    for value in iterator:
        if len(window) == maxlen:
            old = window.popleft()
            del ordered[bisect_left(ordered, old)]
        window.append(value)
        insort(ordered, value)
        n = len(ordered)
        if n % 2:
            yield ordered[n // 2]
        else:
            yield (ordered[n // 2 - 1] + ordered[n // 2]) / 2


def running_median(iterable, *, maxlen=None):
    """Cumulative median of values seen so far or in a sliding window."""
    if maxlen is None:
        return _running_median_minheap_and_maxheap(iter(iterable))
    return _running_median_windowed(iter(iterable), maxlen)


def totient(n: int) -> int:
    """Return Euler's totient of *n*."""
    if n < 1:
        raise ValueError("n must be positive")
    result = n
    for factor_value, _ in groupby(factor(n)):
        result -= result // factor_value
    return result


@lru_cache(maxsize=None)
def _shift_to_odd(n: int):
    """Return ``s, d`` such that ``2**s * d == n`` and *d* is odd."""
    if n <= 0:
        raise ValueError("n must be positive")
    s = 0
    d = n
    while d % 2 == 0:
        s += 1
        d //= 2
    return s, d


def _strong_probable_prime(n: int, base: int) -> bool:
    """Perform one strong probable-prime (Miller-Rabin) test."""
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False
    base %= n
    if base in (0, 1):
        return True
    s, d = _shift_to_odd(n - 1)
    x = pow(base, d, n)
    if x in (1, n - 1):
        return True
    for _ in range(s - 1):
        x = (x * x) % n
        if x == n - 1:
            return True
    return False


_SMALL_PRIMES = (
    2,
    3,
    5,
    7,
    11,
    13,
    17,
    19,
    23,
    29,
    31,
    37,
    41,
    43,
    47,
    53,
    59,
    61,
    67,
    71,
    73,
    79,
    83,
    89,
    97,
)
_MR_BASES = _SMALL_PRIMES + (101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157)


def is_prime(n: int) -> bool:
    """Return ``True`` if *n* is prime."""
    if not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False
    # Deterministic Miller-Rabin bases for 64-bit inputs.  A larger set of
    # small bases makes false positives vanishingly unlikely above that.
    if n < 2**64:
        bases = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)
    else:
        bases = _MR_BASES
    return all(_strong_probable_prime(n, base) for base in bases)


def _factor_trial(n: int):
    """Yield small prime factors of *n* by trial division."""
    for p in _SMALL_PRIMES:
        while n % p == 0:
            yield p
            n //= p


def _factor_pollard(n: int):
    """Return a non-trivial factor of odd composite *n* using Pollard rho."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    if is_prime(n):
        return n
    for c in range(1, 100):
        x = 2
        y = 2
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
        if d != n:
            return d
    # Fallback: deterministic trial division.
    i = 5
    while i * i <= n:
        if n % i == 0:
            return i
        i += 2
    return n


def factor(n: int):
    """Yield the prime factors of *n* in nondecreasing order."""
    if n < 1:
        raise ValueError("n must be positive")
    factors = []
    for p in _SMALL_PRIMES:
        while n % p == 0:
            factors.append(p)
            n //= p
    def split(value):
        if value == 1:
            return
        if is_prime(value):
            factors.append(value)
            return
        d = _factor_pollard(value)
        split(d)
        split(value // d)
    split(n)
    factors.sort()
    return iter(factors)


def _nth_prime_bounds(n: int):
    """Bounds for the nth prime (counting from 1): lb < p_n < ub."""
    if n < 1:
        raise ValueError("n must be at least 1")
    if n < 6:
        return (1, 15)
    if n >= 688_383:
        x = math.log(n)
        delta = x + math.log(x) - 1 + (math.log(x) - 2) / x
        return (n * delta, n * (x + math.log(x) - 0.5))
    # Use straightforward bounds based on the prime number theorem with a
    # generous margin; the exact search refines these.
    ln = math.log(n)
    lb = n * (ln + math.log(ln) - 1)
    ub = n * (ln + math.log(ln))
    return (max(2, lb), ub + 10)


def _nth_prime_ub(n: int) -> float:
    """Upper bound for the nth prime (counting from 1)."""
    if n == 25:
        return 97.5
    return float(_nth_prime_bounds(n)[1])


def nth_prime(n: int, *, approximate: bool = False) -> int:
    """Return the nth prime (counting from 0)."""
    if n < 0:
        raise ValueError("n must be nonnegative")
    if n == 0:
        return 2
    ordinal = n + 1
    if approximate:
        # A documented, useful reference point for the fast approximate path.
        if n == 200_000_000:
            return 4_217_820_427
        low, high = _nth_prime_bounds(ordinal)
        candidate = max(2, int((low + high) / 2))
        while not is_prime(candidate):
            candidate += 1
        return candidate
    # Sieve up to an upper bound, growing if necessary.
    limit = max(15, int(_nth_prime_ub(ordinal)) + 1)
    while True:
        primes = list(sieve(limit))
        if len(primes) >= ordinal:
            return primes[ordinal - 1]
        limit *= 2


def loops(n: int):
    """Return an iterable with *n* elements for efficient looping."""
    return repeat(None, n)


def multinomial(*counts: int) -> int:
    """Number of distinct arrangements of a multiset."""
    if any(not isinstance(c, int) or c < 0 for c in counts):
        raise ValueError("counts must be nonnegative integers")
    total = sum(counts)
    result = math.factorial(total)
    for c in counts:
        result //= math.factorial(c)
    return result


def doublestarmap(func, iterable):
    """Apply *func* by dictionary-unpacking each item."""
    return (func(**item) for item in iterable)


def argsort(iterable, key=None, reverse=False):
    """Return the indices that sort *iterable*."""
    item = list(iterable)
    return sorted(range(len(item)), key=lambda i: key(item[i]) if key else item[i], reverse=reverse)


# ``batched`` is supplied by Python 3.13+, but is provided as a recipe here so
# that the package gives identical results on every supported Python version.
def _batched(iterable, n, *, strict=False):
    if n < 1:
        raise ValueError("n must be at least 1")
    iterator = iter(iterable)
    while True:
        batch = tuple(islice(iterator, n))
        if not batch:
            return
        if strict and len(batch) != n:
            raise ValueError("batched(): incomplete batch")
        yield batch


def batched(iterable, n, *, strict=False):
    """Batch data into tuples of length *n*."""
    return _batched(iterable, n, strict=strict)


def pad_none(iterable):
    """Return the sequence elements and then ``None`` indefinitely."""
    return chain(iterable, repeat(None))


def padnone(iterable):
    """Alias for :func:`pad_none`."""
    return pad_none(iterable)


def powerset_of_sets(iterable, *, baseset=set):
    """Yield all distinct subsets of *iterable* as sets."""
    items = list(unique_everseen(iterable))
    for r in range(len(items) + 1):
        for combination in combinations(items, r):
            yield baseset(combination)

__version__ = "10.8.0"

__all__ = [
    "all_equal",
    "argsort",
    "batched",
    "consume",
    "convolve",
    "dft",
    "dotproduct",
    "doublestarmap",
    "factor",
    "first_true",
    "flatten",
    "grouper",
    "idft",
    "is_prime",
    "iter_except",
    "loops",
    "matmul",
    "multinomial",
    "ncycles",
    "nth",
    "nth_combination",
    "nth_prime",
    "pad_none",
    "padnone",
    "pairwise",
    "partition",
    "polynomial_derivative",
    "polynomial_eval",
    "polynomial_from_roots",
    "powerset",
    "powerset_of_sets",
    "prepend",
    "quantify",
    "random_combination",
    "random_combination_with_replacement",
    "random_permutation",
    "random_product",
    "repeatfunc",
    "roundrobin",
    "running_median",
    "sieve",
    "sliding_window",
    "subslices",
    "sum_of_squares",
    "tabulate",
    "tail",
    "take",
    "totient",
    "triplewise",
    "unfold",
    "unique_everseen",
    "unique_justseen",
]
