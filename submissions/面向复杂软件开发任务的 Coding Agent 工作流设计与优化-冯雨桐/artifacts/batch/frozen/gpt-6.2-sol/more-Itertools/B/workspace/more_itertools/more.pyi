from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from typing import Literal, Protocol, TypeVar, overload

from ._combinatorics import (
    combination_index as combination_index,
    combination_with_replacement_index as combination_with_replacement_index,
    derangements as derangements,
    distinct_combinations as distinct_combinations,
    distinct_permutations as distinct_permutations,
    gray_product as gray_product,
    multinomial as multinomial,
    nth_combination as nth_combination,
    nth_combination_with_replacement as nth_combination_with_replacement,
    nth_permutation as nth_permutation,
    nth_product as nth_product,
    partial_product as partial_product,
    partitions as partitions,
    permutation_index as permutation_index,
    powerset as powerset,
    powerset_of_sets as powerset_of_sets,
    product_index as product_index,
    random_combination as random_combination,
    random_combination_with_replacement as random_combination_with_replacement,
    random_derangement as random_derangement,
    random_permutation as random_permutation,
    random_product as random_product,
    set_partitions as set_partitions,
)
from ._extra_recipes import circular_shifts as circular_shifts
from ._extra_recipes import pad_none as pad_none
from ._extra_recipes import padnone as padnone
from ._extra_recipes import substrings as substrings
from ._extra_recipes import substrings_indexes as substrings_indexes
from ._extra_recipes import windowed_complete as windowed_complete
from ._grouping import (
    bucket as bucket,
    chunked_even as chunked_even,
    consecutive_groups as consecutive_groups,
    constrained_batches as constrained_batches,
    distribute as distribute,
    divide as divide,
    groupby_transform as groupby_transform,
    interleave as interleave,
    interleave_evenly as interleave_evenly,
    interleave_longest as interleave_longest,
    interleave_randomly as interleave_randomly,
    intersperse as intersperse,
    join_mappings as join_mappings,
    map_reduce as map_reduce,
    sort_together as sort_together,
    stagger as stagger,
    unique_to_each as unique_to_each,
    unzip as unzip,
    zip_broadcast as zip_broadcast,
    zip_offset as zip_offset,
)
from ._grouping import _SizedIterable as _SizedIterable
from ._grouping import _SizedReversible as _SizedReversible
from ._number_theory import _nth_prime_bounds as _nth_prime_bounds
from ._number_theory import _nth_prime_ub as _nth_prime_ub
from ._number_theory import nth_prime as nth_prime
from ._numeric import (
    convolve as convolve,
    dft as dft,
    dotproduct as dotproduct,
    idft as idft,
    matmul as matmul,
    numeric_range as numeric_range,
    outer_product as outer_product,
    polynomial_derivative as polynomial_derivative,
    polynomial_eval as polynomial_eval,
    polynomial_from_roots as polynomial_from_roots,
    reshape as reshape,
    running_median as running_median,
    sum_of_squares as sum_of_squares,
)
from ._numeric import _complex_sumprod as _complex_sumprod
from ._numeric import _NumberT as _NumberT
from ._selection import (
    all_equal as all_equal,
    all_unique as all_unique,
    argmax as argmax,
    argmin as argmin,
    classify_unique as classify_unique,
    duplicates_everseen as duplicates_everseen,
    duplicates_justseen as duplicates_justseen,
    exactly_n as exactly_n,
    extract as extract,
    first as first,
    first_true as first_true,
    iequals as iequals,
    ilen as ilen,
    is_sorted as is_sorted,
    last as last,
    locate as locate,
    longest_common_prefix as longest_common_prefix,
    minmax as minmax,
    nth as nth,
    nth_or_last as nth_or_last,
    one as one,
    quantify as quantify,
    rlocate as rlocate,
    sample as sample,
    strictly_n as strictly_n,
    unique_everseen as unique_everseen,
    unique_in_window as unique_in_window,
    unique_justseen as unique_justseen,
)
from ._selection import _Raisable as _Raisable
from ._selection import _SupportsLessThan as _SupportsLessThan
from ._selection import _SupportsLessThanT as _SupportsLessThanT
from ._selection import _sample_counted as _sample_counted
from ._selection import _sample_unweighted as _sample_unweighted
from ._selection import _sample_weighted as _sample_weighted
from ._wrappers import (
    AbortThread as AbortThread,
    adjacent as adjacent,
    always_iterable as always_iterable,
    always_reversible as always_reversible,
    callback_iter as callback_iter,
    collapse as collapse,
    consumer as consumer,
    count_cycle as count_cycle,
    countable as countable,
    doublestarmap as doublestarmap,
    filter_except as filter_except,
    filter_map as filter_map,
    islice_extended as islice_extended,
    iter_suppress as iter_suppress,
    lstrip as lstrip,
    make_decorator as make_decorator,
    map_except as map_except,
    map_if as map_if,
    mark_ends as mark_ends,
    padded as padded,
    raise_ as raise_,
    repeat_each as repeat_each,
    repeat_last as repeat_last,
    rstrip as rstrip,
    run_length as run_length,
    side_effect as side_effect,
    strip as strip,
    takewhile_inclusive as takewhile_inclusive,
    time_limited as time_limited,
    value_chain as value_chain,
    with_iter as with_iter,
)
from ._wrappers import _GenFn as _GenFn
from ._wrappers import _islice_helper as _islice_helper
from .recipes import consume as consume
from .recipes import take as take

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

