"""Extended iterator operations."""

from .grouping import (
    _ichunk, chunked, ichunked, sliced, split_after, split_at, split_before,
    split_into, split_when,
)
from .lookahead import SequenceView, peekable, seekable, spy
from .window import windowed
from ._common import (
    _GenFn, _NumberT, _Raisable, _SizedIterable, _SizedReversible, _SupportsLessThan,
    _SupportsLessThanT, _SupportsSlicing, _T, _T1, _T2, _T3, _T4, _T_co,
    _U, _V, _W, _marker,
)
from .combination import (
    _is_scalar, distribute, divide, iequals, interleave, interleave_evenly,
    interleave_longest, interleave_randomly, join_mappings, longest_common_prefix,
    sort_together, stagger, unique_to_each, unzip, zip_broadcast, zip_offset,
)
from .combinatorics import (
    _sample_counted, _sample_unweighted, _sample_weighted, combination_index,
    combination_with_replacement_index, derangements, distinct_combinations,
    distinct_permutations, gray_product, nth_combination_with_replacement,
    nth_permutation, nth_product, partial_product, partitions, permutation_index,
    powerset_of_sets, product_index, random_derangement, sample, set_partitions,
)
from .enhancement import (
    adjacent, always_iterable, always_reversible, bucket, chunked_even,
    circular_shifts, collapse, consecutive_groups, constrained_batches,
    count_cycle, doublestarmap, intersperse, iter_suppress, map_if, mark_ends,
    padded, repeat_each, repeat_last, substrings, substrings_indexes, value_chain,
    windowed_complete,
)
from .mathematics import _complex_sumprod, _nth_prime_bounds, _nth_prime_ub, dft, idft, nth_prime, outer_product
from .recipes import padnone, pairwise, take, triplewise
from .selection import (
    all_unique, classify_unique, duplicates_everseen, duplicates_justseen,
    extract, filter_except, filter_map, first, last, locate, lstrip, map_except,
    nth_or_last, one, rlocate, rstrip, strictly_n, strip, takewhile_inclusive,
    unique_in_window,
)
from .summary import argmax, argmin, exactly_n, groupby_transform, ilen, is_sorted, map_reduce, minmax
from .wrapping import (
    AbortThread, _islice_helper, callback_iter, consumer, countable, islice_extended,
    make_decorator, numeric_range, raise_, run_length, side_effect, time_limited,
    with_iter,
)

__all__ = [
    'chunked', 'ichunked', 'sliced', 'split_at', 'split_before', 'split_after',
    'split_when', 'split_into', 'peekable', 'seekable', 'spy', 'SequenceView',
    'windowed',
] + '''distribute divide iequals interleave interleave_evenly interleave_longest
interleave_randomly join_mappings longest_common_prefix sort_together stagger
unique_to_each unzip zip_broadcast zip_offset combination_index
combination_with_replacement_index derangements distinct_combinations
distinct_permutations gray_product nth_combination_with_replacement nth_permutation
nth_product partial_product partitions permutation_index powerset_of_sets product_index
random_derangement sample set_partitions adjacent always_iterable always_reversible
bucket chunked_even circular_shifts collapse consecutive_groups constrained_batches
count_cycle doublestarmap intersperse iter_suppress map_if mark_ends padded repeat_each
repeat_last substrings substrings_indexes value_chain windowed_complete all_unique
classify_unique duplicates_everseen duplicates_justseen extract filter_except filter_map
first last locate lstrip map_except nth_or_last one rlocate rstrip strictly_n strip
takewhile_inclusive unique_in_window argmax argmin exactly_n groupby_transform ilen
is_sorted map_reduce minmax AbortThread callback_iter consumer countable islice_extended
make_decorator numeric_range raise_ run_length side_effect time_limited with_iter'''.split()
