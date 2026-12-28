"""Iterator recipes built on Python's standard library."""

from collections import deque
from functools import lru_cache
from heapq import heappop, heappush
from itertools import (
    chain, combinations, count, groupby, islice, repeat, starmap, tee,
    zip_longest,
)
from math import comb, gcd, isqrt
from operator import index as _index, mul
from random import Random, choice, sample as _random_sample

try:
    from itertools import pairwise
except ImportError:  # Python 3.9
    def pairwise(iterable):
        """Yield overlapping pairs of adjacent items."""
        source = iter(iterable)
        for previous in source:
            break
        else:
            return
        for item in source:
            yield previous, item
            previous = item


__all__ = [
    'all_equal', 'batched', 'before_and_after', 'convolve', 'dotproduct',
    'factor', 'first_true', 'grouper', 'is_prime', 'iter_except', 'iter_index',
    'loops', 'matmul', 'multinomial', 'ncycles', 'nth_combination', 'pad_none',
    'padnone', 'pairwise', 'partition', 'polynomial_derivative',
    'polynomial_eval', 'polynomial_from_roots', 'powerset', 'powerset_of_sets', 'quantify',
    'random_combination', 'random_combination_with_replacement',
    'random_permutation', 'random_product', 'repeatfunc', 'reshape', 'roundrobin',
    'running_median', 'sieve', 'sliding_window', 'subslices', 'sum_of_squares',
    'tabulate', 'take', 'totient', 'triplewise', 'unique_everseen',
    'unique_justseen', 'consume',
]


def take(n, iterable):
    """Return the first *n* items as a list, or all items if *n* is None."""
    return list(islice(iterable, n))


def consume(iterator, n=None):
    """Advance an iterator by *n* items or exhaust it if *n* is None."""
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def tabulate(function, start=0):
    """Map a function over consecutive integers starting at *start*."""
    return map(function, count(start))


def all_equal(iterable, key=None):
    """Test whether all items, or their keys, compare equal."""
    groups = groupby(iterable, key)
    return next(groups, None) is None or next(groups, None) is None


def quantify(iterable, pred=bool):
    """Count the items satisfying *pred*."""
    return sum(1 for _ in filter(pred, iterable))


def pad_none(iterable):
    """Yield the items, followed by None indefinitely."""
    return chain(iterable, repeat(None))


padnone = pad_none


def ncycles(iterable, n):
    """Repeat a finite iterable *n* times."""
    return chain.from_iterable(repeat(tuple(iterable), n))


def dotproduct(vec1, vec2):
    """Sum the products of corresponding items up to the shorter input."""
    return sum(map(mul, vec1, vec2))


def repeatfunc(func, times=None, *args):
    """Call *func* repeatedly with the supplied positional arguments."""
    arguments = repeat(args) if times is None else repeat(args, times)
    return starmap(func, arguments)


def partition(pred, iterable):
    """Return two iterators for false and true items, testing each item once."""
    pred = bool if pred is None else pred
    tests = ((bool(pred(item)), item) for item in iterable)
    false_items, true_items = tee(tests)
    return (
        (item for matches, item in false_items if not matches),
        (item for matches, item in true_items if matches),
    )


def _seen_before(value, seen, unhashable):
    try:
        if value in seen:
            return True
        if value in unhashable:
            return True
        seen.add(value)
    except TypeError:
        if value in unhashable or any(value is x or value == x for x in seen):
            return True
        unhashable.append(value)
    return False


def unique_everseen(iterable, key=None):
    """Yield first occurrences, preserving order, with optional keys."""
    seen, unhashable = set(), []
    for item in iterable:
        value = item if key is None else key(item)
        if not _seen_before(value, seen, unhashable):
            yield item


def unique_justseen(iterable, key=None):
    """Yield the first item from each run of equal items or keys."""
    return (next(group) for _, group in groupby(iterable, key))


