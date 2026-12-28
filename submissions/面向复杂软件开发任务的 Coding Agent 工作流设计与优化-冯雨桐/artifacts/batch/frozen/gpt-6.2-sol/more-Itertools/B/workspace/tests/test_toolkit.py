"""Regression tests for the iterator toolkit's public API."""

import cmath
import itertools as it
import unittest
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from threading import Event

import more_itertools as mi


class GroupingTests(unittest.TestCase):
    def test_strict_parallel_inputs_and_batch_size_limits(self):
        self.assertEqual(list(mi.zip_broadcast([1, 2], 'x', strict=True)), [(1, 'x'), (2, 'x')])
        with self.assertRaises(ValueError):
            list(mi.zip_broadcast([1], '_', [2, 3], strict=True))
        with self.assertRaises(ValueError):
            mi.sort_together([[1, 2], ['x']], strict=True)
        self.assertEqual(mi.sort_together([[3, 1, 2], 'cab']), [(1, 2, 3), ('a', 'b', 'c')])
        payloads = [b'ab', b'cdef', b'x', b'y']
        self.assertEqual(list(mi.constrained_batches(payloads, 3, strict=False)),
                         [(b'ab',), (b'cdef',), (b'x', b'y')])
        with self.assertRaises(ValueError):
            list(mi.constrained_batches(payloads, 3))

    def test_distribution_and_interleaving(self):
        self.assertEqual([list(child) for child in mi.distribute(3, range(7))],
                         [[0, 3, 6], [1, 4], [2, 5]])
        self.assertEqual([list(child) for child in mi.divide(3, range(7))],
                         [[0, 1, 2], [3, 4], [5, 6]])
        self.assertEqual(list(mi.interleave_evenly([[1, 2, 3], [4, 5], [6, 7, 8]])),
                         [1, 6, 4, 2, 7, 3, 8, 5])
        self.assertEqual(list(mi.interleave_evenly([range(1, 6), 'ab'])), [1, 2, 'a', 3, 4, 'b', 5])
        self.assertEqual(list(mi.interleave_evenly([it.combinations(range(4), 2), 'abc'], [6, 3])),
                         [(0, 1), (0, 2), 'a', (0, 3), (1, 2), 'b', (1, 3), (2, 3), 'c'])
        for n in range(1, 7):
            for size in range(40):
                self.assertEqual(list(mi.chunked_even(iter(range(size)), n)),
                                 list(mi.chunked_even(range(size), n)))
        self.assertEqual(mi.join_mappings(score={'a': 2}, time={'b': 3}), {'a': {'score': 2}, 'b': {'time': 3}})


class SelectionTests(unittest.TestCase):
    def test_ties_defaults_and_short_circuiting(self):
        self.assertEqual(mi.argmax(iter([2, -5, 5]), key=abs), 1)
        self.assertEqual(mi.argmin([1, -1, 2], key=abs), 0)
        self.assertEqual(mi.minmax([5, 30], key=str), (30, 5))
        self.assertEqual(mi.minmax([], default=(0, 0)), (0, 0))
        self.assertEqual(mi.nth_or_last([1, 2], 5), 2)
        with self.assertRaises(ValueError):
            mi.one([0, 1])

        def letters():
            yield from 'aba'
            self.fail('all_unique continued after a duplicate')

        self.assertFalse(mi.all_unique(letters()))
        self.assertFalse(mi.all_unique([[1], 2, [1]]))
        self.assertEqual(list(mi.classify_unique('otto')), [
            ('o', True, True), ('t', True, True), ('t', False, False), ('o', True, False),
        ])
        self.assertEqual(list(mi.extract(it.count(), [7, 4, 11, 11, 14])), [7, 4, 11, 11, 14])
        with self.assertRaises(IndexError):
            list(mi.extract('abc', [3]))
        with self.assertRaises(ValueError):
            mi.extract(it.count(), [-1])

    def test_sampling_and_validation(self):
        self.assertEqual(sorted(mi.sample('abc', 5)), list('abc'))
        with self.assertRaises(ValueError):
            mi.sample('abc', 5, strict=True)
        self.assertEqual(sorted(mi.sample('abc', 3, counts=[1, 0, 2], strict=True)), list('acc'))
        self.assertEqual(mi.sample('ab', 1, [0, 1], strict=True), ['b'])
        with self.assertRaises(ValueError):
            mi.sample('ab', 2, [0, 1], strict=True)
        rejected, accepted = mi.partition(None, [0, 1, '', 'x'])
        self.assertEqual((list(accepted), list(rejected)), ([1, 'x'], [0, '']))


