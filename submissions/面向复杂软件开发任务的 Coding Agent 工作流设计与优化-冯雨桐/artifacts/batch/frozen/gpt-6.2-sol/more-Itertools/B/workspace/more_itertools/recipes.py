"""Streaming iterator recipes built from the standard library."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Iterator
from itertools import islice, tee, zip_longest
from typing import Literal, TypeVar

from ._combinatorics import (
    multinomial, nth_combination, powerset, random_combination,
    random_combination_with_replacement, random_permutation, random_product,
)
from ._extra_recipes import *  # noqa: F403
from ._extra_recipes import __all__ as _extra_exports, _batched as _batched
from ._number_theory import *  # noqa: F403
from ._number_theory import (
    __all__ as _number_exports,
    _factor_pollard as _factor_pollard,
    _factor_trial as _factor_trial,
    _perfect_tests as _perfect_tests,
    _primes_below_211 as _primes_below_211,
    _private_randrange as _private_randrange,
    _shift_to_odd as _shift_to_odd,
    _strong_probable_prime as _strong_probable_prime,
)
from ._numeric import (
    _flatten_tensor as _flatten_tensor,
    _is_scalar as _is_scalar,
    _running_median_minheap_and_maxheap as _running_median_minheap_and_maxheap,
    _running_median_minheap_only as _running_median_minheap_only,
    _running_median_windowed as _running_median_windowed,
    convolve, dotproduct, matmul, outer_product, polynomial_derivative,
    polynomial_eval, polynomial_from_roots, reshape, running_median, sum_of_squares,
)
from ._selection import all_equal, first_true, nth, quantify, unique_everseen, unique_justseen

__all__ = [
    'all_equal', 'consume', 'convolve', 'dotproduct', 'first_true', 'grouper',
    'matmul', 'multinomial', 'nth', 'nth_combination', 'outer_product', 'pairwise',
    'polynomial_derivative', 'polynomial_eval', 'polynomial_from_roots', 'powerset',
    'quantify', 'random_combination', 'random_combination_with_replacement',
    'random_permutation', 'random_product', 'reshape', 'running_median',
    'sliding_window', 'sum_of_squares', 'take', 'triplewise', 'unique_everseen',
    'unique_justseen', *_extra_exports, *_number_exports,
]

_T = TypeVar('_T')
_U = TypeVar('_U')


def take(n: int | None, iterable: Iterable[_T]) -> list[_T]:
    """Return the first *n* items, or all items if *n* is ``None``."""
    return list(islice(iterable, n))


def consume(iterator: Iterator[object], n: int | None = None) -> None:
    """Advance *iterator* by *n* items, or exhaust it if *n* is ``None``."""
    if n is None:
        deque(iterator, maxlen=0)
    else:
        next(islice(iterator, n, n), None)


def grouper(
    iterable: Iterable[_T],
    n: int,
    incomplete: Literal['fill', 'ignore', 'strict'] = 'fill',
    fillvalue: _U | None = None,
) -> Iterator[tuple[_T | _U | None, ...]]:
    """Yield fixed-width tuples, filling, dropping, or rejecting a short tail."""
    if incomplete not in ('fill', 'ignore', 'strict'):
        raise ValueError("incomplete must be 'fill', 'ignore', or 'strict'")
    source = iter(iterable)
    if incomplete == 'fill':
        return zip_longest(*([source] * n), fillvalue=fillvalue)
    if incomplete == 'ignore':
        return zip(*([source] * n))

    def strict_groups() -> Iterator[tuple[_T, ...]]:
        if n <= 0:
            return
        for group in iter(lambda: tuple(islice(source, n)), ()):
            if len(group) != n:
                raise ValueError('iterable is not divisible by n.')
            yield group

    return strict_groups()


try:
    from itertools import pairwise as pairwise
except ImportError:
    def pairwise(iterable: Iterable[_T]) -> Iterator[tuple[_T, _T]]:
        """Yield overlapping pairs of adjacent items."""
        source = iter(iterable)
        for previous in source:
            for current in source:
                yield previous, current
                previous = current
            return


def triplewise(iterable: Iterable[_T]) -> Iterator[tuple[_T, _T, _T]]:
    """Yield overlapping triples of adjacent items."""
    for (a, b), (_, c) in pairwise(pairwise(iterable)):
        yield a, b, c


def _sliding_window_islice(iterable: Iterable[_T], n: int) -> Iterator[tuple[_T, ...]]:
    """Use staggered iterator copies to produce small, complete windows."""
    return zip(*(islice(child, offset, None) for offset, child in enumerate(tee(iterable, n))))


def _sliding_window_deque(iterable: Iterable[_T], n: int) -> Iterator[tuple[_T, ...]]:
    """Use a fixed-size deque to produce complete windows."""
    source = iter(iterable)
    window = deque(islice(source, n - 1), maxlen=n)
    for item in source:
        window.append(item)
        yield tuple(window)


def sliding_window(iterable: Iterable[_T], n: int) -> Iterator[tuple[_T, ...]]:
    """Yield overlapping tuples of width *n*, omitting incomplete windows."""
    if n < 1:
        raise ValueError('n must be at least one')
    if n <= 8:
        return _sliding_window_islice(iterable, n)
    return _sliding_window_deque(iterable, n)
