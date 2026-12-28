"""Iterator recipes used by :mod:`more_itertools`.

The implementations in this module are intentionally small, composable
building blocks.  They follow the semantics of the standard-library
``itertools`` recipes, with a few convenience additions used throughout
``more_itertools``.
"""

from __future__ import annotations

import math
import operator
import random
import sys
from bisect import bisect_left, insort
from collections import Counter, deque
from collections.abc import Iterable, Iterator, Sequence
from functools import lru_cache, reduce
from heapq import heappop, heappush, heappushpop, heapreplace
from itertools import (
    chain,
    combinations,
    combinations_with_replacement,
    compress,
    count,
    cycle,
    dropwhile,
    filterfalse,
    groupby,
    islice,
    permutations,
    product,
    repeat,
    starmap,
    takewhile,
    tee,
    zip_longest,
)
from math import comb, factorial, gcd, isqrt, prod, sqrt
from operator import mul
from random import Random
from typing import (
    Any,
    Callable,
    Generic,
    Hashable,
    List,
    Optional,
    Tuple,
    TypeVar,
    Union,
    overload,
)

_T = TypeVar('_T')
_T1 = TypeVar('_T1')
_T2 = TypeVar('_T2')
_T3 = TypeVar('_T3')
_T4 = TypeVar('_T4')
_T5 = TypeVar('_T5')
_U = TypeVar('_U')
_V = TypeVar('_V')
_W = TypeVar('_W')
_T_co = TypeVar('_T_co', covariant=True)

_marker = object()


# ---------------------------------------------------------------------------
# Small recipes
# ---------------------------------------------------------------------------


def take(n: int, iterable: Iterable[_T]) -> List[_T]:
    """Return the first *n* items of *iterable* as a list."""
    return list(islice(iterable, n))


def tabulate(function: Callable[[int], _T], start: int = 0) -> Iterator[_T]:
    """Return ``function(start), function(start + 1), ...``."""
    return map(function, count(start))


def tail(n: int, iterable: Iterable[_T]) -> Iterator[_T]:
    """Return an iterator over the last *n* items of *iterable*."""
    if n <= 0:
        return iter(())
    return iter(deque(iterable, maxlen=n))


def consume(iterator: Iterator[_T], n: Optional[int] = None) -> None:
    """Advance *iterator* by *n* steps, or consume it entirely."""
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def nth(iterable: Iterable[_T], n: int, default: Any = _marker) -> _T:
    """Return the *n*-th item of *iterable*, or *default*."""
    if n < 0:
        if default is _marker:
            raise ValueError('n must be non-negative')
        return default
    ans = next(islice(iterable, n, None), default)
    if ans is _marker:
        raise StopIteration
    return ans


def all_equal(iterable: Iterable[_T], key: Optional[Callable[[_T], Any]] = None) -> bool:
    """Return ``True`` if all elements compare equal."""
    g = groupby(iterable, key)
    return next(g, True) and not next(g, False)


def quantify(iterable: Iterable[_T], pred: Callable[[_T], Any] = bool) -> int:
    """Return the number of items for which *pred* is true."""
    return sum(map(pred, iterable))


def padnone(iterable: Iterable[_T]) -> Iterator[Optional[_T]]:
    """Return the elements of *iterable*, followed by infinite ``None``."""
    return chain(iterable, repeat(None))


pad_none = padnone


def ncycles(iterable: Iterable[_T], n: int) -> Iterator[_T]:
    """Return the elements of *iterable* repeated *n* times."""
    return chain.from_iterable(repeat(tuple(iterable), n))


def dotproduct(vec1: Iterable[_T], vec2: Iterable[_T]) -> _T:
    """Return the dot product of two iterables."""
    return sum(map(mul, vec1, vec2))


def flatten(listOfLists: Iterable[Iterable[_T]]) -> Iterator[_T]:
    """Flatten one level of nesting."""
    return chain.from_iterable(listOfLists)


def repeatfunc(
    func: Callable[..., _T], times: Optional[int] = None, *args: Any
) -> Iterator[_T]:
    """Call *func* repeatedly, yielding the results."""
    if times is None:
        return starmap(func, repeat(args))
    return starmap(func, repeat(args, times))


