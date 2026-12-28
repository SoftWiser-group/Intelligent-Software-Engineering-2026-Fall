"""Number theory, vector operations and numerical sequences."""
import cmath
from collections import deque
from collections.abc import Sequence
from functools import lru_cache
from heapq import heappop, heappush
from itertools import chain, count, islice, repeat
from math import comb, floor, fsum, gcd, isqrt, log, pi
from operator import index, mul
from random import SystemRandom
from statistics import median

from ._common import _marker


def dotproduct(vec1, vec2):
    return sum(map(mul, vec1, vec2))


def sum_of_squares(it):
    return sum(x*x for x in it)


def convolve(signal, kernel):
    weights = tuple(reversed(tuple(kernel)))
    source = iter(signal)
    first = next(source, _marker)
    if not weights or first is _marker:
        return
    width = len(weights)
    window = deque(repeat(0, width-1), maxlen=width)
    for x in chain((first,), source, repeat(0, width-1)):
        window.append(x)
        yield dotproduct(window, weights)


def polynomial_from_roots(roots):
    coefficients = [1]
    for root in roots:
        coefficients = list(convolve(coefficients, (1, -root)))
    return coefficients


def polynomial_eval(coefficients, x):
    coefficients = tuple(coefficients)
    terms = (c * x**i for i, c in enumerate(reversed(coefficients)))
    return fsum(terms) if isinstance(x, float) and all(isinstance(c, (int, float)) for c in coefficients) else sum(terms)


def polynomial_derivative(coefficients):
    coefficients = tuple(coefficients)
    return [c * (len(coefficients) - i - 1) for i, c in enumerate(coefficients[:-1])]


def matmul(m1, m2):
    columns = tuple(zip(*m2))
    for row in m1:
        row = tuple(row)
        yield tuple(dotproduct(row, col) for col in columns)


def outer_product(func, xs, ys, *args, **kwargs):
    ys = tuple(ys)
    for x in xs:
        yield tuple(func(x, y, *args, **kwargs) for y in ys)


def _complex_sumprod(v1, v2):
    terms = [a*b for a, b in zip(v1, v2)]
    return complex(fsum(t.real for t in terms), fsum(t.imag for t in terms))


def _fourier(vector, sign):
    data = tuple(vector)
    n = len(data)
    roots = [cmath.exp(sign * 2j*pi*i/n) for i in range(n)]
    for k in range(n):
        value = _complex_sumprod(data, (roots[k*i % n] for i in range(n)))
        yield value if sign < 0 else value / n


def dft(xarr):
    return _fourier(xarr, -1)


def idft(Xarr):
    return _fourier(Xarr, 1)


def multinomial(*counts):
    total, value = 0, 1
    for n in counts:
        total += n
        value *= comb(total, n)
    return value


