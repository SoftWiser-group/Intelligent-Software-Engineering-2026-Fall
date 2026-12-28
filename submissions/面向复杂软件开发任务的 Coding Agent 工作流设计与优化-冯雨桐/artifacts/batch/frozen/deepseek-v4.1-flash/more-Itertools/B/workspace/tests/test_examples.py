"""Reproducible examples and regression checks for More Itertools."""
import unittest
from itertools import count, islice

import more_itertools as mi


class CoreExamplesTests(unittest.TestCase):
    def test_chunked(self):
        self.assertEqual(
            list(mi.chunked("ABCDEF", 3)),
            [["A", "B", "C"], ["D", "E", "F"]],
        )
        self.assertEqual(
            list(mi.chunked([1, 2, 3, 4, 5, 6, 7, 8], 3)),
            [[1, 2, 3], [4, 5, 6], [7, 8]],
        )
        with self.assertRaises(ValueError):
            list(mi.chunked([1, 2, 3, 4], 3, strict=True))

    def test_lazy_chunks(self):
        self.assertEqual(
            [list(chunk) for chunk in mi.ichunked(range(5), 2)],
            [[0, 1], [2, 3], [4]],
        )

    def test_windowed(self):
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5], 3)),
            [(1, 2, 3), (2, 3, 4), (3, 4, 5)],
        )
        self.assertEqual(list(mi.windowed([1, 2, 3], 4)), [(1, 2, 3, None)])
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5, 6], 3, fillvalue="!", step=2)),
            [(1, 2, 3), (3, 4, 5), (5, 6, "!")],
        )

    def test_peekable(self):
        p = mi.peekable(["a", "b"])
        self.assertEqual(p.peek(), "a")
        self.assertEqual(next(p), "a")
        p.prepend(10, 11)
        self.assertEqual((next(p), next(p)), (10, 11))
        p = mi.peekable([])
        self.assertEqual(p.peek("empty"), "empty")

    def test_seekable(self):
        it = mi.seekable(str(n) for n in count())
        self.assertEqual((next(it), next(it), next(it)), ("0", "1", "2"))
        it.seek(0)
        self.assertEqual((next(it), next(it), next(it)), ("0", "1", "2"))

    def test_spy(self):
        head, it = mi.spy("abcdefg", 2)
        self.assertEqual(head, ["a", "b"])
        self.assertEqual(list(it), list("abcdefg"))

    def test_grouping_and_selection(self):
        self.assertEqual(
            [list(part) for part in mi.divide(3, [1, 2, 3, 4, 5, 6, 7])],
            [[1, 2, 3], [4, 5], [6, 7]],
        )
        self.assertEqual(mi.first([0, 1, 2]), 0)
        self.assertEqual(mi.last([0, 1, 2]), 2)
        self.assertEqual(mi.nth_or_last([0, 1], 5), 1)

    def test_combinatorics(self):
        self.assertEqual(
            sorted(mi.distinct_permutations([1, 0, 1])),
            [(0, 1, 1), (1, 0, 1), (1, 1, 0)],
        )
        self.assertEqual(mi.recipes.nth_combination(range(5), 3, 5), (0, 3, 4))

    def test_numeric(self):
        self.assertEqual(list(mi.running_median([5.0, 9.0, 4.0])), [5.0, 7.0, 5.0])
        self.assertEqual(list(mi.sieve(30)), [2, 3, 5, 7, 11, 13, 17, 19, 23, 29])
        self.assertEqual(list(islice(mi.repeat_last(range(3)), 5)), [0, 1, 2, 2, 2])


if __name__ == "__main__":
    unittest.main()
