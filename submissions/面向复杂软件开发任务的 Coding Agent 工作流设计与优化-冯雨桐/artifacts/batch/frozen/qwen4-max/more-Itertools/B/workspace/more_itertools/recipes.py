"""Iterator recipes taken from the itertools documentation and the standard
recipe collection. These are the building blocks used by :mod:`more_itertools.more`.
"""

from bisect import bisect_left, insort
from collections import deque
from functools import lru_cache, reduce
from heapq import heappop, heappush
from itertools import (
    chain,
    combinations,
    count,
    cycle,
    groupby,
    islice,
    repeat,
    starmap,
    tee,
    zip_longest,
)
from math import comb, gcd, log, ceil
from operator import itemgetter, mul, neg
from random import choice, randrange, sample, shuffle
from sys import version_info

__all__ = [
    'all_equal',
    'batched',
    'before_and_after',
    'consume',
    'convolve',
    'dotproduct',
    'factor',
    'first_true',
    'flatten',
    'grouper',
    'is_prime',
    'iter_except',
    'iter_index',
    'loops',
    'matmul',
    'multinomial',
    'ncycles',
    'nth',
    'nth_combination',
    'pad_none',
    'padnone',
    'partition',
    'polynomial_derivative',
    'polynomial_eval',
    'polynomial_from_roots',
    'powerset',
    'prepend',
    'quantify',
    'random_combination',
    'random_combination_with_replacement',
    'random_derangement',
    'random_permutation',
    'random_product',
    'repeatfunc',
    'reshape',
    'roundrobin',
    'running_median',
    'sieve',
    'sliding_window',
    'subslices',
    'sum_of_squares',
    'tabulate',
    'tail',
    'take',
    'totient',
    'triplewise',
    'unique_everseen',
    'unique_justseen',
]

_marker = object()


def take(n, iterable):
    """Return first *n* items of the iterable as a list.

        >>> take(3, range(10))
        [0, 1, 2]

    If there are fewer than *n* items in the iterable, all of them are
    returned.

        >>> take(10, range(3))
        [0, 1, 2]
    """
    return list(islice(iterable, n))


def tabulate(function, start=0):
    """Return an iterator over the results of ``func(start)``,
    ``func(start + 1)``, ``func(start + 2)``...

        >>> square = lambda x: x ** 2
        >>> iterator = tabulate(square, -3)
        >>> take(4, iterator)
        [9, 4, 1, 0]
    """
    return map(function, count(start))


def tail(n, iterable):
    """Return an iterator over the last *n* items of *iterable*.

        >>> t = tail(3, 'ABCDEFG')
        >>> list(t)
        ['E', 'F', 'G']
    """
    return iter(deque(iterable, maxlen=n))


def consume(iterator, n=None):
    """Advance *iterator* by *n* steps. If *n* is ``None``, consume it
    entirely.

        >>> it = iter(range(10))
        >>> consume(it, 3)
        >>> next(it)
        3
    """
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def nth(iterable, n, default=None):
    """Returns the nth item or a default value.

        >>> l = [1, 2, 3]
        >>> nth(l, 2)
        3
        >>> nth(l, 3, "zebra")
        'zebra'
    """
    return next(islice(iterable, n, None), default)


def all_equal(iterable, key=None):
    """Returns ``True`` if all the elements are equal to each other.

        >>> all_equal('aaaa')
        True
        >>> all_equal('aaab')
        False

    A function that accepts a single argument and returns a transformed
    version of each input item can be specified with *key*:

        >>> all_equal('AaaA', key=str.casefold)
        True
        >>> all_equal([1, 2, 3], key=lambda x: x < 10)
        True
    """
    return len(list(take(2, groupby(iterable, key)))) <= 1


def quantify(iterable, pred=bool):
    """Return how many times the predicate is true.

        >>> quantify([True, False, True])
        2
    """
    return sum(map(pred, iterable))


def pad_none(iterable):
    """Returns the sequence of elements and then returns ``None``
    indefinitely.

        >>> take(5, pad_none(range(3)))
        [0, 1, 2, None, None]

    Useful for emulating the behavior of the built-in :func:`map` function.
    """
    return chain(iterable, repeat(None))


padnone = pad_none


