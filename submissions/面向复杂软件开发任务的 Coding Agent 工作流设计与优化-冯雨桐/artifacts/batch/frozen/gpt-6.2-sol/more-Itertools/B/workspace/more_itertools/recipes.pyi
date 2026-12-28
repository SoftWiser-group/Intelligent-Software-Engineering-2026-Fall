from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from typing import Literal, Protocol, TypeVar, overload

from ._combinatorics import multinomial as multinomial
from ._combinatorics import nth_combination as nth_combination
from ._combinatorics import powerset as powerset
from ._combinatorics import random_combination as random_combination
from ._combinatorics import random_combination_with_replacement as random_combination_with_replacement
from ._combinatorics import random_permutation as random_permutation
from ._combinatorics import random_product as random_product
from ._extra_recipes import (
    batched as batched,
    before_and_after as before_and_after,
    circular_shifts as circular_shifts,
    iter_except as iter_except,
    iter_index as iter_index,
    loops as loops,
    ncycles as ncycles,
    pad_none as pad_none,
    padnone as padnone,
    partition as partition,
    repeatfunc as repeatfunc,
    roundrobin as roundrobin,
    subslices as subslices,
    substrings as substrings,
    substrings_indexes as substrings_indexes,
    tabulate as tabulate,
    windowed_complete as windowed_complete,
)
from ._extra_recipes import _batched as _batched
from ._number_theory import (
    factor as factor,
    is_prime as is_prime,
    nth_prime as nth_prime,
    sieve as sieve,
    totient as totient,
)
from ._number_theory import _factor_pollard as _factor_pollard
from ._number_theory import _factor_trial as _factor_trial
from ._number_theory import _perfect_tests as _perfect_tests
from ._number_theory import _primes_below_211 as _primes_below_211
from ._number_theory import _private_randrange as _private_randrange
from ._number_theory import _shift_to_odd as _shift_to_odd
from ._number_theory import _strong_probable_prime as _strong_probable_prime
from ._numeric import _flatten_tensor as _flatten_tensor
from ._numeric import _is_scalar as _is_scalar
from ._numeric import _running_median_minheap_and_maxheap as _running_median_minheap_and_maxheap
from ._numeric import _running_median_minheap_only as _running_median_minheap_only
from ._numeric import _running_median_windowed as _running_median_windowed
from ._numeric import convolve as convolve
from ._numeric import dotproduct as dotproduct
from ._numeric import matmul as matmul
from ._numeric import outer_product as outer_product
from ._numeric import polynomial_derivative as polynomial_derivative
from ._numeric import polynomial_eval as polynomial_eval
from ._numeric import polynomial_from_roots as polynomial_from_roots
from ._numeric import reshape as reshape
from ._numeric import running_median as running_median
from ._numeric import sum_of_squares as sum_of_squares
from ._selection import all_equal as all_equal
from ._selection import first_true as first_true
from ._selection import nth as nth
from ._selection import quantify as quantify
from ._selection import unique_everseen as unique_everseen
from ._selection import unique_justseen as unique_justseen

_T = TypeVar('_T')

_U = TypeVar('_U')

def take(n: int | None, iterable: Iterable[_T]) -> list[_T]:
    ...

def consume(iterator: Iterator[object], n: int | None=...) -> None:
    ...

def grouper(iterable: Iterable[_T], n: int, incomplete: Literal['fill', 'ignore', 'strict']=..., fillvalue: _U | None=...) -> Iterator[tuple[_T | _U | None, ...]]:
    ...

def triplewise(iterable: Iterable[_T]) -> Iterator[tuple[_T, _T, _T]]:
    ...

def _sliding_window_islice(iterable: Iterable[_T], n: int) -> Iterator[tuple[_T, ...]]:
    ...

def _sliding_window_deque(iterable: Iterable[_T], n: int) -> Iterator[tuple[_T, ...]]:
    ...

def sliding_window(iterable: Iterable[_T], n: int) -> Iterator[tuple[_T, ...]]:
    ...

def pairwise(iterable: Iterable[_T], /) -> Iterator[tuple[_T, _T]]: ...
