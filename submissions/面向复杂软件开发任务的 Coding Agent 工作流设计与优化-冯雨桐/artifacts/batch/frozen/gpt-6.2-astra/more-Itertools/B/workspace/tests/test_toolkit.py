"""Public API regressions and small reference-model checks."""

from contextlib import contextmanager
from decimal import Decimal
from fractions import Fraction
import cmath
import itertools as it
import math
import operator
from pathlib import Path
from statistics import median
import unittest

import more_itertools as mi
from more_itertools import more, recipes


class SecondSlice(unittest.TestCase):
    def test_interleaving_with_stable_unique_keys(self):
        merged = mi.interleave_longest(iter('AbcD'), iter('aE'))
        self.assertEqual(list(mi.unique_everseen(merged, str.lower)), list('AbEcD'))
        self.assertEqual(list(mi.unique_everseen([[1], [2], [1]])), [[1], [2]])
        self.assertEqual(list(mi.interleave_longest([], [], [0])), [0])

    def test_distinct_and_positional_permutations(self):
        self.assertEqual(sorted(mi.distinct_permutations('aab', 2)),
                         [('a', 'a'), ('a', 'b'), ('b', 'a')])
        self.assertEqual(list(mi.derangements('abb')), [('b', 'b', 'a'), ('b', 'a', 'b')])
        self.assertEqual(list(mi.distinct_combinations([1, 1, 2], 2)), [(1, 1), (1, 2)])
        for pool in ([], [2, 1, 2], ['a', 1, None]):
            for r in range(len(pool) + 1):
                rows = list(mi.distinct_permutations(pool, r))
                self.assertCountEqual(rows, set(it.permutations(pool, r)))

    def test_mixed_hashability_uniqueness(self):
        for first, second in (({1}, frozenset({1})), (frozenset({1}), {1})):
            with self.subTest(first_type=type(first)):
                values = [first, second]
                self.assertFalse(mi.all_unique(values))
                kept, = mi.unique_everseen(values)
                self.assertIs(kept, first)
                duplicate, = mi.duplicates_everseen(values)
                self.assertIs(duplicate, second)

    def test_deep_distinct_permutation(self):
        zeros = (0,) * 1001
        self.assertEqual(list(mi.distinct_permutations(zeros)), [zeros])

    def test_extract_snapshots_indices_only(self):
        indices = iter([2, 0, 2, 5])
        source = mi.countable(it.count())
        selected = mi.extract(source, indices)
        self.assertEqual(list(indices), [])
        self.assertEqual(source.items_seen, 0)
        self.assertEqual(next(selected), 2)
        self.assertEqual(source.items_seen, 3)
        self.assertEqual(list(selected), [0, 2, 5])
        self.assertEqual(source.items_seen, 6)
        with self.assertRaises(ValueError):
            mi.extract(source, [1, -1])
        self.assertEqual(source.items_seen, 6)

    def test_combinatorial_ranking(self):
        cases = [(it.combinations, recipes.nth_combination, mi.combination_index),
                 (it.permutations, mi.nth_permutation, mi.permutation_index),
                 (it.combinations_with_replacement, mi.nth_combination_with_replacement,
                  mi.combination_with_replacement_index)]
        for enumerate_rows, lookup, rank in cases:
            for pool in ('dcab', 'aaba', ''):
                for r in range(len(pool) + 1):
                    rows = list(enumerate_rows(pool, r))
                    for i, row in enumerate(rows):
                        with self.subTest(lookup=lookup.__name__, pool=pool, i=i, r=r):
                            self.assertEqual(lookup(iter(pool), r, i), row)
                            self.assertEqual(lookup(pool, r, i - len(rows)), row)
                            self.assertEqual(rank(row, iter(pool)), rows.index(row))
                    with self.assertRaises(IndexError):
                        lookup(pool, r, len(rows))
        for i, row in enumerate(it.product('ab', 'xyz')):
            self.assertEqual(mi.product_index(row, 'ab', 'xyz'), i)
            self.assertEqual(mi.nth_product(i, 'ab', 'xyz'), row)

    def test_median_eviction(self):
        self.assertEqual(list(mi.running_median(iter([5, 9, 4, 12]), maxlen=3)), [5, 7, 5, 9])
        values = list(map(Decimal, [4, 3, 3, -2, 0, 1, 1, 9, 5]))
        for width in (None, 1, 2, 3, 5, 20):
            expected = [median(values[max(0, i - (width or i)):i])
                        for i in range(1, len(values) + 1)]
            self.assertEqual(list(mi.running_median(iter(values), maxlen=width)), expected)
        with self.assertRaises(ValueError):
            list(mi.running_median([], maxlen=0))

    def test_resource_close(self):
        events = []
        @contextmanager
        def resource():
            events.append('opened')
            try:
                yield iter('abc')
            finally:
                events.append('closed')
        stream = mi.with_iter(resource())
        self.assertEqual(next(stream), 'a')
        stream.close()
        self.assertEqual(events, ['opened', 'closed'])

    def test_callback_result_and_exception(self):
        def producer(emit):
            emit('a', count=1)
            return 42
        with mi.callback_iter(producer, callback_kwd='emit') as events:
            self.assertEqual(list(events), [(('a',), {'count': 1})])
        self.assertEqual(events.result, 42)
        def broken(callback):
            callback(1)
            raise LookupError('lost')
        with mi.callback_iter(broken) as events:
            self.assertEqual(list(events), [((1,), {})])
        with self.assertRaisesRegex(LookupError, 'lost'):
            _ = events.result

    def test_callback_cancel(self):
        def consumer_loop(callback):
            for i in it.count():
                callback(i)
        with mi.callback_iter(consumer_loop, wait_seconds=0.01) as events:
            self.assertEqual(next(events), ((0,), {}))
            with self.assertRaises(RuntimeError):
                _ = events.result
        self.assertTrue(events.done)
        with self.assertRaises(mi.AbortThread):
            _ = events.result

    def test_selection_and_summary(self):
        for fn in (mi.first, mi.last, lambda seq, **kw: mi.nth_or_last(seq, 2, **kw)):
            self.assertIsNone(fn([], default=None))
            with self.assertRaises(ValueError):
                fn(iter(()))
        self.assertEqual(mi.minmax(iter([5, 30]), key=str), (30, 5))
        self.assertEqual(mi.map_reduce('aba', str.upper, lambda _: 1, sum), {'A': 2, 'B': 1})
        self.assertEqual(list(mi.extract(it.count(), [7, 4, 11, 11, 14])), [7, 4, 11, 11, 14])
        self.assertEqual(list(mi.filter_map(lambda i: i if i % 2 == 0 else None, range(5))), [0, 2, 4])
        self.assertEqual(list(mi.strictly_n('ab', 2)), list('ab'))

    def test_pipeline(self):
        sums = map(sum, mi.chunked(iter(range(1, 7)), 2))
        self.assertEqual(list(mi.windowed(sums, 2)), [(3, 7), (7, 11)])
        self.assertEqual(list(mi.interleave_evenly([[1, 2, 3], [4, 5], [6, 7, 8]])),
                         [1, 6, 4, 2, 7, 3, 8, 5])
        self.assertEqual(mi.sort_together([[1, 3, 2], 'abc']), [(1, 2, 3), ('a', 'c', 'b')])
        with self.assertRaises(ValueError):
            mi.sort_together([[1], []], strict=True)
        self.assertEqual(list(mi.chunked_even(iter(range(7)), 3)), [[0, 1, 2], [3, 4], [5, 6]])
        self.assertEqual(list(mi.adjacent(lambda x: x == 3, range(6))),
                         [(False, 0), (False, 1), (True, 2), (True, 3), (True, 4), (False, 5)])

    def test_slicing(self):
        pool = list(range(6))
        for start, stop, step in it.product((None, -8, -3, 0, 4, 9),
                                            (None, -7, -2, 0, 5, 8), (1, -2, 3)):
            s = slice(start, stop, step)
            self.assertEqual(list(mi.islice_extended(iter(pool))[s]), pool[s])
        self.assertEqual(list(mi.islice_extended(it.count(), 110, 99, -2)), [110, 108, 106, 104, 102, 100])
        self.assertEqual(list(mi.numeric_range(Fraction(1, 2), 2, Fraction(1, 2)))[::-1],
                         [Fraction(3, 2), 1, Fraction(1, 2)])

    def test_numeric_recipes(self):
        self.assertEqual(mi.nth_prime(100), 547)
        self.assertEqual(mi.ilen(mi.sieve(1000)), 168)
        self.assertEqual(list(mi.factor(360)), [2, 2, 2, 3, 3, 5])
        self.assertEqual(list(mi.factor(223 * 227)), [223, 227])
        self.assertTrue(mi.is_prime(18446744073709551557))
        self.assertFalse(mi.is_prime(561))
        self.assertEqual(mi.polynomial_from_roots([5, -4, 3]), [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_eval([1, -4, -17, 60], 2.5), 8.125)
        self.assertEqual(list(mi.reshape([(0, 1), (2, 3), (4, 5)], (2, 1, 3, 1))),
                         [(((0,), (1,), (2,)),), (((3,), (4,), (5,)),)])
        values = [1, 2-1j, -1j, -1+2j]
        self.assertTrue(all(map(cmath.isclose, mi.idft(mi.dft(values)), values)))

    def test_sampling_and_exports(self):
        self.assertEqual(sorted(mi.sample(iter('abc'), 8)), list('abc'))
        self.assertEqual(sorted(mi.sample(iter('ab'), 3, counts=[1, 2])), list('abb'))
        with self.assertRaises(ValueError):
            mi.sample('ab', 3, weights=[1, 2], strict=True)
        self.assertIs(mi.combination_index, more.combination_index)
        self.assertIs(mi.running_median, recipes.running_median)
        self.assertTrue((Path(mi.__file__).parent / 'py.typed').is_file())
