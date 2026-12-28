"""Iterator enhancements grouped by purpose in the implementation modules."""
from ._common import (
    _GenFn, _NumberT, _Raisable, _SizedIterable, _SizedReversible,
    _SupportsLessThan, _SupportsLessThanT, _SupportsSlicing, _T, _T1, _T2,
    _T3, _T4, _T5, _T_co, _U, _V, _W, _marker,
)
from .combination import (
    interleave, interleave_evenly, interleave_longest, interleave_randomly,
    join_mappings, sort_together, stagger, unique_to_each, unzip, zip_broadcast,
    zip_offset,
)
from .combinatorics import (
    combination_index, combination_with_replacement_index, derangements,
    distinct_combinations, distinct_permutations, gray_product, nth_permutation,
    nth_product, nth_combination_with_replacement, partial_product, partitions,
    permutation_index, powerset_of_sets, product_index, random_derangement,
    set_partitions,
)
from .enhancement import (
    always_iterable, always_reversible, classify_unique, collapse, count_cycle,
    doublestarmap, duplicates_everseen, duplicates_justseen, filter_except,
    filter_map, intersperse, iter_suppress, lstrip, map_except, map_if,
    mark_ends, padded, repeat_each, repeat_last, rstrip, run_length, strip,
    takewhile_inclusive, unique_in_window, value_chain,
)
from .grouping import (
    _ichunk, bucket, chunked, chunked_even, consecutive_groups,
    constrained_batches, distribute, divide, groupby_transform, ichunked,
    sliced, split_after, split_at, split_before, split_into, split_when,
)
from .lookahead import (
    SequenceView, _islice_helper, islice_extended, peekable, seekable, spy,
)
from .mathematics import (
    _complex_sumprod, _nth_prime_bounds, _nth_prime_ub, dft, idft, nth_prime,
    numeric_range, outer_product,
)
from .selection import (
    _sample_counted, _sample_unweighted, _sample_weighted, argmax, argmin,
    extract, first, last, locate, nth_or_last, one, rlocate, sample, strictly_n,
)
from .summary import (
    all_unique, exactly_n, iequals, ilen, is_sorted, longest_common_prefix,
    map_reduce, minmax,
)
from .window import (
    adjacent, circular_shifts, substrings, substrings_indexes, windowed,
    windowed_complete,
)
from .wrapping import (
    AbortThread, callback_iter, consumer, countable, make_decorator, raise_,
    side_effect, time_limited, with_iter,
)

__all__ = [name for name in globals() if not name.startswith('_')]

# Recipes are also available by name in this module for composing pipelines.
from .recipes import *