def ncycles(iterable, n):
    """Returns the sequence elements *n* times.

        >>> list(ncycles(["a", "b"], 3))
        ['a', 'b', 'a', 'b', 'a', 'b']
    """
    return chain.from_iterable(repeat(tuple(iterable), n))


def dotproduct(vec1, vec2):
    """Returns the dot product of the two iterables.

        >>> dotproduct([10, 15, 12], [0.65, 0.80, 1.25])
        33.5

    In Python 3.12 and later, use ``math.sumprod()`` instead.
    """
    return sum(map(mul, vec1, vec2))


def repeatfunc(func, times=None, *args):
    """Call *func* with *args* repeatedly, returning an iterable over the
    results.

    If *times* is specified, the iterable will terminate after that many
    repetitions:

        >>> from operator import add
        >>> list(repeatfunc(add, 4, 3, 5))
        [8, 8, 8, 8]

    If *times* is ``None`` the iterable will not terminate.
    """
    if times is None:
        return starmap(func, repeat(args))
    return starmap(func, repeat(args, times))


def grouper(iterable, n, incomplete='fill', fillvalue=None):
    """Group elements from *iterable* into fixed-length groups of length *n*.

        >>> list(grouper('ABCDEF', 3))
        [('A', 'B', 'C'), ('D', 'E', 'F')]

    The keyword arguments *incomplete* and *fillvalue* control what happens
    for iterables whose length is not a multiple of *n*.

    When *incomplete* is `'fill'`, the last group will contain instances of
    *fillvalue*.

        >>> list(grouper('ABCDEFG', 3, incomplete='fill', fillvalue='x'))
        [('A', 'B', 'C'), ('D', 'E', 'F'), ('G', 'x', 'x')]

    When *incomplete* is `'ignore'`, the last group will not be emitted.

        >>> list(grouper('ABCDEFG', 3, incomplete='ignore', fillvalue='x'))
        [('A', 'B', 'C'), ('D', 'E', 'F')]

    When *incomplete* is `'strict'`, a ``ValueError`` will be raised.
    """
    iterator = iter(iterable)
    while True:
        chunk = list(islice(iterator, n))
        if not chunk:
            return
        if len(chunk) == n:
            yield tuple(chunk)
        elif incomplete == 'fill':
            yield tuple(chain(chunk, repeat(fillvalue, n - len(chunk))))
        elif incomplete == 'ignore':
            return
        elif incomplete == 'strict':
            raise ValueError('grouper: incomplete group')
        else:
            raise ValueError(
                "grouper: incomplete must be 'fill', 'ignore', or 'strict'"
            )


def roundrobin(*iterables):
    """Visit input iterables in a cycle until each is exhausted.

        >>> list(roundrobin('ABC', 'D', 'EF'))
        ['A', 'D', 'E', 'B', 'F', 'C']

    This function produces the same output as :func:`interleave_longest`,
    but may perform better for some inputs.
    """
    pending = len(iterables)
    nexts = cycle(iter(it).__next__ for it in iterables)
    while pending:
        try:
            for next_ in nexts:
                yield next_()
        except StopIteration:
            pending -= 1
            nexts = cycle(islice(nexts, pending))


def partition(pred, iterable):
    """Returns a 2-tuple of iterables derived from the input iterable.
    The first yields the items that have ``pred(item) == False``.
    The second yields the items that have ``pred(item) == True``.

        >>> is_odd = lambda x: x % 2 != 0
        >>> iterable = range(10)
        >>> even_items, odd_items = partition(is_odd, iterable)
        >>> list(even_items), list(odd_items)
        ([0, 2, 4, 6, 8], [1, 3, 5, 7, 9])

    If *pred* is None, :func:`bool` is used.
    """
    if pred is None:
        pred = bool
    t1, t2 = tee(iterable)
    return (x for x in t1 if not pred(x)), (x for x in t2 if pred(x))


def powerset(iterable):
    """Yields all possible subsets of the iterable.

        >>> list(powerset([1, 2, 3]))
        [(), (1,), (2,), (3,), (1, 2), (1, 3), (2, 3), (1, 2, 3)]

    :func:`powerset` will operate on iterables that aren't :class:`set`
    instances, so repeated elements in the input will produce repeated
    elements in the output.
    """
    s = list(iterable)
    return chain.from_iterable(combinations(s, r) for r in range(len(s) + 1))


