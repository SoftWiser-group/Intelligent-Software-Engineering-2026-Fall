"""Slice-2 test suite: combinatorics (C10), math and number theory (C11),
and the completed API surface (C12).

Run with: python -m unittest discover -s tests -v
"""

import unittest
from decimal import Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import factorial

import more_itertools as mi
from more_itertools import more, recipes


class ApiSurfaceTests(unittest.TestCase):
    """C12: every documented public name is exported."""

    EXPECTED = [
        'chunked', 'ichunked', 'sliced', 'split_at', 'split_before',
        'split_after', 'split_into', 'split_when', 'peekable', 'seekable',
        'spy', 'windowed', 'pairwise', 'triplewise', 'sliding_window',
        'distinct_permutations', 'distinct_combinations', 'derangements',
        'minmax', 'ilen', 'sieve', 'is_prime', 'factor', 'nth_prime',
        'numeric_range', 'islice_extended', 'run_length', 'time_limited',
        'callback_iter', 'countable', 'consumer', 'raise_', 'strictly_n',
        'nth_product', 'nth_permutation', 'nth_combination',
        'nth_combination_with_replacement', 'product_index',
        'combination_index', 'combination_with_replacement_index',
        'permutation_index', 'powerset', 'powerset_of_sets', 'partitions',
        'set_partitions', 'gray_product', 'partial_product',
        'circular_shifts', 'substrings', 'substrings_indexes', 'subslices',
        'bucket', 'groupby_transform', 'map_reduce', 'distribute', 'divide',
        'adjacent', 'interleave', 'interleave_longest', 'interleave_evenly',
        'interleave_randomly', 'unique_everseen', 'unique_justseen',
        'duplicates_everseen', 'duplicates_justseen', 'classify_unique',
        'unique_in_window', 'unique_to_each', 'filter_except', 'map_except',
        'map_if', 'filter_map', 'always_iterable', 'always_reversible',
        'collapse', 'side_effect', 'sort_together', 'stagger', 'zip_offset',
        'unzip', 'value_chain', 'zip_broadcast', 'padded', 'repeat_each',
        'repeat_last', 'with_iter', 'intersperse', 'count_cycle',
        'mark_ends', 'longest_common_prefix', 'lstrip', 'rstrip', 'strip',
        'locate', 'rlocate', 'iter_index', 'extract', 'tabulate', 'loops',
        'doublestarmap', 'outer_product', 'join_mappings',
        'windowed_complete', 'all_unique', 'all_equal', 'iequals',
        'exactly_n', 'is_sorted', 'consecutive_groups', 'make_decorator',
        'takewhile_inclusive', 'iter_suppress', 'before_and_after',
        'first', 'last', 'nth_or_last', 'one', 'first_true', 'grouper',
        'roundrobin', 'partition', 'iter_except', 'quantify', 'pad_none',
        'padnone', 'ncycles', 'dotproduct', 'repeatfunc', 'take', 'tail',
        'consume', 'nth', 'prepend', 'flatten', 'batched', 'random_product',
        'random_permutation', 'random_combination',
        'random_combination_with_replacement', 'random_derangement',
        'sample', 'convolve', 'dft', 'idft', 'matmul', 'reshape',
        'polynomial_from_roots', 'polynomial_eval', 'polynomial_derivative',
        'sum_of_squares', 'totient', 'multinomial', 'running_median',
        'argmin', 'argmax', 'chunked_even', 'constrained_batches',
        'SequenceView', 'AbortThread',
    ]

    def test_all_exports(self):
        for name in self.EXPECTED:
            self.assertIn(name, mi.__all__, name)
            self.assertTrue(hasattr(mi, name), name)

    def test_version(self):
        self.assertEqual(mi.__version__, '10.8.0')


class StrictlyNMessageTests(unittest.TestCase):
    def test_too_many_message(self):
        with self.assertRaisesRegex(ValueError, 'too many items'):
            list(mi.strictly_n('abc', 2))

    def test_too_few_message(self):
        with self.assertRaisesRegex(ValueError, 'too few items'):
            list(mi.strictly_n('ab', 3))