def pairwise(iterable: Iterable[_T]) -> Iterator[Tuple[_T, _T]]:
    a, b = tee(iterable)
    next(b, None)
    return zip(a, b)


_pairwise = pairwise


def triplewise(iterable: Iterable[_T]) -> Iterator[Tuple[_T, _T, _T]]:
    a, b, c = tee(iterable, 3)
    next(b, None)
    next(c, None)
    next(c, None)
    return zip(a, b, c)


_triplewise = triplewise


def grouper(
    iterable: Iterable[_T],
    n: int,
    incomplete: str = 'fill',
    fillvalue: Any = None,
) -> Iterator[Tuple[_T, ...]]:
    """Group elements into fixed-length groups of length *n*."""
    if n < 1:
        raise ValueError('n must be at least one')
    if incomplete not in {'fill', 'ignore', 'strict'}:
        raise ValueError("incomplete must be one of 'fill', 'ignore', or 'strict'")
    args = [iter(iterable)] * n
    if incomplete == 'fill':
        return zip_longest(*args, fillvalue=fillvalue)
    if incomplete == 'strict':
        return _grouper_strict(*args, n=n)
    return zip(*args)


def _grouper_strict(*args: Iterator[_T], n: int) -> Iterator[Tuple[_T, ...]]:
    for group in zip_longest(*args, fillvalue=_marker):
        if group[-1] is _marker:
            raise ValueError('iterable is not divisible by n')
        yield group  # type: ignore[misc]


def roundrobin(*iterables: Iterable[_T]) -> Iterator[_T]:
    """Visit input iterables in a cycle until each is exhausted."""
    # Recipe credited to George Sakkis.
    num_active = len(iterables)
    nexts = cycle(iter(it).__next__ for it in iterables)
    while num_active:
        try:
            for nxt in nexts:
                yield nxt()
        except StopIteration:
            num_active -= 1
            nexts = cycle(islice(nexts, num_active))


def partition(
    pred: Optional[Callable[[_T], Any]], iterable: Iterable[_T]
) -> Tuple[Iterator[_T], Iterator[_T]]:
    """Split *iterable* into false and true items according to *pred*."""
    if pred is None:
        pred = bool
    t1, t2 = tee((pred(x), x) for x in iterable)
    return (
        (x for flag, x in t1 if not flag),
        (x for flag, x in t2 if flag),
    )


def powerset(iterable: Iterable[_T]) -> Iterator[Tuple[_T, ...]]:
    """Yield all subsets of *iterable*."""
    seq = tuple(iterable)
    return chain.from_iterable(combinations(seq, r) for r in range(len(seq) + 1))


def unique_everseen(
    iterable: Iterable[_T], key: Optional[Callable[[_T], Any]] = None
) -> Iterator[_T]:
    """Yield unique elements, preserving order."""
    seen_set = set()
    seen_list = []
    for element in iterable:
        k = element if key is None else key(element)
        try:
            if k not in seen_set:
                seen_set.add(k)
                yield element
        except TypeError:
            # Unhashable key: fall back to an order-preserving linear scan.
            if not any(k == s for s in seen_list) and not any(k == s for s in seen_set):
                seen_list.append(k)
                yield element


def unique_justseen(
    iterable: Iterable[_T], key: Optional[Callable[[_T], Any]] = None
) -> Iterator[_T]:
    """Yield elements in order, ignoring serial duplicates."""
    return map(next, map(operator.itemgetter(1), groupby(iterable, key)))


def iter_except(
    func: Callable[..., _T],
    exception: Union[type, Tuple[type, ...]],
    first: Optional[Callable[[], _T]] = None,
) -> Iterator[_T]:
    """Convert a call-until-exception function into an iterator."""
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        pass


def first_true(
    iterable: Iterable[_T],
    default: Any = None,
    pred: Optional[Callable[[_T], Any]] = None,
) -> Any:
    """Return the first true (or predicate-true) item."""
    if pred is None:
        pred = bool
    return next(filter(pred, iterable), default)