class _SupportsSlicing(Protocol[_T_co]):

    def __getitem__(self, key: slice, /) -> _T_co:
        ...

def chunked(iterable: Iterable[_T], n: int | None, strict: bool=...) -> Iterator[list[_T]]:
    ...

def _ichunk(iterator: Iterator[_T], n: int) -> tuple[Iterator[_T], Callable[..., int]]:
    ...

def ichunked(iterable: Iterable[_T], n: int) -> Iterator[Iterator[_T]]:
    ...

def sliced(seq: _SupportsSlicing[_T], n: int, strict: bool=...) -> Iterator[_T]:
    ...

def split_at(iterable: Iterable[_T], pred: Callable[[_T], object], maxsplit: int=..., keep_separator: bool=...) -> Iterator[list[_T]]:
    ...

def split_before(iterable: Iterable[_T], pred: Callable[[_T], object], maxsplit: int=...) -> Iterator[list[_T]]:
    ...

def split_after(iterable: Iterable[_T], pred: Callable[[_T], object], maxsplit: int=...) -> Iterator[list[_T]]:
    ...

def split_when(iterable: Iterable[_T], pred: Callable[[_T, _T], object], maxsplit: int=...) -> Iterator[list[_T]]:
    ...

def split_into(iterable: Iterable[_T], sizes: Iterable[int | None]) -> Iterator[list[_T]]:
    ...

class peekable(Iterator[_T]):

    def __init__(self, iterable: Iterable[_T]) -> None:
        ...

    def __iter__(self) -> peekable[_T]:
        ...

    def __next__(self) -> _T:
        ...

    def __bool__(self) -> bool:
        ...

    @overload
    def peek(self) -> _T:
        ...

    @overload
    def peek(self, default: _U) -> _T | _U:
        ...

    def peek(self, default: object=...) -> object:
        ...

    def prepend(self, *items: _T) -> None:
        ...

    @overload
    def __getitem__(self, key: int) -> _T:
        ...

    @overload
    def __getitem__(self, key: slice) -> list[_T]:
        ...

    def __getitem__(self, key: int | slice) -> _T | list[_T]:
        ...

    def _get_slice(self, key: slice) -> list[_T]:
        ...

class SequenceView(Sequence[_T]):

    def __init__(self, target: Sequence[_T] | deque[_T]) -> None:
        ...

    def __repr__(self) -> str:
        ...

    def __len__(self) -> int:
        ...

    def __iter__(self) -> Iterator[_T]:
        ...

    @overload
    def __getitem__(self, key: int) -> _T:
        ...

    @overload
    def __getitem__(self, key: slice) -> Sequence[_T]:
        ...

    def __getitem__(self, key: int | slice) -> _T | Sequence[_T]:
        ...

class seekable(Iterator[_T]):

    def __init__(self, iterable: Iterable[_T], maxlen: int | None=...) -> None:
        ...

    def __iter__(self) -> seekable[_T]:
        ...

    def __next__(self) -> _T:
        ...

    def __bool__(self) -> bool:
        ...

    @overload
    def peek(self) -> _T:
        ...

    @overload
    def peek(self, default: _U) -> _T | _U:
        ...

    def peek(self, default: object=...) -> object:
        ...

    def elements(self) -> SequenceView[_T]:
        ...

    def seek(self, index: int) -> None:
        ...

    def relative_seek(self, count: int) -> None:
        ...

def spy(iterable: Iterable[_T], n: int=...) -> tuple[list[_T], Iterator[_T]]:
    ...

def windowed(seq: Iterable[_T], n: int, fillvalue: _U | None=..., step: int=...) -> Iterator[tuple[_T | _U | None, ...]]:
    ...