def unique_everseen(iterable, key=None):
    """Yield unique elements, preserving order.

        >>> list(unique_everseen('AAAABBBCCDAABBB'))
        ['A', 'B', 'C', 'D']
        >>> list(unique_everseen('ABBCcAD', str.lower))
        ['A', 'B', 'C', 'D']

    Sequences with a mix of hashable and unhashable items can be used.
    The function will be slower (i.e., `O(n^2)`) for unhashable items.
    """
    seenset = set()
    seenset_add = seenset.add
    seenlist = []
    seenlist_add = seenlist.append
    use_key = key is not None

    for element in iterable:
        k = key(element) if use_key else element
        try:
            if k not in seenset:
                seenset_add(k)
                yield element
        except TypeError:
            if k not in seenlist:
                seenlist_add(k)
                yield element


def unique_justseen(iterable, key=None):
    """Yields elements in order, ignoring serial duplicates.

        >>> list(unique_justseen('AAAABBBCCDAABBB'))
        ['A', 'B', 'C', 'D', 'A', 'B']
        >>> list(unique_justseen('ABBCcAD', str.lower))
        ['A', 'B', 'C', 'A', 'D']
    """
    return map(next, map(itemgetter(1), groupby(iterable, key)))


def iter_except(func, exception, first=None):
    """Yields results from a function repeatedly until an exception is raised.

    Converts a call-until-exception interface to an iterator interface.
    Like ``iter(func, sentinel)``, but uses an exception instead of a
    sentinel to end the loop.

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
    """Returns the first true value in the iterable.

    If no true value is found, returns *default*.

    If *pred* is not None, returns the first item for which
    ``pred(item) == True``.

        >>> first_true(range(10))
        1
        >>> first_true(range(10), pred=lambda x: x > 5)
        6
        >>> first_true(range(10), default='missing', pred=lambda x: x > 9)
        'missing'
    """
    return next(filter(pred, iterable), default)


def random_product(*args, repeat=1):
    """Draw an item at random from each of the input iterables.

    If *repeat* is provided as a keyword argument, that many items will be
    drawn from each iterable.

    This is equivalent to taking a random selection from
    ``itertools.product(*args, repeat=repeat)``.
    """
    pools = [tuple(pool) for pool in args] * repeat
    return tuple(choice(pool) for pool in pools)


def random_permutation(iterable, r=None):
    """Return a random *r* length permutation of the elements in *iterable*.

    If *r* is not specified or is ``None``, then *r* defaults to the length
    of *iterable*.

    This is equivalent to taking a random selection from
    ``itertools.permutations(iterable, r)``.
    """
    pool = tuple(iterable)
    n = len(pool)
    r = n if r is None else r
    return tuple(sample(pool, r))


def random_combination(iterable, r):
    """Return a random *r* length subsequence of the elements in *iterable*.

    This is equivalent to taking a random selection from
    ``itertools.combinations(iterable, r)``.
    """
    pool = tuple(iterable)
    n = len(pool)
    indices = sorted(sample(range(n), r))
    return tuple(pool[i] for i in indices)


def random_combination_with_replacement(iterable, r):
    """Return a random *r* length subsequence of elements in *iterable*,
    allowing individual elements to be repeated.

    This is equivalent to taking a random selection from
    ``itertools.combinations_with_replacement(iterable, r)``.
    """
    pool = tuple(iterable)
    n = len(pool)
    indices = sorted(randrange(n) for i in range(r))
    return tuple(pool[i] for i in indices)


def nth_combination(iterable, r, index):
    """Equivalent to ``list(combinations(iterable, r))[index]``.

    The subsequences of *iterable* that are of length *r* can be ordered
    lexicographically. :func:`nth_combination` computes the subsequence at
    sort position *index* directly, without computing the previous
    subsequences.

        >>> nth_combination(range(5), 3, 5)
        (0, 3, 4)

    ``ValueError`` will be raised if *r* is negative or greater than the
    length of *iterable*. ``IndexError`` will be raised if the given *index*
    is invalid.
    """
    pool = tuple(iterable)
    n = len(pool)
    if (r < 0) or (r > n):
        raise ValueError
    c = 1
    k = min(r, n - r)
    for i in range(1, k + 1):
        c = c * (n - k + i) // i
    if index < 0:
        index += c
    if (index < 0) or (index >= c):
        raise IndexError
    result = []
    while r:
        c, n, r = c * r // n, n - 1, r - 1
        while index >= c:
            index -= c
            c, n = c * (n - r) // n, n - 1
        result.append(pool[-1 - n])
    return tuple(result)


def prepend(value, iterator):
    """Yield *value*, followed by the elements in *iterator*.

        >>> value = '0'
        >>> iterator = ['1', '2', '3']
        >>> list(prepend(value, iterator))
        ['0', '1', '2', '3']
    """
    return chain([value], iterator)


def triplewise(iterable):
    """Return overlapping triplets from *iterable*.

        >>> list(triplewise('ABCDE'))
        [('A', 'B', 'C'), ('B', 'C', 'D'), ('C', 'D', 'E')]
    """
    # This deviates from the itertools documentation recipe - see
    # https://github.com/more-itertools/more-itertools/issues/889
    for (a, _), (b, c) in pairwise(pairwise(iterable)):
        yield a, b, c


if version_info >= (3, 10):
    from itertools import pairwise as _pairwise

    def pairwise(iterable):
        """Return successive overlapping pairs taken from the input iterable.

            >>> list(pairwise('ABCD'))
            [('A', 'B'), ('B', 'C'), ('C', 'D')]
        """
        return _pairwise(iterable)

else:  # pragma: no cover

    def pairwise(iterable):
        """Return successive overlapping pairs taken from the input iterable.

            >>> list(pairwise('ABCD'))
            [('A', 'B'), ('B', 'C'), ('C', 'D')]
        """
        a, b = tee(iterable)
        next(b, None)
        return zip(a, b)


__all__.append('pairwise')


def _sliding_window_islice(iterable, n):
    """Fast path for small, non-zero values of n."""
    iterators = tee(iterable, n)
    iterators = [islice(it, i, None) for i, it in enumerate(iterators)]
    yield from zip(*iterators)


def _sliding_window_deque(iterable, n):
    """Normal path for other values of n."""
    iterator = iter(iterable)
    window = deque(islice(iterator, n - 1), maxlen=n)
    for x in iterator:
        window.append(x)
        yield tuple(window)


def sliding_window(iterable, n):
    """Return a sliding window of width *n* over *iterable*.

        >>> list(sliding_window(range(6), 4))
        [(0, 1, 2, 3), (1, 2, 3, 4), (2, 3, 4, 5)]

    If *iterable* has fewer than *n* items, then nothing is yielded:

        >>> list(sliding_window(range(3), 4))
        []

    For a variant with more features, see :func:`windowed`.
    """
    if n < 1:
        raise ValueError('n should be at least 1')
    if n == 1:
        yield from ((x,) for x in iterable)
        return
    if n <= 20:
        yield from _sliding_window_islice(iterable, n)
    else:
        yield from _sliding_window_deque(iterable, n)


def _batched(iterable, n, *, strict=False):
    """Batch data into tuples of length *n*. If the number of items in
    *iterable* is not divisible by *n*:

    * The last batch will be shorter if *strict* is ``False``.
    * ``ValueError`` will be raised if *strict* is ``True``.

        >>> list(batched('ABCDEFG', 3))
        [('A', 'B', 'C'), ('D', 'E', 'F'), ('G',)]

    On Python 3.13 and above, this is an alias for
    :func:`itertools.batched`.
    """
    if n < 1:
        raise ValueError('n must be at least one')
    iterator = iter(iterable)
    while True:
        batch = tuple(islice(iterator, n))
        if not batch:
            return
        if strict and len(batch) != n:
            raise ValueError('batched(): incomplete batch')
        yield batch


if version_info >= (3, 13):  # pragma: no cover
    from itertools import batched
else:
    batched = _batched

__all__.append('_batched')


def sieve(n):
    """Yield the primes less than n.

        >>> list(sieve(30))
        [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    """
    # This implementation comes from an older version of the itertools
    # documentation.  The newer implementation is easier to read but is
    # less lazy.
    if n > 2:
        yield 2
    data = {}
    for i in range(3, n, 2):
        step = data.pop(i, None)
        if step is None:
            yield i
            data[i * i] = 2 * i
        else:
            x = i + step
            while x in data:
                x += step
            data[x] = step


def flatten(listOfLists):
    """Return an iterator flattening one level of nesting in a list of lists.

        >>> list(flatten([[0, 1], [2, 3]]))
        [0, 1, 2, 3]

    See also :func:`collapse`, which can handle multiple levels of nesting.
    """
    return chain.from_iterable(listOfLists)


def before_and_after(predicate, it):
    """A variant of :func:`takewhile` that allows complete access to the
    remainder of the iterator.

        >>> it = iter('ABCdEfGhI')
        >>> all_upper, remainder = before_and_after(str.isupper, it)
        >>> ''.join(all_upper)
        'ABC'
        >>> ''.join(remainder)  # takewhile() would lose the 'd'
        'dEfGhI'

    Note that the first iterator must be fully consumed before the second
    iterator can generate valid results.
    """
    it = iter(it)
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


def convolve(signal, kernel):
    """Discrete linear convolution of two iterables.
    Equivalent to polynomial multiplication.

    For example, multiplying ``(x² -x - 20)`` by ``(x - 3)``
    gives ``(x³ -4x² -17x + 60)``.

        >>> list(convolve([1, -1, -20], [1, -3]))
        [1, -4, -17, 60]

    Convolutions are mathematically commutative; however, the inputs are
    evaluated differently. The signal is consumed lazily and can be
    infinite. The kernel is fully consumed before the calculations begin.

    Supports all numeric types: int, float, complex, Decimal, Fraction.
    """
    kernel = tuple(kernel)[::-1]
    n = len(kernel)
    if n == 0:
        return
    window = deque([0] * n, maxlen=n)
    for x in chain(signal, repeat(0, n - 1)):
        window.append(x)
        yield sum(map(mul, kernel, window))


def subslices(iterable):
    """Return all contiguous non-empty subslices of *iterable*.

        >>> list(subslices('ABC'))
        [['A'], ['A', 'B'], ['A', 'B', 'C'], ['B'], ['B', 'C'], ['C']]

    This is similar to :func:`substrings`, but emits items in a different
    order.
    """
    seq = list(iterable)
    return chain.from_iterable(
        [seq[i:j] for j in range(i + 1, len(seq) + 1)]
        for i in range(len(seq))
    )


def polynomial_from_roots(roots):
    """Compute a polynomial's coefficients from its roots.

        >>> roots = [5, -4, 3]            # (x - 5) * (x + 4) * (x - 3)
        >>> polynomial_from_roots(roots)  # x³ - 4 x² - 17 x + 60
        [1, -4, -17, 60]

    Note that polynomial coefficients are specified in descending power
    order.

    Supports all numeric types: int, float, complex, Decimal, Fraction.
    """
    roots = list(map(neg, roots))
    return list(reduce(convolve, ([1, r] for r in roots), [1]))


def iter_index(iterable, value, start=0, stop=None):
    """Yield the index of each place in *iterable* that *value* occurs,
    beginning with index *start* and ending before index *stop*.

        >>> list(iter_index('AABCADEAF', 'A'))
        [0, 1, 4, 7]
        >>> list(iter_index('AABCADEAF', 'A', 1))  # start index is inclusive
        [1, 4, 7]
        >>> list(iter_index('AABCADEAF', 'A', 1, 7))  # stop index is not inclusive
        [1, 4]

    The behavior for non-scalar *values* matches the built-in Python types.

        >>> list(iter_index('ABCDABCD', 'AB'))
        [0, 4]
        >>> list(iter_index([0, 1, 2, 3, 0, 1, 2, 3], [0, 1]))
        []
        >>> list(iter_index([[0, 1], [2, 3], [0, 1], [2, 3]], [0, 1]))
        [0, 2]

    See :func:`locate` for a more general means of finding the indexes
    associated with particular values.
    """
    if isinstance(iterable, (str, bytes)) and isinstance(value, (str, bytes)):
        n = len(iterable) if stop is None else min(stop, len(iterable))
        i = start
        while True:
            try:
                i = iterable.index(value, i, n)
            except ValueError:
                return
            yield i
            i += 1
        return

    i = start
    for elem in islice(iterable, start, stop):
        if elem is value or elem == value:
            yield i
        i += 1


def _is_scalar(value, stringlike=(str, bytes)):
    "Scalars are bytes, strings, and non-iterables."
    if isinstance(value, stringlike):
        return True
    try:
        iter(value)
    except TypeError:
        return True
    return False


def _flatten_tensor(tensor):
    "Depth-first iterator over scalars in a tensor."
    iterator = iter(tensor)
    while True:
        value = next(iterator, _marker)
        if value is _marker:
            return
        if _is_scalar(value):
            yield value
            yield from iterator
            return
        yield from _flatten_tensor(value)


def reshape(matrix, shape):
    """Change the shape of a *matrix*.

    If *shape* is an integer, the matrix must be two dimensional
    and the shape is interpreted as the desired number of columns:

        >>> matrix = [(0, 1), (2, 3), (4, 5)]
        >>> cols = 3
        >>> list(reshape(matrix, cols))
        [(0, 1, 2), (3, 4, 5)]

    If *shape* is a tuple (or other iterable), the input matrix can have
    any number of dimensions. It will first be flattened and then rebuilt
    to the desired shape which can also be multidimensional:

        >>> matrix = [(0, 1), (2, 3), (4, 5)]    # Start with a 3 x 2 matrix

        >>> list(reshape(matrix, (2, 3)))        # Make a 2 x 3 matrix
        [(0, 1, 2), (3, 4, 5)]

        >>> list(reshape(matrix, (6,)))          # Make a vector of length six
        [0, 1, 2, 3, 4, 5]

        >>> list(reshape(matrix, (2, 1, 3, 1)))  # Make 2 x 1 x 3 x 1 tensor
        [(((0,), (1,), (2,)),), (((3,), (4,), (5,)),)]

    Each dimension is assumed to be uniform, either all arrays or all
    scalars. Flattening stops when the first value in a dimension is a
    scalar. Scalars are bytes, strings, and non-iterables.
    The reshape iterator stops when the requested shape is complete
    or when the input is exhausted, whichever comes first.
    """
    if isinstance(shape, int):
        return batched(chain.from_iterable(matrix), shape)
    shape = tuple(shape)
    if not shape:
        return iter(())
    flat = _flatten_tensor(matrix)
    for dim in reversed(shape[1:]):
        flat = batched(flat, dim)
    return islice(flat, shape[0])


def matmul(m1, m2):
    """Multiply two matrices.

        >>> list(matmul([(7, 5), (3, 5)], [(2, 5), (7, 9)]))
        [(49, 80), (41, 60)]

    The caller should ensure that the dimensions of the input matrices are
    compatible with each other.

    Supports all numeric types: int, float, complex, Decimal, Fraction.
    """
    cols = list(zip(*m2))
    return (tuple(dotproduct(row, col) for col in cols) for row in m1)


def polynomial_eval(coefficients, x):
    """Evaluate a polynomial at a specific value.

    Computes with better numeric stability than Horner's method.

    Evaluate ``x^3 - 4 * x^2 - 17 * x + 60`` at ``x = 2.5``:

        >>> coefficients = [1, -4, -17, 60]
        >>> x = 2.5
        >>> polynomial_eval(coefficients, x)
        8.125

    Note that polynomial coefficients are specified in descending power
    order.

    Supports all numeric types: int, float, complex, Decimal, Fraction.
    """
    n = len(coefficients)
    if n == 0:
        return x * 0
    powers = map(pow, repeat(x), reversed(range(n)))
    return sum(map(mul, coefficients, powers))


def sum_of_squares(it):
    """Return the sum of the squares of the input values.

        >>> sum_of_squares([10, 20, 30])
        1400

    Supports all numeric types: int, float, complex, Decimal, Fraction.
    """
    return sum(x * x for x in it)


def polynomial_derivative(coefficients):
    """Compute the first derivative of a polynomial.

    Evaluate the derivative of ``x³ - 4 x² - 17 x + 60``:

        >>> coefficients = [1, -4, -17, 60]
        >>> derivative_coefficients = polynomial_derivative(coefficients)
        >>> derivative_coefficients
        [3, -8, -17]

    Note that polynomial coefficients are specified in descending power
    order.

    Supports all numeric types: int, float, complex, Decimal, Fraction.
    """
    n = len(coefficients)
    powers = reversed(range(1, n))
    return list(map(mul, coefficients, powers))


def totient(n):
    """Return the count of natural numbers up to *n* that are coprime with
    *n*.

    Euler's totient function φ(n) gives the number of totatives. Totatives
    are integers k in the range 1 ≤ k ≤ n such that gcd(n, k) = 1.

        >>> n = 9
        >>> totient(n)
        6

        >>> totatives = [x for x in range(1, n) if gcd(n, x) == 1]
        >>> totatives
        [1, 2, 4, 5, 7, 8]
        >>> len(totatives)
        6

    Reference:  https://en.wikipedia.org/wiki/Euler%27s_totient_function
    """
    for prime in set(factor(n)):
        n -= n // prime
    return n


_primes_below_211 = tuple(sieve(211))


def _factor_trial(n):
    """Yield prime factors of *n* using trial division by the small primes
    below 211. Any remaining factor below 211² is prime and is yielded
    as-is; larger remainders are left for the caller to handle.
    """
    for prime in _primes_below_211:
        if prime * prime > n:
            break
        while n % prime == 0:
            yield prime
            n //= prime
    if 1 < n < 211 * 211:
        yield n


def _factor_pollard(n):
    # Return a factor of n using Pollard's rho algorithm.
    # Efficient when n is odd and composite.
    if n % 2 == 0:
        return 2
    for c in count(1):
        x = 2
        y = 2
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = gcd(abs(x - y), n)
        if d != n:
            return d


def factor(n):
    """Yield the prime factors of n.

        >>> list(factor(360))
        [2, 2, 2, 3, 3, 5]

    Finds small factors with trial division. Larger factors are
    either verified as prime with ``is_prime`` or split into
    smaller factors with Pollard's rho algorithm.
    """
    for prime in _factor_trial(n):
        yield prime
        n //= prime
    if n == 1:
        return
    if is_prime(n):
        yield n
    else:
        d = _factor_pollard(n)
        yield from sorted(chain(factor(d), factor(n // d)))


@lru_cache()
def _shift_to_odd(n):
    'Return s, d such that 2**s * d == n'
    s = (n & -n).bit_length() - 1
    d = n >> s
    return s, d


def _strong_probable_prime(n, base):
    """Perform a single strong probable-prime (Miller-Rabin) test of *n*
    against *base*.
    """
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
    """Return ``True`` if *n* is prime and ``False`` otherwise.

    Basic examples:

        >>> is_prime(37)
        True
        >>> is_prime(3 * 13)
        False
        >>> is_prime(18_446_744_073_709_551_557)
        True

    Find the next prime over one billion:

        >>> next(filter(is_prime, count(10**9)))
        1000000007

    This function is exact for values of *n* below 10**24. For larger
    inputs, the probabilistic Miller-Rabin primality test has a less than
    1 in 2**128 chance of a false positive.
    """
    if n < 2:
        return False
    for prime in _primes_below_211:
        if n % prime == 0:
            return n == prime
    if n < 211 * 211:
        return True

    # Deterministic for n < 3.3 * 10**24 using the first 13 prime bases.
    bases = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    if n < 3_317_044_064_679_887_385_961_981:
        return all(_strong_probable_prime(n, base) for base in bases)

    for base in bases:
        if not _strong_probable_prime(n, base):
            return False
    # 64 random bases: false-positive probability below 2**-128.
    return all(
        _strong_probable_prime(n, randrange(2, n - 1)) for _ in range(64)
    )


def loops(n):
    """Returns an iterable with *n* elements for efficient looping.
    Like ``range(n)`` but doesn't create integers.

        >>> i = 0
        >>> for _ in loops(5):
        ...     i += 1
        >>> i
        5
    """
    return repeat(None, n)


def multinomial(*counts):
    """Number of distinct arrangements of a multiset.

    The expression ``multinomial(3, 4, 2)`` has several equivalent
    interpretations:

    * In the expansion of ``(a + b + c)⁹``, the coefficient of the
      ``a³b⁴c²`` term is 1260.
    * There are 1260 distinct ways to arrange 9 balls consisting of 3 reds,
      4 greens, and 2 blues.
    * There are 1260 unique ways to place 9 distinct objects into three
      bins with sizes 3, 4, and 2.

    The :func:`multinomial` function computes the length of
    :func:`distinct_permutations`. For example, there are 83,160 distinct
    anagrams of the word "abracadabra":

        >>> from more_itertools import distinct_permutations, ilen
        >>> ilen(distinct_permutations('abracadabra'))
        83160

    This can be computed directly from the letter counts, 5a 2b 2r 1c 1d:

        >>> from collections import Counter
        >>> list(Counter('abracadabra').values())
        [5, 2, 2, 1, 1]
        >>> multinomial(5, 2, 2, 1, 1)
        83160

    Reference:  https://en.wikipedia.org/wiki/Multinomial_theorem
    """
    total = sum(counts)
    result = 1
    for c in counts:
        result *= comb(total, c)
        total -= c
    return result


def random_derangement(iterable):
    """Return a random derangement of elements in the iterable.

    A derangement is a permutation in which no element appears at its
    original index.

    Equivalent to but much faster than
    ``choice(list(derangements(iterable)))``. Uses a Fisher-Yates shuffle
    to permute indices until a valid derangement is found.
    """
    seq = tuple(iterable)
    n = len(seq)
    if n == 1:
        raise IndexError('no derangement exists for a single element')
    indices = list(range(n))
    while True:
        shuffle(indices)
        if all(indices[i] != i for i in range(n)):
            return tuple(seq[i] for i in indices)


def _running_median_minheap_and_maxheap(iterator):
    "Non-windowed running_median() for Python 3.14+"
    # Uses a max-heap for the lower half and a min-heap for the upper half.
    # On interpreters without the heapq max-heap API, the max-heap is
    # simulated with negated values.
    lo = []  # max-heap (negated)
    hi = []  # min-heap
    for x in iterator:
        if not lo or x <= -lo[0]:
            heappush(lo, -x)
        else:
            heappush(hi, x)
        if len(lo) > len(hi) + 1:
            heappush(hi, -heappop(lo))
        elif len(lo) < len(hi):
            heappush(lo, -heappop(hi))
        if len(lo) > len(hi):
            yield -lo[0]
        else:
            yield (-lo[0] + hi[0]) / 2


def _running_median_minheap_only(iterator):
    "Backport of non-windowed running_median() for Python 3.13 and prior."
    yield from _running_median_minheap_and_maxheap(iterator)


def _running_median_windowed(iterator, maxlen):
    "Yield median of values in a sliding window."
    window = deque()
    ordered = []
    for x in iterator:
        window.append(x)
        insort(ordered, x)
        if len(window) > maxlen:
            old = window.popleft()
            del ordered[bisect_left(ordered, old)]
        n = len(ordered)
        mid = n // 2
        if n % 2:
            yield ordered[mid]
        else:
            yield (ordered[mid - 1] + ordered[mid]) / 2


def running_median(iterable, *, maxlen=None):
    """Cumulative median of values seen so far or values in a sliding
    window.

    Set *maxlen* to a positive integer to specify the maximum size
    of the sliding window. The default of *None* is equivalent to
    an unbounded window.

    For example:

        >>> list(running_median([5.0, 9.0, 4.0, 12.0, 8.0, 9.0]))
        [5.0, 7.0, 5.0, 7.0, 8.0, 8.5]
        >>> list(running_median([5.0, 9.0, 4.0, 12.0, 8.0, 9.0], maxlen=3))
        [5.0, 7.0, 5.0, 9.0, 8.0, 9.0]

    Supports numeric types such as int, float, Decimal, and Fraction,
    but not complex numbers which are unorderable.
    """
    iterator = iter(iterable)
    if maxlen is None:
        yield from _running_median_minheap_only(iterator)
        return
    maxlen = int(maxlen)
    if maxlen <= 0:
        raise ValueError('maxlen must be a positive integer or None')
    yield from _running_median_windowed(iterator, maxlen)