def first_true(iterable, default=None, pred=None):
    """Return the first item satisfying *pred*, or *default*."""
    return next(filter(pred, iterable), default)


def iter_except(func, exception, first=None):
    """Repeat *func* until it raises *exception*."""
    try:
        if first is not None:
            yield first()
        while True:
            yield func()
    except exception:
        return


def grouper(iterable, n, incomplete='fill', fillvalue=None):
    """Yield *n*-tuples with optional filling, dropping, or strict checking."""
    iterators = [iter(iterable)] * n
    if incomplete == 'fill':
        return zip_longest(*iterators, fillvalue=fillvalue)
    if incomplete == 'ignore':
        return zip(*iterators)
    if incomplete == 'strict':
        return zip(*iterators, strict=True) if _HAS_STRICT_ZIP else _zip_strict(*iterators)
    raise ValueError("incomplete must be 'fill', 'ignore', or 'strict'")


try:
    zip(strict=True)
except TypeError:
    _HAS_STRICT_ZIP = False
else:
    _HAS_STRICT_ZIP = True


def _zip_strict(*iterables):
    if _HAS_STRICT_ZIP:
        return zip(*iterables, strict=True)

    def rows():
        missing = object()
        for row in zip_longest(*iterables, fillvalue=missing):
            if any(item is missing for item in row):
                raise ValueError('iterables have different lengths')
            yield row

    return rows()


def _batched(iterable, n, *, strict=False):
    """Batch items into tuples, optionally rejecting a short final batch."""
    n = _index(n)
    if n < 1:
        raise ValueError('n must be at least one')
    source = iter(iterable)

    def batches():
        while batch := tuple(islice(source, n)):
            if strict and len(batch) != n:
                raise ValueError('batched(): incomplete batch')
            yield batch

    return batches()


try:
    import sys as _sys
    if _sys.version_info < (3, 13):
        raise ImportError
    from itertools import batched
except ImportError:
    batched = _batched
else:
    _batched = batched


def roundrobin(*iterables):
    """Yield one item from each live iterable in turn until all are exhausted."""
    active = deque(map(iter, iterables))
    while active:
        source = active.popleft()
        try:
            item = next(source)
        except StopIteration:
            continue
        active.append(source)
        yield item


def powerset(iterable):
    """Yield tuples for every positional subset, ordered by size."""
    pool = tuple(iterable)
    return chain.from_iterable(combinations(pool, r) for r in range(len(pool) + 1))


def powerset_of_sets(iterable, *, baseset=set):
    """Yield all subsets of distinct input elements as sets or frozensets."""
    if baseset not in (set, frozenset):
        raise TypeError('baseset must be set or frozenset')
    pool = tuple(dict.fromkeys(iterable))
    return map(baseset, powerset(pool))


def random_product(*args, repeat=1):
    """Select one random item from every input pool, *repeat* times."""
    return tuple(map(choice, [tuple(pool) for pool in args] * repeat))


def random_permutation(iterable, r=None):
    """Return a random *r*-item permutation of the input."""
    pool = tuple(iterable)
    return tuple(_random_sample(pool, len(pool) if r is None else r))


def random_combination(iterable, r):
    """Return a random *r*-item subsequence without replacement."""
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(_random_sample(range(len(pool)), r)))


def random_combination_with_replacement(iterable, r):
    """Return a random subsequence obtained by sampling with replacement."""
    pool = tuple(iterable)
    indices = sorted(choice(range(len(pool))) for _ in range(r))
    return tuple(pool[i] for i in indices)


def _normalize_index(index, size):
    index = _index(index)
    if index < 0:
        index += size
    if not 0 <= index < size:
        raise IndexError('index out of range')
    return index


def _nth_combination_indices(n, r, index):
    size = comb(n, r)
    index = _normalize_index(index, size)
    start = 0
    for remaining in range(r, 0, -1):
        total = comb(n - start, remaining)
        lo, hi = start, n - remaining
        while lo < hi:
            middle = (lo + hi + 1) // 2
            if total - comb(n - middle, remaining) <= index:
                lo = middle
            else:
                hi = middle - 1
        index -= total - comb(n - lo, remaining)
        yield lo
        start = lo + 1