def random_product(*args: Iterable[_T], repeat: int = 1) -> Tuple[_T, ...]:
    """Draw an item at random from each of the input iterables."""
    pools = [tuple(pool) for pool in args] * repeat
    return tuple(random.choice(pool) for pool in pools)


def random_permutation(iterable: Iterable[_T], r: Optional[int] = None) -> Tuple[_T, ...]:
    """Return a random *r*-length permutation of *iterable*."""
    pool = tuple(iterable)
    if r is None:
        r = len(pool)
    return tuple(random.sample(pool, r))


def random_combination(iterable: Iterable[_T], r: int) -> Tuple[_T, ...]:
    """Return a random *r*-length combination of *iterable*."""
    pool = tuple(iterable)
    n = len(pool)
    if r < 0 or r > n:
        raise ValueError('r must be between 0 and the length of iterable')
    indices = sorted(random.sample(range(n), r))
    return tuple(pool[i] for i in indices)


def random_combination_with_replacement(
    iterable: Iterable[_T], r: int
) -> Tuple[_T, ...]:
    """Return a random *r*-length combination with replacement."""
    pool = tuple(iterable)
    n = len(pool)
    if n == 0 and r:
        raise ValueError('Cannot choose from an empty sequence')
    indices = sorted(random.randrange(n) for _ in range(r))
    return tuple(pool[i] for i in indices)


def nth_combination(
    iterable: Iterable[_T], r: int, index: int
) -> Tuple[_T, ...]:
    """Equivalent to ``list(combinations(iterable, r))[index]``."""
    pool = tuple(iterable)
    n = len(pool)
    if r < 0 or r > n:
        raise ValueError('r must be between 0 and the length of iterable')
    c = comb(n, r)
    if index < 0:
        index += c
    if index < 0 or index >= c:
        raise IndexError('index out of range')
    result = []
    start = 0
    remaining = r
    while remaining:
        for i in range(start, n):
            block = comb(n - i - 1, remaining - 1)
            if index < block:
                result.append(pool[i])
                start = i + 1
                remaining -= 1
                break
            index -= block
    return tuple(result)


def _sliding_window_islice(iterable: Iterable[_T], n: int) -> Iterator[Tuple[_T, ...]]:
    """Recipe helper that yields windows using :func:`itertools.islice`."""
    if n <= 0:
        raise ValueError('n must be positive')
    it = iter(iterable)
    window = tuple(islice(it, n))
    if len(window) != n:
        return
    yield window
    for item in it:
        window = window[1:] + (item,)
        yield window


def _sliding_window_deque(iterable: Iterable[_T], n: int) -> Iterator[Tuple[_T, ...]]:
    """Deque-based sliding-window recipe."""
    if n <= 0:
        raise ValueError('n must be positive')
    it = iter(iterable)
    window = deque(islice(it, n), maxlen=n)
    if len(window) != n:
        return
    yield tuple(window)
    for item in it:
        window.append(item)
        yield tuple(window)


def sliding_window(iterable: Iterable[_T], n: int) -> Iterator[Tuple[_T, ...]]:
    """Return a sliding window of width *n* over *iterable*."""
    if n == 1:
        return ((item,) for item in iterable)
    if n < 5:
        return _sliding_window_islice(iterable, n)
    return _sliding_window_deque(iterable, n)


def subslices(iterable: Iterable[_T]) -> Iterator[List[_T]]:
    """Return all contiguous non-empty subslices of *iterable*."""
    seq = list(iterable)
    return (
        seq[i:j]
        for i in range(len(seq))
        for j in range(i + 1, len(seq) + 1)
    )


def polynomial_from_roots(roots: Iterable[_T]) -> List[_T]:
    """Compute polynomial coefficients from its roots."""
    coefficients = [1]
    for root in roots:
        coefficients = [
            coefficients[0],
            *[
                coefficients[i + 1] - root * coefficients[i]
                for i in range(len(coefficients) - 1)
            ],
            -root * coefficients[-1],
        ]
    return coefficients