def sieve(n):
    if n < 3:
        return
    yield 2
    flags = bytearray(b'\x01') * (n // 2)
    for p in range(3, isqrt(n-1) + 1, 2):
        if flags[p//2]:
            start = p*p//2
            flags[start::p] = bytes((len(flags)-1-start)//p + 1)
    for i in range(1, len(flags)):
        if flags[i]:
            yield 2*i+1


_primes_below_211 = tuple(sieve(211))
_perfect_tests = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
_private_randrange = SystemRandom().randrange


@lru_cache(maxsize=128)
def _shift_to_odd(n):
    if n <= 0:
        raise ValueError('expected a positive integer')
    shift = (n & -n).bit_length() - 1
    return shift, n >> shift


def _strong_probable_prime(n, base):
    if n < 3 or not n % 2:
        return n == 2
    if base % n == 0:
        return True
    s, d = _shift_to_odd(n - 1)
    value = pow(base, d, n)
    if value in (1, n - 1):
        return True
    for _ in range(1, s):
        value = value*value % n
        if value == n-1:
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
    return n < 10**24 or all(_strong_probable_prime(n, _private_randrange(2, n-1)) for _ in range(65))


def _factor_pollard(n):
    if n % 2 == 0:
        return 2
    for c in count(1):
        x = y = 2
        divisor = 1
        while divisor == 1:
            x = (x*x+c) % n
            y = (y*y+c) % n
            y = (y*y+c) % n
            divisor = gcd(abs(x-y), n)
        if divisor < n:
            return divisor


def _factor_trial(n):
    if n < 1:
        return
    for p in _primes_below_211:
        while n % p == 0:
            yield p
            n //= p
    if n > 1:
        yield n


def factor(n):
    def split(value):
        if is_prime(value):
            yield value
        else:
            divisor = _factor_pollard(value)
            yield from split(divisor)
            yield from split(value // divisor)
    for value in _factor_trial(n):
        if value < 211:
            yield value
        else:
            yield from sorted(split(value))


def totient(n):
    if n < 1:
        raise ValueError('expected a positive integer')
    value = n
    for p in set(factor(n)):
        value -= value // p
    return value


def _nth_prime_bounds(n):
    if n < 1:
        raise ValueError('prime ordinal must be positive')
    if n <= len(_primes_below_211):
        p = _primes_below_211[n-1]
        return p-1, p+1
    a = log(n)
    b = log(a)
    lower = n * (a + b - 1)
    upper = n * (a + b) if n < 688383 else n * (a + b - 1 + (b - 2)/a)
    return floor(lower), int(upper) + 1


def _nth_prime_ub(n):
    if 1 <= n <= 25:
        return 3.9*n
    return float(_nth_prime_bounds(n)[1])


def nth_prime(n, *, approximate=False):
    low, high = _nth_prime_bounds(n + 1)
    if approximate:
        return next(filter(is_prime, count((low + high)//2)))
    return next(islice(sieve(high), n, None))


def _running_median_minheap_only(iterator):
    lower, upper = [], []
    for x in iterator:
        if not lower or x <= -lower[0]:
            heappush(lower, -x)
        else:
            heappush(upper, x)
        if len(lower) > len(upper) + 1:
            heappush(upper, -heappop(lower))
        elif len(upper) > len(lower):
            heappush(lower, -heappop(upper))
        yield (upper[0] - lower[0])/2 if len(lower) == len(upper) else -lower[0]


_running_median_minheap_and_maxheap = _running_median_minheap_only


def _running_median_windowed(iterator, maxlen):
    if maxlen < 1:
        raise ValueError('maxlen must be positive')
    window = deque(maxlen=maxlen)
    for x in iterator:
        window.append(x)
        yield median(window)


def running_median(iterable, *, maxlen=None):
    if maxlen is None:
        return _running_median_minheap_only(iterable)
    return _running_median_windowed(iterable, maxlen)


class numeric_range(Sequence):
    """Half-open arithmetic progression with an arbitrary numeric step."""
    def __init__(self, *args):
        if len(args) == 1:
            self._stop = args[0]
            self._start = type(self._stop)(0)
            self._step = type(self._stop)(1)
        elif len(args) in (2, 3):
            self._start, self._stop = args[:2]
            self._step = args[2] if len(args) == 3 else type(self._start)(1)
        else:
            raise TypeError('expected one to three arguments')
        self._zero = self._step * 0
        if self._step == self._zero:
            raise ValueError('step must be nonzero')

    start = property(lambda self: self._start)
    stop = property(lambda self: self._stop)
    step = property(lambda self: self._step)

    def __len__(self):
        if (self.step > self._zero and self.start >= self.stop) or (self.step < self._zero and self.start <= self.stop):
            return 0
        quotient, remainder = divmod(self.stop - self.start, self.step)
        return int(quotient) + bool(remainder)

    def __getitem__(self, key):
        if isinstance(key, slice):
            a, b, stride = key.indices(len(self))
            return type(self)(self.start + self.step*a, self.start + self.step*b, self.step*stride)
        i = index(key)
        size = len(self)
        if i < 0:
            i += size
        if not 0 <= i < size:
            raise IndexError(key)
        return self.start + self.step*i

    def __iter__(self):
        return (self.start + self.step*i for i in range(len(self)))

    def __eq__(self, other):
        if not isinstance(other, numeric_range):
            return NotImplemented
        return self._identity() == other._identity()

    def _identity(self):
        size = len(self)
        return size, self.start if size else None, self.step if size > 1 else None

    def __hash__(self):
        return hash(self._identity())

    def __reduce__(self):
        return type(self), (self.start, self.stop, self.step)

    def __repr__(self):
        return f'numeric_range({self.start!r}, {self.stop!r}, {self.step!r})'