def nth_combination(iterable, r, index):
    """Find an indexed combination without generating its predecessors."""
    pool = tuple(iterable)
    r = _index(r)
    if not 0 <= r <= len(pool):
        raise ValueError('r must be between zero and the pool size')
    return tuple(pool[i] for i in _nth_combination_indices(len(pool), r, index))


def triplewise(iterable):
    """Yield overlapping triples of adjacent items."""
    return ((a, b, c) for (a, b), (_, c) in pairwise(pairwise(iterable)))


def _sliding_window_islice(iterable, n):
    copies = tee(iterable, n)
    return zip(*(islice(source, i, None) for i, source in enumerate(copies)))


def _sliding_window_deque(iterable, n):
    source = iter(iterable)
    window = deque(islice(source, n - 1), maxlen=n)
    for item in source:
        window.append(item)
        yield tuple(window)


def sliding_window(iterable, n):
    """Yield only full overlapping windows of positive width *n*."""
    n = _index(n)
    if n < 1:
        raise ValueError('n must be at least one')
    if n == 2:
        return pairwise(iterable)
    if n < 8:
        return _sliding_window_islice(iterable, n)
    return _sliding_window_deque(iterable, n)


def subslices(iterable):
    """Yield nonempty contiguous lists ordered by start and then end."""
    pool = list(iterable)
    for start in range(len(pool)):
        for end in range(start + 1, len(pool) + 1):
            yield pool[start:end]


def before_and_after(predicate, it):
    """Split at the first failed test, keeping that item in the remainder.

    Consume the first iterator before advancing the remainder.
    """
    source = iter(it)
    boundary = []

    def before():
        for item in source:
            if not predicate(item):
                boundary.append(item)
                return
            yield item

    return before(), chain(boundary, source)


def iter_index(iterable, value, start=0, stop=None):
    """Yield indices where *value* occurs in the given slice of the input."""
    start = _index(start)
    stop = None if stop is None else _index(stop)
    if isinstance(iterable, (list, tuple, str, bytes, bytearray, deque)):
        size = len(iterable)
        if start < 0:
            start = max(0, size + start)
        if stop is None:
            stop = size
        elif stop < 0:
            stop = max(0, size + stop)
        while start <= stop:
            try:
                start = iterable.index(value, start, stop)
            except ValueError:
                return
            yield start
            start += 1
    else:
        if isinstance(iterable, range):
            begin, end, _ = slice(start, stop).indices(len(iterable))
            try:
                position = iterable.index(value)
            except ValueError:
                return
            if begin <= position < end:
                yield position
            return
        for i, item in enumerate(islice(iterable, start, stop), start):
            if item is value or item == value:
                yield i


def convolve(signal, kernel):
    """Yield discrete linear convolution, consuming the signal lazily."""
    coefficients = tuple(reversed(tuple(kernel)))
    width = len(coefficients)
    if not width:
        return
    source = iter(signal)
    sentinel = object()
    first = next(source, sentinel)
    if first is sentinel:
        return
    window = deque(repeat(0, width), maxlen=width)
    for item in chain((first,), source, repeat(0, width - 1)):
        window.append(item)
        yield dotproduct(window, coefficients)


def polynomial_from_roots(roots):
    """Build descending-order polynomial coefficients from roots."""
    coefficients = [1]
    for root in roots:
        coefficients = list(convolve(coefficients, (1, -root)))
    return coefficients


