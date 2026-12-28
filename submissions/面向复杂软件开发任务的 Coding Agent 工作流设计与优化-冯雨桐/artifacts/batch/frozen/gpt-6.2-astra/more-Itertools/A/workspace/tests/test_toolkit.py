import cmath
import datetime
from decimal import Decimal
from fractions import Fraction
import itertools as it
import math
import unittest
from unittest.mock import patch

import more_itertools as mi


class CombinatoricsTests(unittest.TestCase):
    def test_ranks(self):
        for n in range(5):
            pool = tuple(range(n))
            for r in range(n+1):
                families = [
                    (it.permutations, mi.nth_permutation, mi.permutation_index),
                    (it.combinations, mi.nth_combination, mi.combination_index),
                    (it.combinations_with_replacement, mi.nth_combination_with_replacement,
                     mi.combination_with_replacement_index),
                ]
                for generate, unrank, rank in families:
                    rows = list(generate(pool, r))
                    for i, row in enumerate(rows):
                        self.assertEqual(rank(row, pool), i)
                        self.assertEqual(unrank(pool, r, i), row)
                        self.assertEqual(unrank(pool, r, i-len(rows)), row)
                    with self.assertRaises(IndexError):
                        unrank(pool, r, len(rows))
        pools = [range(2), 'abc', [True, False]]
        for i, row in enumerate(it.product(*pools)):
            self.assertEqual(mi.product_index(row, *pools), i)
            self.assertEqual(mi.nth_product(i, *pools), row)

    def test_combinatorial_enumeration(self):
        for r in range(5):
            self.assertEqual(sorted(mi.distinct_permutations('abac', r)), sorted(set(it.permutations('abac', r))))
            self.assertEqual(list(mi.distinct_combinations('abac', r)), list(dict.fromkeys(it.combinations('abac', r))))
        self.assertEqual(list(mi.derangements(['A', 'B', 'B'])), [('B', 'B', 'A'), ('B', 'A', 'B')])
        self.assertEqual(list(mi.set_partitions('abc', 2)), [[['a'], ['b', 'c']], [['a', 'b'], ['c']], [['b'], ['a', 'c']]])
        self.assertEqual(list(mi.powerset_of_sets([1, 1, 0])), [set(), {1}, {0}, {0, 1}])
        gray = list(mi.gray_product('AB', 'XYZ', range(4)))
        self.assertEqual(set(gray), set(it.product('AB', 'XYZ', range(4))))
        self.assertTrue(all(sum(x != y for x, y in zip(a, b)) == 1 for a, b in mi.pairwise(gray)))
        self.assertEqual(list(mi.partial_product('AB', 'C', 'DEF')), [('A', 'C', 'D'), ('B', 'C', 'D'), ('B', 'C', 'E'), ('B', 'C', 'F')])


