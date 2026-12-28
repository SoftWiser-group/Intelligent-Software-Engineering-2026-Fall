import doctest
import itertools
import unittest

from itertools import count, islice

import more_itertools as mi
import more_itertools.more as more_mod
import more_itertools.recipes as recipes_mod


class ChunkedTests(unittest.TestCase):
    def test_spec_example(self):
        self.assertEqual(
            list(mi.chunked('ABCDEF', 3)), [['A', 'B', 'C'], ['D', 'E', 'F']]
        )

    def test_uneven(self):
        self.assertEqual(
            list(mi.chunked([1, 2, 3, 4, 5, 6, 7, 8], 3)),
            [[1, 2, 3], [4, 5, 6], [7, 8]],
        )

    def test_strict(self):
        with self.assertRaises(ValueError):
            list(mi.chunked([1, 2, 3, 4], 3, strict=True))
        self.assertEqual(
            list(mi.chunked([1, 2, 3, 4], 2, strict=True)), [[1, 2], [3, 4]]
        )
        with self.assertRaises(ValueError):
            mi.chunked([1], None, strict=True)

    def test_ichunked_lazy_and_out_of_order(self):
        chunks = mi.ichunked(count(), 4)
        c1, c2, c3 = next(chunks), next(chunks), next(chunks)
        self.assertEqual(list(c2), [4, 5, 6, 7])
        self.assertEqual(list(c1), [0, 1, 2, 3])
        self.assertEqual(list(c3), [8, 9, 10, 11])

    def test_sliced(self):
        self.assertEqual(
            list(mi.sliced((1, 2, 3, 4, 5, 6, 7), 3)),
            [(1, 2, 3), (4, 5, 6), (7,)],
        )
        with self.assertRaises(ValueError):
            list(mi.sliced('abcde', 2, strict=True))

    def test_split_at(self):
        self.assertEqual(
            list(mi.split_at('abcdcba', lambda x: x == 'b')),
            [['a'], ['c', 'd', 'c'], ['a']],
        )
        self.assertEqual(
            list(mi.split_at(range(10), lambda n: n % 2 == 1, maxsplit=2)),
            [[0], [2], [4, 5, 6, 7, 8, 9]],
        )
        self.assertEqual(
            list(
                mi.split_at(
                    'abcdcba', lambda x: x == 'b', keep_separator=True
                )
            ),
            [['a'], ['b'], ['c', 'd', 'c'], ['b'], ['a']],
        )

    def test_split_variants(self):
        self.assertEqual(
            list(mi.split_before('OneTwo', str.isupper)),
            [['O', 'n', 'e'], ['T', 'w', 'o']],
        )
        self.assertEqual(
            list(mi.split_after(range(10), lambda n: n % 3 == 0, maxsplit=2)),
            [[0], [1, 2, 3], [4, 5, 6, 7, 8, 9]],
        )
        self.assertEqual(
            list(mi.split_into([1, 2, 3, 4], [1, 2, 3, 4])),
            [[1], [2, 3], [4], []],
        )

    def test_chunked_even(self):
        self.assertEqual(
            list(mi.chunked_even([1, 2, 3, 4, 5, 6, 7], 3)),
            [[1, 2, 3], [4, 5], [6, 7]],
        )

    def test_distribute_divide(self):
        self.assertEqual(
            [list(c) for c in mi.distribute(3, [1, 2, 3, 4, 5, 6, 7])],
            [[1, 4, 7], [2, 5], [3, 6]],
        )
        self.assertEqual(
            [list(c) for c in mi.divide(3, [1, 2, 3, 4, 5, 6, 7])],
            [[1, 2, 3], [4, 5], [6, 7]],
        )