class CombinatoricsTests(unittest.TestCase):
    """C10."""

    def test_distinct_permutations(self):
        self.assertEqual(
            sorted(mi.distinct_permutations([1, 0, 1])),
            [(0, 1, 1), (1, 0, 1), (1, 1, 0)],
        )
        self.assertEqual(
            sorted(mi.distinct_permutations([1, 0, 1], r=2)),
            [(0, 1), (1, 0), (1, 1)],
        )
        self.assertEqual(
            sorted(mi.distinct_permutations(range(3), r=2)),
            sorted(set(permutations(range(3), 2))),
        )
        self.assertEqual(
            mi.ilen(mi.distinct_permutations('abracadabra')),
            mi.multinomial(5, 2, 2, 1, 1),
        )

    def test_distinct_combinations(self):
        self.assertEqual(
            list(mi.distinct_combinations([0, 0, 1], 2)), [(0, 0), (0, 1)]
        )
        self.assertEqual(
            sorted(mi.distinct_combinations([0, 0, 1, 2], 2)),
            sorted(set(combinations([0, 0, 1, 2], 2))),
        )

    def test_derangements(self):
        self.assertEqual(
            sorted(mi.derangements(range(3), 2)), [(1, 0), (1, 2), (2, 0)]
        )
        self.assertEqual(
            sorted(mi.derangements([0, 2, 3], 2)), [(2, 0), (2, 3), (3, 0)]
        )
        self.assertEqual(
            list(mi.derangements(['Alice', 'Bob', 'Bob'])),
            [('Bob', 'Bob', 'Alice'), ('Bob', 'Alice', 'Bob')],
        )
        self.assertEqual(
            mi.ilen(mi.derangements(range(6))), round(factorial(6) / 2.718281828459045)
        )

    def test_nth_and_index_roundtrips(self):
        pools = [range(3), range(4), range(2)]
        products = list(product(*pools))
        for i in (0, 5, len(products) - 1):
            self.assertEqual(mi.nth_product(i, *pools), products[i])
            self.assertEqual(mi.product_index(products[i], *pools), i)
        perms = list(permutations('ghijk', 2))
        for i in (0, 5, len(perms) - 1):
            self.assertEqual(mi.nth_permutation('ghijk', 2, i), perms[i])
            self.assertEqual(mi.permutation_index(perms[i], 'ghijk'), i)
        combs = list(combinations(range(6), 3))
        for i in (0, 10, len(combs) - 1):
            self.assertEqual(mi.nth_combination(range(6), 3, i), combs[i])
            self.assertEqual(mi.combination_index(combs[i], range(6)), i)

    def test_nth_combination_with_replacement(self):
        self.assertEqual(
            mi.nth_combination_with_replacement(range(5), 3, 5), (0, 1, 1)
        )
        self.assertEqual(mi.combination_with_replacement_index('adf', 'abcdefg'), 20)

    def test_index_errors(self):
        with self.assertRaises(IndexError):
            mi.nth_product(100, range(2), range(2))
        with self.assertRaises(ValueError):
            mi.nth_permutation(range(3), 5, 0)
        with self.assertRaises(IndexError):
            mi.nth_permutation(range(3), 2, 100)
        with self.assertRaises(ValueError):
            mi.product_index([9], range(2))
        with self.assertRaises(ValueError):
            mi.combination_index('zz', 'abc')
        with self.assertRaises(ValueError):
            mi.permutation_index([1, 1], range(3))

    def test_partitions(self):
        self.assertEqual(
            [[''.join(p) for p in part] for part in mi.partitions('abc')],
            [['abc'], ['a', 'bc'], ['ab', 'c'], ['a', 'b', 'c']],
        )

    def test_set_partitions(self):
        self.assertEqual(
            [[''.join(p) for p in part] for part in mi.set_partitions('abc', 2)],
            [['a', 'bc'], ['ab', 'c'], ['b', 'ac']],
        )
        self.assertEqual(
            [[''.join(p) for p in part] for part in mi.set_partitions('abc')],
            [['abc'], ['a', 'bc'], ['ab', 'c'], ['b', 'ac'], ['a', 'b', 'c']],
        )
        self.assertEqual(
            [[''.join(p) for p in part] for part in mi.set_partitions('abc', min_size=2)],
            [['abc']],
        )
        self.assertEqual(
            len(list(mi.set_partitions('abc', max_size=2))), 4
        )

    def test_gray_product(self):
        self.assertEqual(
            list(mi.gray_product('AB', 'CD')),
            [('A', 'C'), ('B', 'C'), ('B', 'D'), ('A', 'D')],
        )
        result = list(mi.gray_product('ABC', 'XY', '01'))
        self.assertEqual(len(result), 12)
        self.assertEqual(len(set(result)), 12)
        for a, b in zip(result, result[1:]):
            self.assertEqual(sum(x != y for x, y in zip(a, b)), 1)
        with self.assertRaises(ValueError):
            list(mi.gray_product('A', 'BC'))

    def test_partial_product(self):
        self.assertEqual(
            list(mi.partial_product('AB', 'C', 'DEF')),
            [('A', 'C', 'D'), ('B', 'C', 'D'), ('B', 'C', 'E'), ('B', 'C', 'F')],
        )

    def test_circular_shifts(self):
        self.assertEqual(
            list(mi.circular_shifts(range(4))),
            [(0, 1, 2, 3), (1, 2, 3, 0), (2, 3, 0, 1), (3, 0, 1, 2)],
        )
        self.assertEqual(
            list(mi.circular_shifts(range(4), 2)), [(0, 1, 2, 3), (2, 3, 0, 1)]
        )
        self.assertEqual(
            list(mi.circular_shifts(range(4), -1)),
            [(0, 1, 2, 3), (3, 0, 1, 2), (2, 3, 0, 1), (1, 2, 3, 0)],
        )

    def test_random_derangement(self):
        for _ in range(20):
            d = mi.random_derangement(range(6))
            self.assertEqual(sorted(d), list(range(6)))
            self.assertTrue(all(d[i] != i for i in range(6)))
        self.assertEqual(mi.random_derangement([]), ())
        with self.assertRaises(IndexError):
            mi.random_derangement([1])