def polynomial_eval(coefficients, x):
    """Evaluate a polynomial with descending-order coefficients."""
    coefficients = tuple(coefficients)
    if isinstance(x, (float, complex)) and all(
        isinstance(c, (int, float, complex)) for c in coefficients
    ):
        from math import fsum

        terms = [c * x**i for i, c in enumerate(reversed(coefficients))]
        try:
            real = fsum(term.real for term in terms)
            if isinstance(x, complex) or any(isinstance(c, complex) for c in coefficients):
                return complex(real, fsum(term.imag for term in terms))
            return real
        except (ValueError, OverflowError):
            return sum(terms)
    return sum(c * x**i for i, c in enumerate(reversed(coefficients)))


def sum_of_squares(it):
    """Return the sum of the squares of the input values."""
    return sum(value * value for value in it)


def polynomial_derivative(coefficients):
    """Return descending-order coefficients of the first derivative."""
    pool = list(coefficients)
    return [c * degree for c, degree in zip(pool, range(len(pool) - 1, 0, -1))]


def _is_scalar(value, stringlike=(str, bytes)):
    if stringlike is not None and isinstance(value, stringlike):
        return True
    try:
        iter(value)
    except TypeError:
        return True
    return False


def _flatten_tensor(tensor):
    """Walk arrays depth first, identifying a leaf by its first item."""
    pending = [iter((tensor,))]
    while pending:
        try:
            array = next(pending[-1])
        except StopIteration:
            pending.pop()
            continue
        source = iter(array)
        sentinel = object()
        first = next(source, sentinel)
        if first is sentinel:
            continue
        if _is_scalar(first):
            yield first
            yield from source
        else:
            pending.append(chain((first,), source))


def reshape(matrix, shape):
    """Flatten and rebuild a matrix or tensor up to the requested shape."""
    if isinstance(shape, int):
        return batched(chain.from_iterable(matrix), shape)
    dimensions = tuple(map(_index, shape))
    if any(size < 0 for size in dimensions):
        raise ValueError('dimensions must be nonnegative')
    if not dimensions:
        return iter(())
    values = _flatten_tensor(matrix)
    for size in reversed(dimensions[1:]):
        if size == 0:
            return iter(())
        values = batched(values, size)
    return islice(values, dimensions[0])


def matmul(m1, m2):
    """Yield rows of the matrix product as tuples."""
    columns = tuple(zip(*m2))
    for row in m1:
        row = tuple(row)
        yield tuple(dotproduct(row, column) for column in columns)


def sieve(n):
    """Yield primes smaller than *n* using an incremental sieve."""
    n = _index(n)
    if n > 2:
        yield 2
    composites = {}
    for candidate in range(3, n, 2):
        step = composites.pop(candidate, None)
        if step is None:
            yield candidate
            if candidate * candidate < n:
                composites[candidate * candidate] = 2 * candidate
        else:
            following = candidate + step
            while following in composites:
                following += step
            if following < n:
                composites[following] = step


_primes_below_211 = tuple(sieve(211))
_perfect_tests = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43)
_private_randrange = Random().randrange


@lru_cache(maxsize=128)
def _shift_to_odd(n):
    """Return the number of factors of two in *n* and its odd part."""
    if n == 0:
        raise ValueError('zero has no odd part')
    shifts = (n & -n).bit_length() - 1
    return shifts, n >> shifts


def _strong_probable_prime(n, base):
    if n < 4 or n % 2 == 0:
        return n in (2, 3)
    shifts, odd = _shift_to_odd(n - 1)
    residue = pow(base, odd, n)
    if residue in (1, n - 1):
        return True
    for _ in range(shifts - 1):
        residue = residue * residue % n
        if residue == n - 1:
            return True
        if residue == 1:
            return False
    return False


def is_prime(n):
    """Test primality with deterministic bases below 10**24."""
    n = _index(n)
    if n < 2:
        return False
    for prime in _primes_below_211:
        if n % prime == 0:
            return n == prime
        if prime * prime > n:
            return True
    if not all(_strong_probable_prime(n, base) for base in _perfect_tests):
        return False
    return n < 10**24 or all(
        _strong_probable_prime(n, _private_randrange(2, n - 1)) for _ in range(64)
    )