class CombinatoricsTests(unittest.TestCase):
    def test_distinct_generation_and_positional_derangements(self):
        self.assertEqual(sorted(mi.distinct_permutations([1, 0, 1], r=2)), [(0, 1), (1, 0), (1, 1)])
        self.assertEqual(list(mi.distinct_combinations([0, 0, 1], 2)), [(0, 0), (0, 1)])
        self.assertEqual(list(mi.distinct_permutations([[1], [1], [2]], r=2)),
                         [([1], [1]), ([1], [2]), ([2], [1])])
        self.assertEqual(list(mi.derangements(['Alice', 'Bob', 'Bob'])),
                         [('Bob', 'Bob', 'Alice'), ('Bob', 'Alice', 'Bob')])
        self.assertEqual(list(mi.derangements(range(3), r=2)), [(1, 0), (1, 2), (2, 0)])
        self.assertEqual(list(mi.gray_product('AB', 'CD')), [('A', 'C'), ('B', 'C'), ('B', 'D'), ('A', 'D')])
        self.assertEqual(list(mi.set_partitions('abc', 2)), [[['a'], ['b', 'c']], [['a', 'b'], ['c']], [['b'], ['a', 'c']]])
        self.assertEqual(len(list(mi.set_partitions('abcd', min_size=2, max_size=2))), 3)

    def test_rank_and_unrank_match_itertools(self):
        pool = 'acbb'
        for r in range(len(pool) + 1):
            for generate, unrank, rank in (
                (it.combinations, mi.nth_combination, mi.combination_index),
                (it.combinations_with_replacement, mi.nth_combination_with_replacement, mi.combination_with_replacement_index),
                (it.permutations, mi.nth_permutation, mi.permutation_index),
            ):
                selections = list(generate(pool, r))
                for i, selection in enumerate(selections):
                    self.assertEqual(unrank(pool, r, i), selection)
                    self.assertEqual(unrank(pool, r, i - len(selections)), selection)
                    self.assertEqual(rank(selection, pool), selections.index(selection))
        for pools in [(), ('a', 'bc'), ('aba', 'bcb', 'aa')]:
            selections = list(it.product(*pools))
            for i, selection in enumerate(selections):
                self.assertEqual(mi.nth_product(i - len(selections), *pools), selection)
                self.assertEqual(mi.product_index(selection, *pools), selections.index(selection))
        with self.assertRaises(IndexError):
            mi.nth_product(0, [])
        self.assertEqual(mi.nth_combination([], 0, -1), ())
        self.assertEqual(mi.nth_combination_with_replacement([], 0, 0), ())


class WrapperTests(unittest.TestCase):
    def test_extended_slice_matches_finite_slices(self):
        pool = list(range(12))
        bounds = [None, -20, -11, -4, -1, 0, 1, 4, 11, 20]
        for start, stop, step in it.product(bounds, bounds, [-7, -2, -1, 1, 2, 7]):
            with self.subTest(start=start, stop=stop, step=step):
                selection = slice(start, stop, step)
                self.assertEqual(list(mi.islice_extended(iter(pool))[selection]), pool[selection])
        self.assertEqual(list(mi.islice_extended(it.count())[110:99:-2]), [110, 108, 106, 104, 102, 100])
        self.assertEqual(list(it.islice(mi.islice_extended(it.count())[:-2], 4)), [0, 1, 2, 3])

    def test_callback_result_failure_and_cancellation(self):
        def producer(emit):
            emit(1, label='a')
            emit(2, label='b')
            return 42

        with mi.callback_iter(producer, callback_kwd='emit', wait_seconds=0.01) as stream:
            self.assertEqual(list(stream), [((1,), {'label': 'a'}), ((2,), {'label': 'b'})])
        self.assertTrue(stream.done)
        self.assertEqual(stream.result, 42)

        def failing(callback):
            callback('first')
            raise LookupError('producer failed')

        with mi.callback_iter(failing, wait_seconds=0.01) as stream:
            self.assertEqual(next(stream), (('first',), {}))
            with self.assertRaisesRegex(LookupError, 'producer failed'):
                next(stream)
        with self.assertRaises(LookupError):
            _ = stream.result

        exited = Event()

        def ongoing(callback):
            try:
                for item in it.count():
                    callback(item)
            finally:
                exited.set()

        with mi.callback_iter(ongoing, wait_seconds=0.01) as stream:
            self.assertEqual(next(stream), ((0,), {}))
            with self.assertRaises(RuntimeError):
                _ = stream.result
        with self.assertRaises(mi.AbortThread):
            _ = stream.result
        self.assertTrue(exited.wait(1))

    def test_range_and_wrapping(self):
        self.assertEqual(list(mi.numeric_range(3.5)), [0.0, 1.0, 2.0, 3.0])
        self.assertEqual(list(mi.numeric_range(Decimal('2.1'), Decimal('5.1'))),
                         list(map(Decimal, ['2.1', '3.1', '4.1'])))
        self.assertEqual(list(mi.numeric_range(date(2025, 1, 1), date(2025, 1, 3), timedelta(days=1))),
                         [date(2025, 1, 1), date(2025, 1, 2)])
        sequence = mi.numeric_range(Fraction(1, 2), Fraction(5, 2), Fraction(1, 2))
        self.assertEqual(list(sequence[::-2]), list(sequence)[::-2])
        self.assertEqual(sequence.index(Fraction(3, 2)), 2)
        self.assertEqual(list(mi.run_length.decode(mi.run_length.encode('abbccc'))), list('abbccc'))