class NumberTheoryTests(unittest.TestCase):
    """C11: primes and factorization."""

    def test_is_prime(self):
        self.assertIs(mi.is_prime(37), True)
        self.assertIs(mi.is_prime(39), False)
        self.assertIs(mi.is_prime(1), False)
        self.assertIs(mi.is_prime(2), True)
        self.assertIs(mi.is_prime(18_446_744_073_709_551_557), True)
        self.assertEqual(list(mi.sieve(100)), list(filter(mi.is_prime, range(100))))

    def test_factor(self):
        self.assertEqual(list(mi.factor(360)), [2, 2, 2, 3, 3, 5])
        self.assertEqual(list(mi.factor(1)), [])
        self.assertEqual(list(mi.factor(97)), [97])
        n = 1000003 * 1000033
        self.assertEqual(list(mi.factor(n)), [1000003, 1000033])
        self.assertEqual(list(recipes._factor_trial(360)), [2, 2, 2, 3, 3, 5])
        self.assertIn(recipes._factor_pollard(91), (7, 13))

    def test_nth_prime(self):
        self.assertEqual(mi.nth_prime(0), 2)
        self.assertEqual(mi.nth_prime(100), 547)
        primes = list(mi.sieve(600))
        for i in (0, 1, 45, 46, 100):
            self.assertEqual(mi.nth_prime(i), primes[i])
        approx = mi.nth_prime(1000, approximate=True)
        self.assertTrue(mi.is_prime(approx))
        self.assertEqual(more._nth_prime_ub(25), 97.5)

    def test_helpers(self):
        self.assertEqual(recipes._shift_to_odd(40), (3, 5))
        self.assertIs(recipes._strong_probable_prime(561, 2), False)
        self.assertIs(recipes._strong_probable_prime(37, 2), True)

    def test_totient_multinomial(self):
        self.assertEqual(mi.totient(9), 6)
        self.assertEqual(mi.multinomial(3, 4, 2), 1260)
        self.assertEqual(mi.multinomial(5, 2, 2, 1, 1), 83160)
        self.assertEqual(mi.multinomial(1, 1, 1, 1, 1, 1, 1), factorial(7))


