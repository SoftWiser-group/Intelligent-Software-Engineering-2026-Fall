"""Numerical iterator recipes."""

import cmath
import math
import random
from bisect import bisect_left, insort
from collections import deque
from functools import lru_cache
from heapq import heappop, heappush
from itertools import islice
from operator import mul


def _running_median_minheap_only(iterator):
    lower, upper = [], []
    for item in iterator:
        if not lower or item <= -lower[0]:
            heappush(lower, -item)
        else:
            heappush(upper, item)
        if len(lower) > len(upper) + 1:
            heappush(upper, -heappop(lower))
        elif len(upper) > len(lower):
            heappush(lower, -heappop(upper))
        yield -lower[0] if len(lower) > len(upper) else (upper[0] - lower[0]) / 2


_running_median_minheap_and_maxheap = _running_median_minheap_only


def _running_median_windowed(iterator, maxlen):
    history, ordered = deque(), []
    for item in iterator:
        if len(history) == maxlen:
            ordered.pop(bisect_left(ordered, history.popleft()))
        history.append(item)
        insort(ordered, item)
        mid, odd = divmod(len(ordered), 2)
        yield ordered[mid] if odd else (ordered[mid - 1] + ordered[mid]) / 2


def running_median(iterable, *, maxlen=None):
    """Yield the median of each prefix or the most recent maxlen values."""
    if maxlen is None:
        return _running_median_minheap_only(iter(iterable))
    if not isinstance(maxlen, int) or maxlen <= 0:
        raise ValueError('maxlen must be a positive integer')
    return _running_median_windowed(iter(iterable), maxlen)


def sieve(n):
    if n <= 2:
        return
    flags = bytearray(b'\x01') * ((n - 2) // 2 + 1)
    yield 2
    for p in range(3, n, 2):
        if flags[p // 2]:
            yield p
            if p * p < n:
                start = p * p // 2
                flags[start::p] = bytes((len(flags) - 1 - start) // p + 1)


_primes_below_211 = tuple(sieve(211))
_perfect_tests = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
_private_randrange = random.SystemRandom().randrange


@lru_cache(maxsize=256)
def _shift_to_odd(n):
    if n <= 0:
        raise ValueError('expected a positive integer')
    s = (n & -n).bit_length() - 1
    return s, n >> s


def _strong_probable_prime(n, base):
    if n < 3 or not n % 2:
        return n == 2
    s, d = _shift_to_odd(n - 1)
    x = pow(base, d, n)
    if x in (1, n - 1):
        return True
    for _ in range(s - 1):
        x = x * x % n
        if x == n - 1:
            return True
    return False


def is_prime(n):
    if n < 2:
        return False
    for p in _primes_below_211:
        if n % p == 0:
            return n == p
    if not all(_strong_probable_prime(n, a) for a in _perfect_tests):
        return False
    return n < 10**24 or all(_strong_probable_prime(n, _private_randrange(2, n - 1))
                              for _ in range(65))


def _factor_pollard(n):
    c = 1
    while True:
        x = y = 2
        divisor = 1
        while divisor == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            divisor = math.gcd(abs(x - y), n)
        if divisor != n:
            return divisor
        c += 1


def _factor_trial(n):
    if n < 2:
        return
    for p in _primes_below_211:
        while n % p == 0:
            yield p
            n //= p
    if n > 1:
        yield n


def factor(n):
    for remainder in _factor_trial(n):
        if is_prime(remainder):
            yield remainder
        else:
            d = _factor_pollard(remainder)
            yield from sorted((*factor(d), *factor(remainder // d)))


def totient(n):
    result = n
    for p in set(factor(n)):
        result -= result // p
    return result


def _nth_prime_ub(n):
    if n <= 25:
        return n * 3.9 if n >= 6 else 3 * n
    return n * (math.log(n) + math.log(math.log(n)))


def _nth_prime_bounds(n):
    if n < 1:
        raise ValueError('prime index must be positive')
    if n < 6:
        p = _primes_below_211[n - 1]
        return p - 1, p + 1
    logn = math.log(n)
    loglog = math.log(logn)
    lower = n * (logn + loglog - 1)
    upper = _nth_prime_ub(n)
    if n >= 688383:
        upper = n * (logn + loglog - 1 + (loglog - 2) / logn)
    return math.floor(lower), math.ceil(upper) + 1


def nth_prime(n, *, approximate=False):
    if n < 0:
        raise ValueError('negative prime index')
    if n < len(_primes_below_211):
        return _primes_below_211[n]
    lower, upper = _nth_prime_bounds(n + 1)
    if approximate:
        p = (lower + upper) // 2 | 1
        while not is_prime(p):
            p += 2
        return p
    return next(islice(sieve(upper), n, None))


def multinomial(*counts):
    total = 0
    result = 1
    for count in counts:
        total += count
        result *= math.comb(total, count)
    return result


def dotproduct(vec1, vec2):
    return sum(map(mul, vec1, vec2))


def convolve(signal, kernel):
    weights = tuple(reversed(tuple(kernel)))
    if not weights:
        return
    history = deque([0] * len(weights), maxlen=len(weights))
    started = False
    for item in signal:
        started = True
        history.append(item)
        yield dotproduct(history, weights)
    if started:
        for _ in range(len(weights) - 1):
            history.append(0)
            yield dotproduct(history, weights)


def polynomial_from_roots(roots):
    result = [1]
    for root in roots:
        result = list(convolve(result, (1, -root)))
    return result


def polynomial_eval(coefficients, x):
    terms = [a * x ** i for i, a in enumerate(reversed(tuple(coefficients)))]
    return math.fsum(terms) if terms and all(isinstance(t, float) for t in terms) else sum(terms)


def polynomial_derivative(coefficients):
    coefs = tuple(coefficients)
    return [a * i for a, i in zip(coefs, range(len(coefs) - 1, 0, -1))]


def sum_of_squares(it):
    return sum(x * x for x in it)


def matmul(m1, m2):
    cols = tuple(zip(*m2))
    for row in m1:
        row = tuple(row)
        yield tuple(dotproduct(row, col) for col in cols)


def outer_product(func, xs, ys, *args, **kwargs):
    ys = tuple(ys)
    for x in xs:
        yield tuple(func(x, y, *args, **kwargs) for y in ys)


def _complex_sumprod(v1, v2):
    terms = list(map(mul, v1, v2))
    return complex(math.fsum(z.real for z in terms), math.fsum(z.imag for z in terms))


def _fourier(values, inverse):
    values = tuple(values)
    n = len(values)
    roots = [cmath.rect(1, (1 if inverse else -1) * math.tau * i / n) for i in range(n)]
    for k in range(n):
        z = _complex_sumprod(values, (roots[(j * k) % n] for j in range(n)))
        yield z / n if inverse else z


def dft(xarr):
    return _fourier(xarr, False)


def idft(Xarr):
    return _fourier(Xarr, True)