class LookaheadTests(unittest.TestCase):
    def test_peekable(self):
        p = mi.peekable(['a', 'b'])
        self.assertEqual(p.peek(), 'a')
        self.assertEqual(next(p), 'a')
        self.assertEqual(mi.peekable([]).peek('hi'), 'hi')

    def test_peekable_prepend_and_index(self):
        p = mi.peekable([1, 2, 3])
        p.prepend(10, 11, 12)
        self.assertEqual(next(p), 10)
        self.assertEqual(p.peek(), 11)
        self.assertEqual(list(p), [11, 12, 1, 2, 3])
        p = mi.peekable('abcd')
        self.assertEqual(p[1], 'b')
        self.assertEqual(p[-1], 'd')
        self.assertEqual(p[1:3], ['b', 'c'])
        self.assertEqual(next(p), 'a')

    def test_peekable_bool(self):
        p = mi.peekable('a')
        self.assertTrue(p)
        list(p)
        self.assertFalse(p)

    def test_peekable_empty_next(self):
        p = mi.peekable([])
        with self.assertRaises(StopIteration):
            p.peek()
        p.prepend(1)
        self.assertEqual(next(p), 1)

    def test_spy(self):
        head, it = mi.spy('abcdefg', 2)
        self.assertEqual(head, ['a', 'b'])
        self.assertEqual(''.join(it), 'abcdefg')
        head, it = mi.spy([1, 2, 3], 10)
        self.assertEqual(head, [1, 2, 3])
        self.assertEqual(list(it), [1, 2, 3])

    def test_seekable_reset_and_forward(self):
        it = mi.seekable(str(n) for n in count())
        self.assertEqual((next(it), next(it), next(it)), ('0', '1', '2'))
        it.seek(0)
        self.assertEqual((next(it), next(it), next(it)), ('0', '1', '2'))
        it = mi.seekable(str(n) for n in range(20))
        it.seek(10)
        self.assertEqual(next(it), '10')
        it.seek(20)
        self.assertEqual(list(it), [])
        it.seek(0)
        self.assertEqual(next(it), '0')

    def test_seekable_relative(self):
        it = mi.seekable(str(n) for n in range(20))
        next(it), next(it), next(it)
        it.relative_seek(2)
        self.assertEqual(next(it), '5')
        it.relative_seek(-3)
        self.assertEqual(next(it), '3')
        it.relative_seek(-3)
        self.assertEqual(next(it), '1')

    def test_seekable_peek_bool(self):
        it = mi.seekable('1234')
        self.assertEqual(it.peek(), '1')
        self.assertEqual(list(it), ['1', '2', '3', '4'])
        self.assertEqual(it.peek(default='empty'), 'empty')
        self.assertFalse(it)

    def test_seekable_elements_and_maxlen(self):
        it = mi.seekable(str(n) for n in range(10))
        next(it), next(it), next(it)
        elements = it.elements()
        self.assertEqual(list(elements), ['0', '1', '2'])
        next(it)
        self.assertEqual(list(elements), ['0', '1', '2', '3'])
        it = mi.seekable((str(n) for n in count()), maxlen=2)
        for _ in range(4):
            next(it)
        self.assertEqual(list(it.elements()), ['2', '3'])
        it.seek(0)
        self.assertEqual([next(it) for _ in range(4)], ['2', '3', '4', '5'])
        self.assertEqual(next(it), '6')


