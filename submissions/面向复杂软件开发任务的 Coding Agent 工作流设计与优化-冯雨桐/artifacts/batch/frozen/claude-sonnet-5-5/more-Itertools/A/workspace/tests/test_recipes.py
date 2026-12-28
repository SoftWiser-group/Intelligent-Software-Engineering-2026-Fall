import math
import unittest

from fractions import Fraction
from itertools import count, islice

import more_itertools as mi
from more_itertools import recipes


class RecipeTests(unittest.TestCase):
    def test_take_tail_nth(self):
        self.assertEqual(mi.take(3, range(10)), [0, 1, 2])
        self.assertEqual(list(mi.tail(3, 'ABCDEFG')), ['E', 'F', 'G'])
        self.assertEqual(mi.nth(range(10), 3), 3)
        self.assertEqual(mi.nth(range(3), 9, 'z'), 'z')

    def test_grouper(self):
        self.assertEqual(
            list(mi.grouper('ABCDEFG', 3, fillvalue='x')),
            [('A', 'B', 'C'), ('D', 'E', 'F'), ('G', 'x', 'x')],
        )
        self.assertEqual(
            list(mi.grouper('ABCDEFG', 3, incomplete='ignore')),
            [('A', 'B', 'C'), ('D', 'E', 'F')],
        )
        with self.assertRaises(ValueError):
            list(mi.grouper('ABCDEFG', 3, incomplete='strict'))
        with self.assertRaises(ValueError):
            mi.grouper('ABC', 2, incomplete='nope')

    def test_roundrobin_powerset(self):
        self.assertEqual(
            list(mi.roundrobin('ABC', 'D', 'EF')),
            ['A', 'D', 'E', 'B', 'F', 'C'],
        )
        self.assertEqual(len(list(mi.powerset(range(4)))), 16)

    def test_unique(self):
        self.assertEqual(
            list(mi.unique_everseen('AAAABBBCCDAABBB')), list('ABCD')
        )
        self.assertEqual(
            list(mi.unique_justseen('AAAABBBCCDAABBB')), list('ABCDAB')
        )
        self.assertEqual(
            list(mi.unique_everseen([[1], [2], [1]])), [[1], [2]]
        )

    def test_partition_first_true(self):
        evens, odds = mi.partition(lambda x: x % 2, range(10))
        self.assertEqual((list(evens), list(odds)), ([0, 2, 4, 6, 8], [1, 3, 5, 7, 9]))
        self.assertEqual(mi.first_true(range(10), pred=lambda x: x > 5), 6)

    def test_primes(self):
        self.assertEqual(list(mi.sieve(30)), [2, 3, 5, 7, 11, 13, 17, 19, 23, 29])
        self.assertEqual(mi.ilen(mi.sieve(1000)), 168)
        for n in range(-3, 500):
            self.assertEqual(
                mi.is_prime(n),
                n > 1 and all(n % d for d in range(2, int(n**0.5) + 1)),
                n,
            )
        self.assertTrue(mi.is_prime(18_446_744_073_709_551_557))
        self.assertFalse(mi.is_prime(561))
        self.assertEqual(mi.nth_prime(100), 547)

    def test_factor_totient(self):
        self.assertEqual(list(mi.factor(360)), [2, 2, 2, 3, 3, 5])
        n = 2**31 - 1
        self.assertEqual(list(mi.factor(n * 1_000_003)), [1_000_003, n])
        for n in range(1, 200):
            self.assertEqual(
                mi.totient(n), sum(math.gcd(n, k) == 1 for k in range(1, n + 1))
            )
            self.assertEqual(math.prod(mi.factor(n)), n)

    def test_polynomials_and_matrices(self):
        self.assertEqual(mi.polynomial_from_roots([5, -4, 3]), [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_eval([1, -4, -17, 60], 2.5), 8.125)
        self.assertEqual(mi.polynomial_derivative([1, -4, -17, 60]), [3, -8, -17])
        self.assertEqual(
            list(mi.matmul([(7, 5), (3, 5)], [(2, 5), (7, 9)])),
            [(49, 80), (41, 60)],
        )
        self.assertEqual(list(mi.convolve([1, -1, -20], [1, -3])), [1, -4, -17, 60])
        self.assertEqual(mi.sum_of_squares([10, 20, 30]), 1400)
        self.assertEqual(
            mi.polynomial_eval([Fraction(1, 2), 1], Fraction(2)), Fraction(2)
        )

    def test_reshape_transpose(self):
        m = [(0, 1), (2, 3), (4, 5)]
        self.assertEqual(list(mi.reshape(m, 3)), [(0, 1, 2), (3, 4, 5)])
        self.assertEqual(list(mi.reshape(m, (6,))), [0, 1, 2, 3, 4, 5])
        self.assertEqual(
            list(mi.transpose([(1, 2, 3), (11, 22, 33)])),
            [(1, 11), (2, 22), (3, 33)],
        )

    def test_running_median(self):
        data = [5.0, 9.0, 4.0, 12.0, 8.0, 9.0]
        self.assertEqual(
            list(mi.running_median(data)), [5.0, 7.0, 5.0, 7.0, 8.0, 8.5]
        )
        self.assertEqual(
            list(mi.running_median(data, maxlen=3)),
            [5.0, 7.0, 5.0, 9.0, 8.0, 9.0],
        )
        self.assertEqual(
            list(recipes._running_median_minheap_only(iter(data[:4]))),
            [5.0, 7.0, 5.0, 7.0],
        )
        with self.assertRaises(ValueError):
            mi.running_median(data, maxlen=0)

    def test_multinomial_argminmax(self):
        self.assertEqual(mi.multinomial(3, 4, 2), 1260)
        self.assertEqual(mi.multinomial(*[1] * 7), math.factorial(7))
        self.assertEqual(mi.argmin([3, 2, 1, 0, 4, 2, 1, 0]), 3)
        self.assertEqual(mi.argmax([0, 1, 2, 3, 3, 2, 1, 0]), 3)

    def test_iter_index_and_misc(self):
        self.assertEqual(list(mi.iter_index('AABCADEAF', 'A', 1, 7)), [1, 4])
        self.assertEqual(list(mi.iter_index(iter('ABCDABCD'), 'A')), [0, 4])
        self.assertEqual(list(mi.iter_except([0, 1, 2].pop, IndexError)), [2, 1, 0])
        self.assertTrue(mi.all_equal('aaaa'))
        self.assertEqual(mi.quantify([True, False, True]), 2)
        self.assertEqual(mi.dotproduct([1, 2], [3, 4]), 11)
        self.assertEqual(list(islice(mi.padnone(range(2)), 4)), [0, 1, None, None])
        self.assertEqual(list(mi.ncycles('ab', 2)), list('abab'))
        before, after = mi.before_and_after(str.isupper, iter('ABCdEf'))
        self.assertEqual((''.join(before), ''.join(after)), ('ABC', 'dEf'))
        self.assertEqual(
            list(mi.subslices('ABC')),
            [['A'], ['A', 'B'], ['A', 'B', 'C'], ['B'], ['B', 'C'], ['C']],
        )
        self.assertEqual(len(list(mi.batched(range(7), 3))), 3)
        self.assertEqual(
            mi.nth_combination(range(5), 3, 5), (0, 3, 4)
        )

    def test_random_recipes(self):
        pool = range(10)
        self.assertEqual(len(mi.random_combination(pool, 3)), 3)
        self.assertEqual(sorted(mi.random_permutation(pool)), list(pool))
        self.assertEqual(len(mi.random_product('ab', 'cd', repeat=2)), 4)
        self.assertEqual(
            len(mi.random_combination_with_replacement(pool, 5)), 5
        )

    def test_private_helpers(self):
        self.assertEqual(
            list(recipes._sliding_window_islice(range(5), 3)),
            [(0, 1, 2), (1, 2, 3), (2, 3, 4)],
        )
        self.assertEqual(
            list(recipes._sliding_window_deque(range(5), 3)),
            [(0, 1, 2), (1, 2, 3), (2, 3, 4)],
        )
        self.assertEqual(recipes._shift_to_odd(40), (3, 5))
        self.assertFalse(recipes._strong_probable_prime(561, 2))
        self.assertIn(recipes._factor_pollard(91), (7, 13))
        self.assertEqual(list(recipes._factor_trial(360)), [2, 2, 2, 3, 3, 5])
        self.assertEqual(
            list(
                recipes._running_median_windowed(iter([5.0, 9.0, 4.0, 12.0]), 3)
            ),
            [5.0, 7.0, 5.0, 9.0],
        )
        self.assertTrue(recipes._is_scalar('abc'))
        self.assertEqual(list(recipes._flatten_tensor([(0, 1), (2, 3)])), [0, 1, 2, 3])


if __name__ == '__main__':
    unittest.main()