class NumericTests(unittest.TestCase):
    def test_convolution_medians_matrices_and_polynomials(self):
        self.assertEqual(list(it.islice(mi.convolve(it.count(1), [1, -1]), 5)), [1] * 5)
        signal = [5.0, 9.0, 4.0, 12.0, 8.0, 9.0]
        self.assertEqual(list(mi.running_median(signal)), [5.0, 7.0, 5.0, 7.0, 8.0, 8.5])
        self.assertEqual(list(mi.running_median(signal, maxlen=3)), [5.0, 7.0, 5.0, 9.0, 8.0, 9.0])
        coefficients = mi.polynomial_from_roots([5, -4, 3])
        self.assertEqual(coefficients, [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_eval(coefficients, 2.5), 8.125)
        self.assertEqual(mi.polynomial_derivative(coefficients), [3, -8, -17])
        self.assertEqual(mi.polynomial_eval(coefficients, Decimal(0)), Decimal(60))
        self.assertEqual(list(mi.reshape([(0, 1), (2, 3), (4, 5)], (2, 1, 3, 1))),
                         [(((0,), (1,), (2,)),), (((3,), (4,), (5,)),)])
        self.assertEqual(list(mi.matmul([(7, 5), (3, 5)], [(2, 5), (7, 9)])), [(49, 80), (41, 60)])

    def test_fourier_round_trip(self):
        signal = [1, 2 - 1j, -1j, -1 + 2j]
        spectrum = list(mi.dft(signal))
        for actual, expected in zip(spectrum, [2, -2 - 2j, -2j, 4 + 4j]):
            self.assertTrue(cmath.isclose(actual, expected, abs_tol=1e-12))
        for actual, expected in zip(mi.idft(spectrum), signal):
            self.assertTrue(cmath.isclose(actual, expected, abs_tol=1e-12))

    def test_prime_bounds_factor_multiplicity_and_zero_based_indexing(self):
        self.assertEqual(list(mi.sieve(11)), [2, 3, 5, 7])
        self.assertEqual(mi.ilen(mi.sieve(1000)), 168)
        self.assertTrue(mi.is_prime(18_446_744_073_709_551_557))
        self.assertFalse(mi.is_prime(318665857834031151167461))
        self.assertEqual(mi.nth_prime(0), 2)
        self.assertEqual(mi.nth_prime(100), 547)
        expected = next(it.islice(mi.sieve(300_000), 25_000, None))
        self.assertEqual(mi.nth_prime(25_000), expected)
        self.assertEqual(list(mi.factor(360)), [2, 2, 2, 3, 3, 5])
        self.assertEqual(list(mi.factor(10007 ** 2 * 10009)), [10007, 10007, 10009])
        self.assertEqual(mi.totient(9), 6)
        self.assertEqual(mi.recipes._factor_pollard(91), 7)
        self.assertEqual(mi.more._nth_prime_ub(25), 97.5)
        estimate = mi.nth_prime(200_000_000, approximate=True)
        self.assertTrue(mi.is_prime(estimate))
        self.assertLess(abs(estimate - 4_222_234_763), 5_000_000)


if __name__ == '__main__':
    unittest.main()