def _factor_pollard(n):
    """Find a nontrivial factor of an odd composite using Pollard's rho."""
    if n % 2 == 0:
        return 2
    for constant in count(1):
        x = y = 2
        divisor = 1
        while divisor == 1:
            x = (x * x + constant) % n
            y = (y * y + constant) % n
            y = (y * y + constant) % n
            divisor = gcd(abs(x - y), n)
        if divisor != n:
            return divisor


def _factor_trial(n):
    """Yield the prime factors of a positive integer by trial division."""
    if n < 1:
        raise ValueError('n must be positive')
    for divisor in chain((2,), count(3, 2)):
        if divisor * divisor > n:
            if n > 1:
                yield n
            return
        while n % divisor == 0:
            yield divisor
            n //= divisor


def factor(n):
    """Yield prime factors of a positive integer in ascending order."""
    n = _index(n)
    if n < 1:
        raise ValueError('n must be positive')
    for prime in _primes_below_211:
        while n % prime == 0:
            yield prime
            n //= prime
        if n == 1:
            return
    pending = [n]
    factors = []
    while pending:
        candidate = pending.pop()
        if is_prime(candidate):
            factors.append(candidate)
        else:
            divisor = _factor_pollard(candidate)
            pending.extend((divisor, candidate // divisor))
    yield from sorted(factors)


def totient(n):
    """Count the positive integers up to *n* that are coprime with *n*."""
    result = n = _index(n)
    for prime in unique_justseen(factor(n)):
        result -= result // prime
    return result


def loops(n):
    """Return an iterator with *n* identical placeholders for looping."""
    return repeat(None, n)


def multinomial(*counts):
    """Return the number of arrangements of a multiset with these counts."""
    result, total = 1, 0
    for size in counts:
        size = _index(size)
        if size < 0:
            raise ValueError('counts must be nonnegative')
        total += size
        result *= comb(total, size)
    return result


def _running_median_minheap_only(iterator):
    lower, upper = [], []
    for value in iterator:
        if upper and value >= upper[0]:
            heappush(upper, value)
        else:
            heappush(lower, -value)
        if len(lower) > len(upper) + 1:
            heappush(upper, -heappop(lower))
        elif len(upper) > len(lower) + 1:
            heappush(lower, -heappop(upper))
        if len(lower) == len(upper):
            yield (upper[0] - lower[0]) / 2
        else:
            yield -lower[0] if len(lower) > len(upper) else upper[0]


def _running_median_minheap_and_maxheap(iterator):
    try:
        from heapq import heappop_max, heappush_max
    except ImportError:
        yield from _running_median_minheap_only(iterator)
        return
    lower, upper = [], []
    for value in iterator:
        if upper and value >= upper[0]:
            heappush(upper, value)
        else:
            heappush_max(lower, value)
        if len(lower) > len(upper) + 1:
            heappush(upper, heappop_max(lower))
        elif len(upper) > len(lower) + 1:
            heappush_max(lower, heappop(upper))
        if len(lower) == len(upper):
            yield (upper[0] + lower[0]) / 2
        else:
            yield lower[0] if len(lower) > len(upper) else upper[0]


def _running_median_windowed(iterator, maxlen):
    from bisect import bisect_left, insort

    window, ordered = deque(), []
    for value in iterator:
        if len(window) == maxlen:
            old = window.popleft()
            ordered.pop(bisect_left(ordered, old))
        window.append(value)
        insort(ordered, value)
        middle = len(ordered) // 2
        if len(ordered) % 2:
            yield ordered[middle]
        else:
            yield (ordered[middle - 1] + ordered[middle]) / 2


def running_median(iterable, *, maxlen=None):
    """Yield the median at each position, optionally in a bounded window."""
    if maxlen is None:
        return _running_median_minheap_and_maxheap(iter(iterable))
    maxlen = _index(maxlen)
    if maxlen < 1:
        raise ValueError('maxlen must be positive')
    return _running_median_windowed(iter(iterable), maxlen)
