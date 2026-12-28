"""Prime generation, primality testing, and prime factorization."""

from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache
from math import gcd, isqrt, log
from operator import index
from random import SystemRandom

__all__ = ['factor', 'is_prime', 'nth_prime', 'sieve', 'totient']


def sieve(n: int) -> Iterator[int]:
    """Yield primes below *n*, incrementally removing odd composites."""
    n = index(n)
    if n <= 2:
        return
    yield 2
    pending: dict[int, list[int]] = {}
    for candidate in range(3, n, 2):
        strides = pending.pop(candidate, None)
        if strides is None:
            yield candidate
            if candidate * candidate < n:
                pending[candidate * candidate] = [2 * candidate]
        else:
            for stride in strides:
                composite = candidate + stride
                if composite < n:
                    pending.setdefault(composite, []).append(stride)


_primes_below_211 = tuple(sieve(211))
_perfect_tests = (
    (1 << 64, (2, 325, 9375, 28178, 450775, 9780504, 1795265022)),
    (3317044064679887385961981, _primes_below_211[:13]),
)
_private_randrange = SystemRandom().randrange


@lru_cache(maxsize=128)
def _shift_to_odd(n: int) -> tuple[int, int]:
    """Return ``(s, d)`` such that ``n == 2**s * d`` for odd ``d``."""
    if not n:
        raise ValueError('zero has no odd component')
    s = (n & -n).bit_length() - 1
    return s, n >> s


def _strong_probable_prime(n: int, base: int) -> bool:
    """Perform a single strong Miller–Rabin test."""
    if n < 3 or n % 2 == 0:
        return n == 2
    base %= n
    if base in (0, 1):
        return True
    s, d = _shift_to_odd(n - 1)
    power = pow(base, d, n)
    if power in (1, n - 1):
        return True
    for _ in range(s - 1):
        power = power * power % n
        if power == n - 1:
            return True
        if power == 1:
            return False
    return False


def is_prime(n: int) -> bool:
    """Test primality, deterministically below 10**24."""
    n = index(n)
    if n < 2:
        return False
    for prime in _primes_below_211:
        if n % prime == 0:
            return n == prime
        if prime * prime > n:
            return True
    for limit, bases in _perfect_tests:
        if n < limit:
            return all(_strong_probable_prime(n, base) for base in bases)
    return all(_strong_probable_prime(n, _private_randrange(2, n - 1)) for _ in range(64))


def _factor_trial(n: int) -> Iterator[int]:
    """Factor a positive integer by trial division."""
    if n < 1:
        raise ValueError('n must be positive')
    while n % 2 == 0:
        n //= 2
        yield 2
    trial = 3
    while trial * trial <= n:
        while n % trial == 0:
            n //= trial
            yield trial
        trial += 2
    if n > 1:
        yield n


def _factor_pollard(n: int) -> int:
    """Find a nontrivial factor of a composite integer using Pollard's rho."""
    if n < 4 or is_prime(n):
        raise ValueError('n must be composite')
    if n % 2 == 0:
        return 2
    constant = 1
    while True:
        tortoise = hare = 2
        divisor = 1
        while divisor == 1:
            tortoise = (tortoise * tortoise + constant) % n
            hare = (hare * hare + constant) % n
            hare = (hare * hare + constant) % n
            divisor = gcd(tortoise - hare, n)
        if divisor != n:
            return divisor
        constant += 1


def factor(n: int) -> Iterator[int]:
    """Yield the prime factors of *n* in ascending order, with multiplicity."""
    n = index(n)
    if n < 1:
        raise ValueError('n must be positive')
    for prime in _primes_below_211:
        if prime * prime > n:
            if n > 1:
                yield n
            return
        while n % prime == 0:
            yield prime
            n //= prime
    if n == 1:
        return
    pending = [n]
    large_factors = []
    while pending:
        value = pending.pop()
        if is_prime(value):
            large_factors.append(value)
        else:
            divisor = _factor_pollard(value)
            pending.extend((divisor, value // divisor))
    yield from sorted(large_factors)


def totient(n: int) -> int:
    """Count the positive integers at most *n* that are coprime with *n*."""
    n = index(n)
    result = n
    previous = None
    for prime in factor(n):
        if prime != previous:
            result -= result // prime
            previous = prime
    return result


def _nth_prime_ub(n: int) -> float:
    """Return an upper bound on the one-based *n*th prime."""
    if n < 1:
        raise ValueError('n must be positive')
    if n < 26:
        return 3.9 * n
    lnn = log(n)
    lln = log(lnn)
    if n >= 688_383:
        return n * (lnn + lln - 1 + (lln - 2) / lnn)
    return n * (lnn + lln)


def _nth_prime_bounds(n: int) -> tuple[float, float]:
    """Return strict lower and upper bounds on the one-based *n*th prime."""
    upper = _nth_prime_ub(n)
    if n < 6:
        return float(_primes_below_211[n - 1] - 1), upper
    lnn = log(n)
    lln = log(lnn)
    lower = n * (lnn + lln - 1)
    if n >= 688_383:
        lower += n * (lln - 2.1) / lnn
    return lower, upper


def _segmented_prime(n: int, upper: int) -> int:
    """Find the zero-based *n*th prime in fixed-size odd-only segments."""
    if n == 0:
        return 2
    base = tuple(p for p in sieve(isqrt(upper) + 1) if p != 2)
    stride = 1 << 17
    for low in range(3, upper + 1, stride):
        high = min(low + stride, upper + 1)
        flags = bytearray(b'\x01') * ((high - low + 1) // 2)
        for prime in base:
            square = prime * prime
            if square >= high:
                break
            first = max(square, ((low + prime - 1) // prime) * prime)
            if first % 2 == 0:
                first += prime
            offset = (first - low) // 2
            count = (len(flags) - 1 - offset) // prime + 1
            flags[offset::prime] = b'\x00' * count
        count = flags.count(1)
        if n > count:
            n -= count
            continue
        offset = -1
        for _ in range(n):
            offset = flags.index(1, offset + 1)
        return low + 2 * offset
    raise ArithmeticError('prime bound was too small')


def nth_prime(n: int, *, approximate: bool = False) -> int:
    """Return the zero-based *n*th prime, or a nearby prime if requested."""
    n = index(n)
    if n < 0:
        raise ValueError('n must be nonnegative')
    if n < len(_primes_below_211):
        return _primes_below_211[n]
    _, upper = _nth_prime_bounds(n + 1)
    if approximate:
        # Average consecutive terms of the asymptotic approximation and
        # find the next prime. This avoids enumerating any preceding primes.
        lnn = log(n + 1)
        lln = log(lnn)
        guess = int((n + 1) * (lnn + lln - 1 + (lln - 2) / (2 * lnn)))
        candidate = max(3, guess | 1)
        while not is_prime(candidate):
            candidate += 2
        return candidate
    return _segmented_prime(n, int(upper) + 1)