class MathTests(unittest.TestCase):
    def test_numeric_sequences(self):
        day = datetime.timedelta(days=1)
        monday = datetime.date(2024, 1, 1)
        for start, stop, step in [(monday, monday+4*day, day), (Fraction(1, 3), 3, Fraction(1, 4)), (Decimal('2.5'), -1, Decimal('-0.25'))]:
            seq = mi.numeric_range(start, stop, step)
            self.assertEqual(list(seq[::-1]), list(reversed(seq)))
            self.assertEqual(seq[-1], list(seq)[-1])
            self.assertEqual(list(seq[::2]), list(seq)[::2])
        self.assertEqual(list(mi.numeric_range(3.5)), [0., 1., 2., 3.])
        self.assertEqual(list(mi.numeric_range(3, -1, -1.0)), [3., 2., 1., 0.])
        with self.assertRaises(ValueError):
            mi.numeric_range(0, 1, 0)

    def test_vectors(self):
        x = [1, 2-1j, -1j, -1+2j]
        y = [2, -2-2j, -2j, 4+4j]
        self.assertTrue(all(map(cmath.isclose, mi.dft(x), y)))
        self.assertTrue(all(map(cmath.isclose, mi.idft(y), x)))
        coeff = mi.polynomial_from_roots([5, -4, 3])
        self.assertEqual(coeff, [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_eval(coeff, 2.5), 8.125)
        self.assertEqual(mi.polynomial_derivative(coeff), [3, -8, -17])
        self.assertEqual(mi.take(3, mi.convolve(it.count(1), [1, 2])), [1, 4, 7])
        self.assertEqual(list(mi.matmul([(7, 5), (3, 5)], [(2, 5), (7, 9)])), [(49, 80), (41, 60)])
        self.assertEqual(list(mi.reshape([(0, 1), (2, 3), (4, 5)], (2, 1, 3, 1))), [(((0,), (1,), (2,)),), (((3,), (4,), (5,)),)])
        self.assertEqual(list(mi.running_median([5, 9, 4, 12, 8, 9], maxlen=3)), [5, 7, 5, 9, 8, 9])
        self.assertEqual(list(mi.running_median([5, 9, 4, 12])), [5, 7, 5, 7])

    def test_primes(self):
        self.assertEqual(mi.ilen(mi.sieve(1000)), 168)
        self.assertEqual(mi.nth_prime(100), 547)
        self.assertEqual(mi.nth_prime(200_000_000, approximate=True), 4217820427)
        self.assertTrue(mi.is_prime(18446744073709551557))
        self.assertFalse(mi.is_prime(561))
        self.assertEqual(list(mi.factor(360)), [2, 2, 2, 3, 3, 5])
        self.assertEqual(list(mi.factor(547*1000000007)), [547, 1000000007])
        self.assertEqual(mi.totient(9), 6)
        self.assertEqual(mi.multinomial(5, 2, 2, 1, 1), 83160)


class AdapterTests(unittest.TestCase):
    def test_callbacks(self):
        def produce(publish):
            publish(1, name='first')
            publish(2)
            return 42
        with mi.callback_iter(produce, callback_kwd='publish') as stream:
            self.assertEqual(list(stream), [((1,), {'name': 'first'}), ((2,), {})])
        self.assertTrue(stream.done)
        self.assertEqual(stream.result, 42)

        def fails(callback):
            callback()
            raise LookupError
        with mi.callback_iter(fails) as stream:
            self.assertEqual(list(stream), [((), {})])
        with self.assertRaises(LookupError):
            _ = stream.result

    def test_side_effect_cleanup(self):
        events = []
        stream = mi.side_effect(events.append, 'abcdef', 2, before=lambda: events.append('start'), after=lambda: events.append('end'))
        self.assertEqual(next(stream), 'a')
        stream.close()
        self.assertEqual(events, ['start', ['a', 'b'], 'end'])

    def test_decorators_and_timing(self):
        @mi.make_decorator(mi.chunked)(2)
        def source(n):
            return range(n)
        self.assertEqual(list(source(3)), [[0, 1], [2]])
        with patch('more_itertools.wrapping.monotonic', side_effect=[0, 0.1, 1.1]):
            stream = mi.time_limited(1, 'ab')
            self.assertEqual(list(stream), ['a'])
            self.assertTrue(stream.timed_out)

    def test_selection_and_summary(self):
        self.assertEqual(mi.first([], 0), 0)
        self.assertEqual(mi.last(iter('last')), 't')
        self.assertEqual(mi.nth_or_last('ab', 6), 'b')
        with self.assertRaises(IndexError):
            mi.one([], too_short=IndexError)
        events = []
        self.assertEqual(list(mi.strictly_n('abcd', 2, too_long=events.append)), list('ab'))
        self.assertEqual(events, [3])
        self.assertEqual(list(mi.extract(it.count(), [5, 2, 1, 5])), [5, 2, 1, 5])
        self.assertEqual(mi.minmax([5, 30], key=str), (30, 5))
        self.assertEqual(mi.map_reduce('abb', str.upper, lambda _: 1, sum), {'A': 1, 'B': 2})
        self.assertFalse(mi.iequals('ab', 'abc'))
        self.assertEqual(list(mi.unique_everseen([[0], [0], [1]])), [[0], [1]])
        self.assertEqual(list(mi.unique_in_window('abAcda', 3, str.lower)), list('abcda'))
        self.assertEqual(list(mi.classify_unique('otto')), [('o', True, True), ('t', True, True), ('t', False, False), ('o', True, False)])

    def test_recipes(self):
        self.assertEqual(list(mi.grouper('abc', 2, fillvalue='x')), [('a', 'b'), ('c', 'x')])
        with self.assertRaises(ValueError):
            list(mi.grouper('abc', 2, incomplete='strict'))
        before, after = mi.before_and_after(str.isupper, 'ABCdE')
        self.assertEqual(''.join(before), 'ABC')
        self.assertEqual(''.join(after), 'dE')
        left, right = mi.partition(None, [0, 1, 0, 2])
        self.assertEqual(list(right), [1, 2])
        self.assertEqual(list(left), [0, 0])
        self.assertEqual(list(mi.iter_index('abcabc', 'ab')), [0, 3])