class WindowTests(unittest.TestCase):
    def test_windowed(self):
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5], 3)),
            [(1, 2, 3), (2, 3, 4), (3, 4, 5)],
        )
        self.assertEqual(list(mi.windowed([1, 2, 3], 4)), [(1, 2, 3, None)])
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2)),
            [(1, 2, 3), (3, 4, 5), (5, 6, '!')],
        )
        self.assertEqual(list(mi.windowed([], 3)), [])
        self.assertEqual(list(mi.windowed([1], 0)), [()])
        with self.assertRaises(ValueError):
            list(mi.windowed([1], -1))

    def test_windowed_large_step(self):
        self.assertEqual(
            list(mi.windowed(range(10), 2, step=4)),
            [(0, 1), (4, 5), (8, 9)],
        )

    def test_pairwise_triplewise(self):
        self.assertEqual(
            list(mi.pairwise('ABC')), [('A', 'B'), ('B', 'C')]
        )
        self.assertEqual(
            list(mi.triplewise('ABCDE')),
            [('A', 'B', 'C'), ('B', 'C', 'D'), ('C', 'D', 'E')],
        )

    def test_sliding_window(self):
        for n in (0, 1, 2, 5, 25):
            expected = [
                tuple(range(i, i + n)) for i in range(0, 30 - n + 1)
            ]
            if n == 0:
                expected = [()]
            self.assertEqual(list(mi.sliding_window(range(30), n)), expected)

    def test_stagger_zip_offset(self):
        self.assertEqual(
            list(mi.stagger([0, 1, 2, 3])),
            [(None, 0, 1), (0, 1, 2), (1, 2, 3)],
        )
        self.assertEqual(
            list(mi.zip_offset('0123', 'abcdef', offsets=(0, 1), longest=True)),
            [('0', 'b'), ('1', 'c'), ('2', 'd'), ('3', 'e'), (None, 'f')],
        )

    def test_windowed_complete(self):
        self.assertEqual(
            list(mi.windowed_complete(range(4), 2)),
            [((), (0, 1), (2, 3)), ((0,), (1, 2), (3,)), ((0, 1), (2, 3), ())],
        )


class ApiTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(mi.__version__, '10.8.0')

    def test_all_exports_resolve(self):
        for name in more_mod.__all__ + recipes_mod.__all__:
            self.assertTrue(hasattr(mi, name), name)

    def test_helpers(self):
        self.assertEqual(mi.first([0, 1]), 0)
        self.assertEqual(mi.last([0, 1, 2]), 2)
        self.assertEqual(mi.nth_or_last([0, 1], 2), 1)
        with self.assertRaises(ValueError):
            mi.first([])
        self.assertEqual(mi.one([5]), 5)
        with self.assertRaises(ValueError):
            mi.one([1, 2])

    def test_chaining(self):
        out = [
            sum(w)
            for w in mi.windowed(
                mi.flatten(mi.chunked(range(10), 5)), 3, fillvalue=0, step=3
            )
        ]
        self.assertEqual(out, [3, 12, 21, 9])


class CombinatoricsTests(unittest.TestCase):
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
            mi.ilen(mi.distinct_permutations('abracadabra')), 83160
        )

    def test_index_roundtrips(self):
        pool = 'abcde'
        for r in range(4):
            combos = list(itertools.combinations(pool, r))
            for i, c in enumerate(combos):
                self.assertEqual(mi.nth_combination(pool, r, i), c)
                self.assertEqual(mi.combination_index(c, pool), i)
            cwr = list(itertools.combinations_with_replacement(pool, r))
            for i, c in enumerate(cwr):
                self.assertEqual(
                    mi.nth_combination_with_replacement(pool, r, i), c
                )
                self.assertEqual(
                    mi.combination_with_replacement_index(c, pool), i
                )
            perms = list(itertools.permutations(pool, r))
            for i, p in enumerate(perms):
                self.assertEqual(mi.nth_permutation(pool, r, i), p)
        self.assertEqual(mi.permutation_index([1, 3, 2], range(5)), 19)
        prods = list(itertools.product(range(2), range(3), range(2)))
        for i, p in enumerate(prods):
            self.assertEqual(mi.nth_product(i, range(2), range(3), range(2)), p)
            self.assertEqual(
                mi.product_index(p, range(2), range(3), range(2)), i
            )

    def test_derangements_and_partitions(self):
        self.assertEqual(mi.ilen(mi.derangements(range(5))), 44)
        self.assertEqual(
            sorted(mi.derangements(range(3), 2)), [(1, 0), (1, 2), (2, 0)]
        )
        self.assertEqual(mi.ilen(mi.set_partitions(range(5))), 52)
        self.assertEqual(mi.ilen(mi.partitions(range(5))), 16)
        d = mi.random_derangement(range(6))
        self.assertTrue(all(i != x for i, x in enumerate(d)))

    def test_gray_and_partial_product(self):
        got = list(mi.gray_product('AB', 'CD', 'EF'))
        self.assertEqual(len(set(got)), 8)
        for a, b in zip(got, got[1:]):
            self.assertEqual(sum(x != y for x, y in zip(a, b)), 1)
        self.assertEqual(
            list(mi.partial_product('AB', 'C', 'DEF')),
            [('A', 'C', 'D'), ('B', 'C', 'D'), ('B', 'C', 'E'), ('B', 'C', 'F')],
        )

    def test_distinct_combinations(self):
        self.assertEqual(
            list(mi.distinct_combinations([0, 0, 1], 2)), [(0, 0), (0, 1)]
        )