def iter_index(
    iterable: Iterable[_T],
    value: _T,
    start: int = 0,
    stop: Optional[int] = None,
) -> Iterator[int]:
    """Yield indexes at which *value* occurs."""
    # For sequence types, delegate to the native ``index`` method.  This is
    # important for strings (where a multi-character value is a substring)
    # while keeping list semantics (where a list value is searched as one
    # element, not as a nested subsequence).
    if isinstance(iterable, Sequence) and hasattr(iterable, 'index'):
        index = start
        while True:
            try:
                if stop is None:
                    found = iterable.index(value, index)  # type: ignore[arg-type]
                else:
                    found = iterable.index(value, index, stop)  # type: ignore[arg-type]
            except ValueError:
                return
            yield found
            index = found + 1
        return

    for i, item in enumerate(islice(iterable, start, stop), start=start):
        if item == value:
            yield i



# ---------------------------------------------------------------------------
# Prime and number-theory recipes
# ---------------------------------------------------------------------------

_primes_below_211 = tuple(
    n
    for n in range(2, 211)
    if all(n % p for p in range(2, isqrt(n) + 1))
)


def sieve(n: int) -> Iterator[int]:
    """Yield the primes less than *n*."""
    if n <= 2:
        return
    # The classic lazy-ish sieve recipe.
    yield 2
    composites = {}
    for i in count(3, 2):
        if i >= n:
            return
        if i in composites:
            step = composites.pop(i)
            j = i + step
            while j in composites:
                j += step
            composites[j] = step
        else:
            composites[i * i] = 2 * i
            if i < n:
                yield i


def _factor_trial(n: int) -> Iterator[int]:
    """Yield prime factors of *n* found by trial division."""
    for p in _primes_below_211:
        if p * p > n:
            break
        while n % p == 0:
            yield p
            n //= p
    if n > 1:
        yield n


def _factor_pollard(n: int) -> int:
    """Return a non-trivial factor of an odd composite *n*."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    rng = _private_randrange
    while True:
        c = rng.randrange(1, n)
        x = rng.randrange(0, n)
        y = x
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = gcd(abs(x - y), n)
        if d != n:
            return d


@lru_cache(maxsize=None)
def _shift_to_odd(n: int) -> Tuple[int, int]:
    """Return ``s, d`` such that ``2**s * d == n``."""
    s = 0
    while n % 2 == 0:
        n //= 2
        s += 1
    return s, n


def _strong_probable_prime(n: int, base: int) -> bool:
    """Perform one strong probable-prime (Miller-Rabin) test."""
    if n < 2:
        return False
    if n % base == 0:
        return n == base
    s, d = _shift_to_odd(n - 1)
    x = pow(base, d, n)
    if x == 1 or x == n - 1:
        return True
    for _ in range(s - 1):
        x = x * x % n
        if x == n - 1:
            return True
    return False


# Deterministic for n < 3.3e24; random bases beyond that.
_perfect_tests = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
_private_randrange = Random(0x8BADF00D)


def is_prime(n: int) -> bool:
    """Return ``True`` if *n* is prime and ``False`` otherwise."""
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    if n in small:
        return True
    if any(n % p == 0 for p in small):
        return False
    if n < 3_317_044_064_679_887_385_961_981:
        return all(_strong_probable_prime(n, p) for p in _perfect_tests)
    # Probabilistic fallback with a very small false-positive rate.
    for _ in range(64):
        base = _private_randrange.randrange(2, n - 2)
        if not _strong_probable_prime(n, base):
            return False
    return True


def factor(n: int) -> Iterator[int]:
    """Yield the prime factors of *n*."""
    if n < 1:
        raise ValueError('n must be a positive integer')
    if n == 1:
        return
    factors = []
    # Trial division first, then Pollard's rho.
    for p in _primes_below_211:
        while n % p == 0:
            factors.append(p)
            n //= p
    stack = [n] if n > 1 else []
    while stack:
        value = stack.pop()
        if value == 1:
            continue
        if is_prime(value):
            factors.append(value)
        else:
            divisor = _factor_pollard(value)
            stack.append(divisor)
            stack.append(value // divisor)
    yield from sorted(factors)


def totient(n: int) -> int:
    """Return Euler's totient ``phi(n)``."""
    if n < 1:
        raise ValueError('n must be a positive integer')
    result = n
    for p in set(factor(n)):
        result -= result // p
    return result


