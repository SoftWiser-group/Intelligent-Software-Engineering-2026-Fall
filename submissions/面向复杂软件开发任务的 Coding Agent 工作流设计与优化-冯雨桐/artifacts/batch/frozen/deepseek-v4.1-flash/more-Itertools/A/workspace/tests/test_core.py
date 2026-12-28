"""Small, reproducible evaluation suite for More-Itertools."""
import unittest
from itertools import count, islice

import more_itertools as mi
from more_itertools import recipes


class ChunkingTests(unittest.TestCase):
    def test_chunked(self):
        self.assertEqual(
            list(mi.chunked('ABCDEF', 3)),
            [['A', 'B', 'C'], ['D', 'E', 'F']],
        )

    def test_chunked_strict(self):
        with self.assertRaises(ValueError):
            list(mi.chunked('ABCDE', 3, strict=True))

    def test_ichunked(self):
        self.assertEqual(
            [list(chunk) for chunk in mi.ichunked(range(7), 3)],
            [[0, 1, 2], [3, 4, 5], [6]],
        )


class WindowTests(unittest.TestCase):
    def test_windowed(self):
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5], 3)),
            [(1, 2, 3), (2, 3, 4), (3, 4, 5)],
        )

    def test_windowed_fill_and_step(self):
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2)),
            [(1, 2, 3), (3, 4, 5), (5, 6, '!')],
        )

    def test_pairwise_triplewise(self):
        self.assertEqual(list(mi.pairwise('ABC')), [('A', 'B'), ('B', 'C')])
        self.assertEqual(
            list(mi.triplewise('ABCDE')),
            [('A', 'B', 'C'), ('B', 'C', 'D'), ('C', 'D', 'E')],
        )


class LookaheadTests(unittest.TestCase):
    def test_peekable(self):
        p = mi.peekable(['a', 'b'])
        self.assertEqual(p.peek(), 'a')
        p.prepend('z')
        self.assertEqual(list(p), ['z', 'a', 'b'])

    def test_seekable(self):
        it = mi.seekable((str(n) for n in count()))
        self.assertEqual([next(it), next(it), next(it)], ['0', '1', '2'])
        it.seek(0)
        self.assertEqual([next(it), next(it)], ['0', '1'])

    def test_spy(self):
        head, it = mi.spy('abcdefg', 2)
        self.assertEqual(head, ['a', 'b'])
        self.assertEqual(list(it), list('abcdefg'))


class RecipeTests(unittest.TestCase):
    def test_take_and_sliding_window(self):
        self.assertEqual(mi.take(3, count()), [0, 1, 2])
        self.assertEqual(
            list(recipes.sliding_window(range(6), 4)),
            [(0, 1, 2, 3), (1, 2, 3, 4), (2, 3, 4, 5)],
        )

    def test_combinatorics(self):
        self.assertEqual(
            sorted(mi.distinct_permutations([1, 0, 1])),
            [(0, 1, 1), (1, 0, 1), (1, 1, 0)],
        )
        self.assertEqual(mi.nth_combination(range(5), 3, 5), (0, 3, 4))

    def test_numeric_range(self):
        self.assertEqual(list(mi.numeric_range(3.5)), [0.0, 1.0, 2.0, 3.0])


if __name__ == '__main__':
    unittest.main()