class MiscTests(unittest.TestCase):
    def test_numeric_range(self):
        self.assertEqual(list(mi.numeric_range(3.5)), [0.0, 1.0, 2.0, 3.0])
        r = mi.numeric_range(3, -1, -1.0)
        self.assertEqual(list(r), [3.0, 2.0, 1.0, 0.0])
        self.assertEqual(list(reversed(r)), [0.0, 1.0, 2.0, 3.0])
        self.assertEqual(len(r), 4)
        self.assertIn(2.0, r)
        with self.assertRaises(ValueError):
            mi.numeric_range(0, 1, 0)

    def test_islice_extended(self):
        self.assertEqual(
            list(mi.islice_extended('abcdefgh', -4, -1)), ['e', 'f', 'g']
        )
        self.assertEqual(
            list(mi.islice_extended(count(), 110, 99, -2)),
            [110, 108, 106, 104, 102, 100],
        )
        data = list(range(12))
        for start in (None, -9, -3, 0, 2, 7, 20):
            for stop in (None, -9, -2, 0, 3, 8, 20):
                for step in (None, 1, 2, 3, -1, -2, -5):
                    self.assertEqual(
                        list(mi.islice_extended(data)[start:stop:step]),
                        data[start:stop:step],
                        (start, stop, step),
                    )

    def test_run_length(self):
        enc = list(mi.run_length.encode('abbcccdddd'))
        self.assertEqual(enc, [('a', 1), ('b', 2), ('c', 3), ('d', 4)])
        self.assertEqual(
            ''.join(mi.run_length.decode(enc)), 'abbcccdddd'
        )

    def test_callback_iter(self):
        def func(callback=None):
            for i, c in [(1, 'a'), (2, 'b'), (3, 'c')]:
                callback(i, c)
            return 4

        with mi.callback_iter(func) as it:
            got = [args for args, _ in it]
        self.assertEqual(got, [(1, 'a'), (2, 'b'), (3, 'c')])
        self.assertTrue(it.done)
        self.assertEqual(it.result, 4)

    def test_time_limited(self):
        self.assertEqual(list(mi.time_limited(0, [1, 2])), [])
        it = mi.time_limited(10, [1, 2])
        self.assertEqual(list(it), [1, 2])
        self.assertFalse(it.timed_out)

    def test_countable_and_consumer(self):
        it = mi.countable(range(5))
        next(it), next(it)
        self.assertEqual(it.items_seen, 2)

        @mi.consumer
        def acc(out):
            while True:
                out.append((yield))

        out = []
        g = acc(out)
        g.send(1)
        self.assertEqual(out, [1])

    def test_make_decorator(self):
        chunker = mi.make_decorator(mi.chunked, result_index=0)

        @chunker(3)
        def f(n):
            return iter(range(n))

        self.assertEqual(list(f(7)), [[0, 1, 2], [3, 4, 5], [6]])

    def test_sampling(self):
        s = mi.sample(range(100), 5)
        self.assertEqual(len(set(s)), 5)
        self.assertEqual(sorted(mi.sample(range(3), 10)), [0, 1, 2])
        with self.assertRaises(ValueError):
            mi.sample(range(3), 10, strict=True)
        w = mi.sample(range(10), 3, weights=[1] * 10)
        self.assertEqual(len(set(w)), 3)
        c = mi.sample('ab', 3, counts=[3, 4])
        self.assertEqual(len(c), 3)
        self.assertTrue(set(c) <= {'a', 'b'})
        # zero-weight items are never chosen when enough others exist
        for _ in range(20):
            self.assertNotIn(
                0, mi.sample(range(6), 3, weights=[0, 1, 1, 1, 1, 1])
            )

    def test_misc_functions(self):
        self.assertEqual(
            list(mi.interleave_evenly([[1, 2, 3], [4, 5], [6, 7, 8]])),
            [1, 6, 4, 2, 7, 3, 8, 5],
        )
        self.assertEqual(
            list(mi.collapse([(1, 2), ([3, 4], [[5], [6]])])),
            [1, 2, 3, 4, 5, 6],
        )
        self.assertEqual(mi.minmax([3, 1, 5]), (1, 5))
        self.assertEqual(
            mi.sort_together([(4, 3, 2, 1), ('a', 'b', 'c', 'd')]),
            [(1, 2, 3, 4), ('d', 'c', 'b', 'a')],
        )
        self.assertEqual(
            list(mi.constrained_batches([b'12345', b'123', b'12345678', b'1'], 10)),
            [(b'12345', b'123'), (b'12345678', b'1')],
        )
        self.assertEqual(
            mi.join_mappings(a={'x': 1}, b={'x': 2}), {'x': {'a': 1, 'b': 2}}
        )
        self.assertEqual(list(mi.extract('abcdef', [3, 0, 3])), ['d', 'a', 'd'])
        self.assertEqual(list(mi.circular_shifts(range(3))),
                         [(0, 1, 2), (1, 2, 0), (2, 0, 1)])
        self.assertEqual(
            list(mi.strictly_n('abcd', 4)), ['a', 'b', 'c', 'd']
        )
        with self.assertRaises(ValueError):
            list(mi.strictly_n('ab', 3))
        self.assertEqual(
            list(mi.unique_in_window([0, 1, 0, 2, 3, 0], 3)), [0, 1, 2, 3, 0]
        )
        self.assertEqual(
            list(mi.duplicates_justseen('mississippi')), ['s', 's', 'p']
        )

    def test_private_helpers(self):
        data = iter('abcdef')
        self.assertEqual(
            list(more_mod._islice_helper(data, slice(-3, None))),
            ['d', 'e', 'f'],
        )
        source = iter(range(6))
        chunk1, ensure1 = more_mod._ichunk(source, 2)
        self.assertTrue(ensure1())
        self.assertEqual([next(chunk1) for _ in range(2)], [0, 1])
        ensure1(None)
        chunk2, ensure2 = more_mod._ichunk(source, 2)
        self.assertTrue(ensure2())
        self.assertEqual([next(chunk2) for _ in range(2)], [2, 3])
        items = more_mod._sample_counted(
            iter('ABC'), 2, counts=iter([2, 1, 3]), strict=False
        )
        self.assertEqual(len(items), 2)
        # p_25 == 97, so any valid upper bound must exceed it
        self.assertGreater(more_mod._nth_prime_ub(25), 97)


def load_tests(loader, tests, ignore):
    for mod in (more_mod, recipes_mod):
        tests.addTests(
            doctest.DocTestSuite(
                mod,
                globs={**vars(mi), **vars(mod)},
                optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE,
            )
        )
    return tests


class PowersetOfSetsTests(unittest.TestCase):
    def test_powerset_of_sets(self):
        self.assertEqual(
            list(mi.powerset_of_sets(iter([1, 1, 0]))),
            [set(), {1}, {0}, {0, 1}],
        )
        self.assertEqual(
            list(mi.powerset_of_sets([1, 2], baseset=frozenset))[-1],
            frozenset({1, 2}),
        )


if __name__ == '__main__':
    unittest.main()