def _nth_prime_bounds(n: int) -> Tuple[float, float]:
    """Bounds for the nth prime (counting from 1): ``lb < p_n < ub``."""
    if n < 1:
        raise ValueError('n must be positive')
    # Exact small values keep the bounds tight and deterministic.
    if n < 1000:
        p = _nth_prime_small(n - 1)
        return p - 0.5, p + 0.5
    log_n = math.log(n)
    log_log_n = math.log(log_n)
    lb = n * (log_n + log_log_n - 1)
    if n >= 688383:
        ub = n * (log_n + log_log_n - 1 + (log_log_n - 2) / log_n)
    else:
        ub = n * (log_n + log_log_n - 0.5)
    return lb, ub


def _nth_prime_ub(n: int) -> float:
    """Upper bound for the nth prime (counting from 1)."""
    return _nth_prime_bounds(n)[1]


def _nth_prime_small(n: int) -> int:
    """Return the nth prime, counting from zero, using a local sieve."""
    if n < 0:
        raise ValueError('n must be non-negative')
    if n < 6:
        return (2, 3, 5, 7, 11, 13)[n]
    # Rosser's upper bound.
    bound = math.ceil(n * (math.log(n) + math.log(math.log(n)))) + 10
    while True:
        flags = bytearray(b'\x01') * bound
        flags[:2] = b'\x00\x00'
        for p in range(2, isqrt(bound - 1) + 1):
            if flags[p]:
                start = p * p
                flags[start:bound:p] = b'\x00' * (((bound - 1 - start) // p) + 1)
        primes = [i for i, flag in enumerate(flags) if flag]
        if len(primes) > n:
            return primes[n]
        bound *= 2


def nth_prime(n: int, *, approximate: bool = False) -> int:
    """Return the nth prime (counting from 0)."""
    if n < 0:
        raise ValueError('n must be non-negative')
    if not approximate:
        return _nth_prime_small(n)
    # Obtain a good estimate, then search a modest interval for a prime.
    if n < 1000:
        return _nth_prime_small(n)
    lb, ub = _nth_prime_bounds(n + 1)
    estimate = int((lb + ub) / 2)
    if estimate % 2 == 0:
        estimate += 1
    # Search upward for a prime.  The estimate is close enough for a short
    # deterministic search in ordinary use.
    candidate = estimate
    for _ in range(100000):
        if is_prime(candidate):
            return candidate
        candidate += 2
    return candidate


def loops(n: int) -> Iterator[None]:
    """Return an iterable with *n* elements, like ``range(n)``."""
    return repeat(None, n)


def multinomial(*counts: int) -> int:
    """Number of distinct arrangements of a multiset."""
    if any(c < 0 for c in counts):
        raise ValueError('counts must be non-negative')
    total = sum(counts)
    result = factorial(total)
    for c in counts:
        result //= factorial(c)
    return result


# ---------------------------------------------------------------------------
# Median, convolution, and numerical recipes
# ---------------------------------------------------------------------------


def _median_of_sorted(values: List[Any]) -> Any:
    n = len(values)
    mid = n // 2
    if n % 2:
        return values[mid]
    return (values[mid - 1] + values[mid]) / 2


def _running_median_minheap_and_maxheap(iterator: Iterable[_T]) -> Iterator[_T]:
    """Non-windowed running median (heap implementation)."""
    low = []  # max-heap via negation
    high = []  # min-heap
    for value in iterator:
        if not low or value <= -low[0]:
            heappush(low, -value)
        else:
            heappush(high, value)
        if len(low) > len(high) + 1:
            heappush(high, -heappop(low))
        elif len(high) > len(low):
            heappush(low, -heappop(high))
        if len(low) == len(high):
            yield (-low[0] + high[0]) / 2
        else:
            yield -low[0]


def _running_median_minheap_only(iterator: Iterable[_T]) -> Iterator[_T]:
    """Backport of the non-windowed running median."""
    # Keeping two heaps is the clearest implementation and works on all
    # supported Python versions.
    return _running_median_minheap_and_maxheap(iterator)


def _running_median_windowed(iterator: Iterable[_T], maxlen: int) -> Iterator[_T]:
    """Yield the median of values in a sliding window."""
    if maxlen < 1:
        raise ValueError('maxlen must be positive')
    window = deque(maxlen=maxlen)
    ordered = []
    for value in iterator:
        if len(window) == maxlen:
            old = window[0]
            del ordered[bisect_left(ordered, old)]
        window.append(value)
        insort(ordered, value)
        yield _median_of_sorted(ordered)


def running_median(
    iterable: Iterable[_T], *, maxlen: Optional[int] = None
) -> Iterator[_T]:
    """Cumulative median of values seen so far or in a sliding window."""
    if maxlen is None:
        return _running_median_minheap_and_maxheap(iterable)
    return _running_median_windowed(iterable, maxlen)


def convolve(signal: Iterable[_T], kernel: Iterable[_T]) -> Iterator[_T]:
    """Discrete linear convolution of two iterables."""
    kernel = tuple(kernel)
    if not kernel:
        return
    n = len(kernel)
    signal_iter = iter(signal)
    try:
        first = next(signal_iter)
    except StopIteration:
        return
    # history[0] is the most recently seen signal item.
    history = deque(maxlen=n)
    for item in chain((first,), signal_iter, repeat(0, n - 1)):
        history.appendleft(item)
        yield sum(map(mul, history, kernel))


def before_and_after(
    predicate: Callable[[_T], Any], it: Iterable[_T]
) -> Tuple[Iterator[_T], Iterator[_T]]:
    """Return a takewhile iterator and a remainder iterator."""
    iterator = iter(it)
    transition = []

    def true_iterator() -> Iterator[_T]:
        for elem in iterator:
            if predicate(elem):
                yield elem
            else:
                transition.append(elem)
                return

    def remainder_iterator() -> Iterator[_T]:
        yield from transition
        yield from iterator

    return true_iterator(), remainder_iterator()


def _batched(
    iterable: Iterable[_T], n: int, *, strict: bool = False
) -> Iterator[Tuple[_T, ...]]:
    """Batch data into tuples of length *n*."""
    if n < 1:
        raise ValueError('n must be at least one')
    it = iter(iterable)
    while True:
        batch = tuple(islice(it, n))
        if not batch:
            return
        if strict and len(batch) != n:
            raise ValueError('batched(): incomplete batch')
        yield batch


batched = _batched


# ---------------------------------------------------------------------------
# Numerical transforms and linear algebra
# ---------------------------------------------------------------------------


def _complex_sumprod(v1: Iterable[complex], v2: Iterable[complex]) -> complex:
    """High precision sum of products for complex numbers."""
    real_parts = []
    imag_parts = []
    for a, b in zip(v1, v2):
        p = a * b
        real_parts.append(p.real)
        imag_parts.append(p.imag)
    return complex(math.fsum(real_parts), math.fsum(imag_parts))


def dft(xarr: Sequence[complex]) -> Iterator[complex]:
    """Yield the discrete Fourier transform of *xarr*."""
    N = len(xarr)
    roots = [
        complex(math.cos(-2 * math.pi * k / N), math.sin(-2 * math.pi * k / N))
        for k in range(N)
    ]
    for k in range(N):
        yield _complex_sumprod(xarr, (roots[(k * n) % N] for n in range(N)))


def idft(Xarr: Sequence[complex]) -> Iterator[complex]:
    """Yield the inverse discrete Fourier transform of *Xarr*."""
    N = len(Xarr)
    roots = [
        complex(math.cos(2 * math.pi * k / N), math.sin(2 * math.pi * k / N))
        for k in range(N)
    ]
    for k in range(N):
        yield _complex_sumprod(Xarr, (roots[(k * n) % N] for n in range(N))) / N


def polynomial_eval(coefficients: Sequence[_T], x: _T) -> _T:
    """Evaluate a polynomial at a specific value."""
    if not coefficients:
        return x * 0
    # Horner's method, keeping the input's numeric type.
    result = coefficients[0]
    for coefficient in coefficients[1:]:
        result = result * x + coefficient
    return result


def sum_of_squares(it: Iterable[_T]) -> _T:
    """Return the sum of the squares of the input values."""
    return sum(x * x for x in it)


def polynomial_derivative(coefficients: Sequence[_T]) -> List[_T]:
    """Compute the first derivative of a polynomial."""
    n = len(coefficients)
    return [coefficient * (n - i - 1) for i, coefficient in enumerate(coefficients[:-1])]


# ---------------------------------------------------------------------------
# Matrix helpers
# ---------------------------------------------------------------------------


def _is_scalar(value: Any, stringlike: Tuple[type, ...] = (str, bytes)) -> bool:
    """Scalars are bytes, strings, and non-iterables."""
    if isinstance(value, stringlike):
        return True
    try:
        iter(value)
    except TypeError:
        return True
    return False


def _flatten_tensor(tensor: Any) -> Iterator[Any]:
    """Depth-first iterator over scalars in a tensor."""
    if _is_scalar(tensor):
        yield tensor
        return
    for item in tensor:
        if _is_scalar(item):
            yield item
        else:
            yield from _flatten_tensor(item)


def reshape(matrix: Iterable[Iterable[_T]], shape: Union[int, Iterable[int]]) -> Iterator[Any]:
    """Change the shape of a *matrix*."""
    flat = iter(_flatten_tensor(matrix))
    if isinstance(shape, int):
        if shape <= 0:
            raise ValueError('shape must be positive')
        while True:
            row = tuple(islice(flat, shape))
            if not row:
                return
            yield row

    dims = tuple(shape)
    if not dims or any(d < 0 for d in dims):
        raise ValueError('shape must contain non-negative dimensions')

    if len(dims) == 1:
        for _ in range(dims[0]):
            try:
                yield next(flat)
            except StopIteration:
                return
        return

    def build(dimensions: Tuple[int, ...]) -> Tuple[Any, ...]:
        if len(dimensions) == 1:
            return tuple(next(flat) for _ in range(dimensions[0]))
        return tuple(build(dimensions[1:]) for _ in range(dimensions[0]))

    for _ in range(dims[0]):
        try:
            yield build(dims[1:])
        except StopIteration:
            return


def matmul(m1: Iterable[Iterable[_T]], m2: Iterable[Iterable[_T]]) -> Iterator[Tuple[_T, ...]]:
    """Multiply two matrices."""
    m2_columns = list(zip(*m2))
    for row in m1:
        yield tuple(sum(map(mul, row, column)) for column in m2_columns)


# ---------------------------------------------------------------------------
# Prime factorization and related utilities for ``more``
# ---------------------------------------------------------------------------


def _factor_pollard_seed(n: int, seed: int) -> int:
    """Deterministic Pollard-rho helper used internally in tests."""
    return _factor_pollard(n)


__all__ = [
    'take',
    'tabulate',
    'tail',
    'consume',
    'nth',
    'all_equal',
    'quantify',
    'padnone',
    'pad_none',
    'ncycles',
    'dotproduct',
    'flatten',
    'repeatfunc',
    'pairwise',
    'triplewise',
    'grouper',
    'roundrobin',
    'partition',
    'powerset',
    'unique_everseen',
    'unique_justseen',
    'iter_except',
    'first_true',
    'random_product',
    'random_permutation',
    'random_combination',
    'random_combination_with_replacement',
    'nth_combination',
    'sliding_window',
    'subslices',
    'polynomial_from_roots',
    'iter_index',
    'sieve',
    '_factor_trial',
    '_factor_pollard',
    '_shift_to_odd',
    '_strong_probable_prime',
    'is_prime',
    'factor',
    'totient',
    '_nth_prime_bounds',
    '_nth_prime_ub',
    'nth_prime',
    'loops',
    'multinomial',
    '_running_median_minheap_and_maxheap',
    '_running_median_minheap_only',
    '_running_median_windowed',
    'running_median',
    'convolve',
    'before_and_after',
    '_batched',
    'batched',
    '_sliding_window_islice',
    '_sliding_window_deque',
    '_complex_sumprod',
    'dft',
    'idft',
    'polynomial_eval',
    'sum_of_squares',
    'polynomial_derivative',
    '_is_scalar',
    '_flatten_tensor',
    'reshape',
    'matmul',
]