class MathOpsTests(unittest.TestCase):
    """C11: math operations."""

    def test_minmax(self):
        self.assertEqual(mi.minmax([3, 1, 5]), (1, 5))
        self.assertEqual(mi.minmax(4, 2, 6), (2, 6))
        self.assertEqual(mi.minmax([5, 30], key=str), (30, 5))
        self.assertEqual(mi.minmax([], default=(0, 0)), (0, 0))
        with self.assertRaises(ValueError):
            mi.minmax([])

    def test_polynomials(self):
        self.assertEqual(mi.polynomial_from_roots([5, -4, 3]), [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_eval([1, -4, -17, 60], 2.5), 8.125)
        self.assertEqual(mi.polynomial_derivative([1, -4, -17, 60]), [3, -8, -17])
        self.assertEqual(mi.sum_of_squares([10, 20, 30]), 1400)
        self.assertEqual(list(mi.convolve([1, -1, -20], [1, -3])), [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_eval([1, -4, -17, 60], Fraction(5, 2)), Fraction(65, 8))

    def test_dft_idft(self):
        import cmath

        xarr = [1, 2 - 1j, -1j, -1 + 2j]
        Xarr = [2, -2 - 2j, -2j, 4 + 4j]
        self.assertTrue(all(map(cmath.isclose, mi.dft(xarr), Xarr)))
        self.assertTrue(all(map(cmath.isclose, mi.idft(Xarr), xarr)))

    def test_matmul_reshape(self):
        self.assertEqual(
            list(mi.matmul([(7, 5), (3, 5)], [(2, 5), (7, 9)])),
            [(49, 80), (41, 60)],
        )
        matrix = [(0, 1), (2, 3), (4, 5)]
        self.assertEqual(list(mi.reshape(matrix, 3)), [(0, 1, 2), (3, 4, 5)])
        self.assertEqual(list(mi.reshape(matrix, (2, 3))), [(0, 1, 2), (3, 4, 5)])
        self.assertEqual(list(mi.reshape(matrix, (6,))), [0, 1, 2, 3, 4, 5])
        self.assertEqual(
            list(mi.reshape(matrix, (2, 1, 3, 1))),
            [(((0,), (1,), (2,)),), (((3,), (4,), (5,)),)],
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
            list(recipes._running_median_minheap_only(iter([5.0, 9.0, 4.0, 12.0]))),
            [5.0, 7.0, 5.0, 7.0],
        )
        self.assertEqual(
            list(recipes._running_median_windowed(iter([5.0, 9.0, 4.0, 12.0]), 3)),
            [5.0, 7.0, 5.0, 9.0],
        )

    def test_argmin_argmax(self):
        self.assertEqual(mi.argmin('efghabcdijkl'), 4)
        self.assertEqual(mi.argmax('abcdefghabcd'), 7)
        self.assertEqual(mi.argmin([35, 30, 10, 9, 1], key=lambda x: x**2 - 20*x + 150), 2)

    def test_outer_product(self):
        from operator import mul

        self.assertEqual(
            list(mi.outer_product(mul, range(1, 4), range(1, 6))),
            [(1, 2, 3, 4, 5), (2, 4, 6, 8, 10), (3, 6, 9, 12, 15)],
        )


class MiscWrapperTests(unittest.TestCase):
    """C11: ranges, wrappers, and remaining utilities."""

    def test_numeric_range(self):
        self.assertEqual(list(mi.numeric_range(3.5)), [0.0, 1.0, 2.0, 3.0])
        self.assertEqual(
            list(mi.numeric_range(Decimal('2.1'), Decimal('5.1'))),
            [Decimal('2.1'), Decimal('3.1'), Decimal('4.1')],
        )
        self.assertEqual(
            list(mi.numeric_range(Fraction(1, 2), Fraction(5, 2), Fraction(1, 2))),
            [Fraction(1, 2), Fraction(1), Fraction(3, 2), Fraction(2)],
        )
        self.assertEqual(list(mi.numeric_range(3, -1, -1.0)), [3.0, 2.0, 1.0, 0.0])
        with self.assertRaises(ValueError):
            mi.numeric_range(0, 5, 0)
        nr = mi.numeric_range(3.5)
        self.assertEqual(len(nr), 4)
        self.assertEqual(nr[-1], 3.0)
        self.assertEqual(list(reversed(nr)), [3.0, 2.0, 1.0, 0.0])
        self.assertIn(2.0, nr)
        self.assertNotIn(3.7, nr)
        self.assertEqual(nr.index(2.0), 2)
        self.assertEqual(nr.count(2.0), 1)
        self.assertEqual(list(nr[1:3]), [1.0, 2.0])
        self.assertEqual(nr, mi.numeric_range(0.0, 3.5, 1.0))
        import datetime

        it = iter(mi.numeric_range(
            datetime.datetime(2019, 1, 1),
            datetime.datetime(2019, 1, 3),
            datetime.timedelta(days=1),
        ))
        self.assertEqual(next(it), datetime.datetime(2019, 1, 1))
        self.assertEqual(next(it), datetime.datetime(2019, 1, 2))

    def test_time_limited(self):
        from time import sleep

        def generator():
            yield 1
            yield 2
            sleep(0.2)
            yield 3

        it = mi.time_limited(0.1, generator())
        self.assertEqual(list(it), [1, 2])
        self.assertTrue(it.timed_out)
        self.assertEqual(list(mi.time_limited(0, iter([1, 2]))), [])

    def test_callback_iter(self):
        def func(callback=None):
            for i, c in [(1, 'a'), (2, 'b'), (3, 'c')]:
                if callback:
                    callback(i, c)
            return 4

        with mi.callback_iter(func) as it:
            self.assertEqual(
                [args for args, kwargs in it], [(1, 'a'), (2, 'b'), (3, 'c')]
            )
        self.assertTrue(it.done)
        self.assertEqual(it.result, 4)

    def test_callback_iter_error(self):
        def bad(callback=None):
            callback(1)
            raise RuntimeError('boom')

        with mi.callback_iter(bad) as it:
            self.assertEqual([args for args, kwargs in it], [(1,)])
        with self.assertRaises(RuntimeError):
            it.result

    def test_sample(self):
        self.assertEqual(sorted(mi.sample(range(10), 10)), list(range(10)))
        self.assertEqual(len(mi.sample(range(100), 5)), 5)
        self.assertEqual(len(set(mi.sample(range(100), 5))), 5)
        self.assertEqual(sorted(mi.sample(range(3), 5)), [0, 1, 2])
        with self.assertRaises(ValueError):
            mi.sample(range(3), 5, strict=True)
        self.assertEqual(mi.sample(range(5), 2, weights=[1, 0, 0, 0, 0]), [0])
        counted = mi.sample('ABC', 4, counts=[2, 1, 3])
        self.assertEqual(len(counted), 4)
        self.assertLessEqual(counted.count('A'), 2)
        self.assertLessEqual(counted.count('B'), 1)

    def test_wrappers(self):
        self.assertEqual(list(mi.always_iterable(1)), [1])
        self.assertEqual(list(mi.always_iterable(None)), [])
        self.assertEqual(list(mi.always_iterable('foo')), ['foo'])
        self.assertEqual(list(mi.always_reversible(x for x in range(3))), [2, 1, 0])
        self.assertEqual(
            list(mi.collapse([(1, 2), ([3, 4], [[5], [6]])])), [1, 2, 3, 4, 5, 6]
        )
        self.assertEqual(
            list(mi.value_chain(1, 2, 3, [4, 5, 6])), [1, 2, 3, 4, 5, 6]
        )
        self.assertEqual(
            list(mi.zip_broadcast([1, 2, 3], ['a', 'b', 'c'], '_')),
            [(1, 'a', '_'), (2, 'b', '_'), (3, 'c', '_')],
        )
        with self.assertRaises(ValueError):
            list(mi.zip_broadcast([1, 2], [1], strict=True))
        from itertools import islice

        self.assertEqual(list(islice(mi.repeat_last(range(3)), 5)), [0, 1, 2, 2, 2])
        self.assertEqual(
            list(mi.intersperse('!', [1, 2, 3])), [1, '!', 2, '!', 3]
        )
        self.assertEqual(
            list(mi.count_cycle('AB', 2)), [(0, 'A'), (0, 'B'), (1, 'A'), (1, 'B')]
        )
        self.assertEqual(
            list(mi.mark_ends('ABC')),
            [(True, False, 'A'), (False, False, 'B'), (False, True, 'C')],
        )
        self.assertEqual(''.join(mi.longest_common_prefix(['abcd', 'abc', 'abf'])), 'ab')
        pred = lambda x: x in {None, False, ''}
        data = (None, False, None, 1, 2, None, 3, False, None)
        self.assertEqual(list(mi.lstrip(data, pred)), [1, 2, None, 3, False, None])
        self.assertEqual(list(mi.rstrip(data, pred)), [None, False, None, 1, 2, None, 3])
        self.assertEqual(list(mi.strip(data, pred)), [1, 2, None, 3])

    def test_selection_extras(self):
        self.assertEqual(list(mi.locate([0, 1, 1, 0, 1, 0, 0])), [1, 2, 4])
        self.assertEqual(list(mi.rlocate([0, 1, 1, 0, 1, 0, 0])), [4, 2, 1])
        self.assertEqual(list(mi.iter_index('AABCADEAF', 'A', 1, 7)), [1, 4])
        self.assertEqual(list(mi.extract('abcdefghijklmnopqrstuvwxyz', [7, 4, 11, 11, 14])), list('hello'))
        with self.assertRaises(IndexError):
            list(mi.extract('abc', [5]))
        with self.assertRaises(ValueError):
            list(mi.extract('abc', [-1]))
        self.assertTrue(mi.all_unique('ABCb'))
        self.assertFalse(mi.all_unique('ABCb', str.lower))
        self.assertTrue(mi.is_sorted([1, 2, 2]))
        self.assertFalse(mi.is_sorted([1, 2, 2], strict=True))
        self.assertTrue(mi.exactly_n([True, True, False], 2))
        self.assertEqual(
            [list(g) for g in mi.consecutive_groups([1, 10, 11, 12, 20])],
            [[1], [10, 11, 12], [20]],
        )
        self.assertEqual(
            list(mi.windowed_complete(range(5), 3)),
            [
                ((), (0, 1, 2), (3, 4)),
                ((0,), (1, 2, 3), (4,)),
                ((0, 1), (2, 3, 4), ()),
            ],
        )
        self.assertEqual(
            list(mi.takewhile_inclusive(lambda x: x < 5, [1, 4, 6, 4, 1])), [1, 4, 6]
        )
        self.assertEqual(
            list(mi.filter_map(lambda s: int(s) if s.isnumeric() else None, ['1', 'a', '2'])),
            [1, 2],
        )
        self.assertEqual(
            list(mi.doublestarmap(lambda a, b: a + b, [{'a': 1, 'b': 2}, {'a': 40, 'b': 60}])),
            [3, 100],
        )
        self.assertEqual(sum(1 for _ in mi.loops(5)), 5)
        self.assertEqual(
            mi.join_mappings(score={'elliot': 50}, time={'elliot': 30}),
            {'elliot': {'score': 50, 'time': 30}},
        )
        self.assertEqual(
            set(map(frozenset, mi.powerset_of_sets([1, 1, 0]))),
            {frozenset(), frozenset([0]), frozenset([1]), frozenset([0, 1])},
        )
        self.assertEqual(
            list(mi.constrained_batches([b'12345', b'123', b'12345678', b'1', b'1', b'12', b'1'], 10)),
            [(b'12345', b'123'), (b'12345678', b'1', b'1'), (b'12', b'1')],
        )
        with self.assertRaises(ValueError):
            list(mi.constrained_batches([b'12345678901'], 10))

    def test_sort_stagger_unzip(self):
        self.assertEqual(
            mi.sort_together([(4, 3, 2, 1), ('a', 'b', 'c', 'd')]),
            [(1, 2, 3, 4), ('d', 'c', 'b', 'a')],
        )
        with self.assertRaises(ValueError):
            mi.sort_together([(1, 2), (1,)], strict=True)
        self.assertEqual(
            list(mi.stagger([0, 1, 2, 3])),
            [(None, 0, 1), (0, 1, 2), (1, 2, 3)],
        )
        self.assertEqual(
            list(mi.stagger([0, 1, 2, 3], longest=True)),
            [(None, 0, 1), (0, 1, 2), (1, 2, 3), (2, 3, None), (3, None, None)],
        )
        self.assertEqual(
            list(mi.zip_offset('0123', 'abcdef', offsets=(0, 1))),
            [('0', 'b'), ('1', 'c'), ('2', 'd'), ('3', 'e')],
        )
        letters, numbers = mi.unzip([('a', 1), ('b', 2), ('c', 3)])
        self.assertEqual(list(letters), ['a', 'b', 'c'])
        self.assertEqual(list(numbers), [1, 2, 3])
        self.assertEqual(
            [''.join(s) for s in mi.substrings('more')],
            ['m', 'o', 'r', 'e', 'mo', 'or', 're', 'mor', 'ore', 'more'],
        )
        self.assertEqual(
            list(mi.subslices('ABC')),
            [['A'], ['A', 'B'], ['A', 'B', 'C'], ['B'], ['B', 'C'], ['C']],
        )
        self.assertEqual(mi.unique_to_each({'A', 'B'}, {'B', 'C'}, {'B', 'D'}), [['A'], ['C'], ['D']])
        it = iter('ABCdEfGhI')
        upper, rest = mi.before_and_after(str.isupper, it)
        self.assertEqual(''.join(upper), 'ABC')
        self.assertEqual(''.join(rest), 'dEfGhI')


if __name__ == '__main__':
    unittest.main()
