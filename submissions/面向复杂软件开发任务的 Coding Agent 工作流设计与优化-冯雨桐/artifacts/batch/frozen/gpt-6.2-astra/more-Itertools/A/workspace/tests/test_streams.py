"""Stream semantics and examples from the package specification."""
import itertools as it
import unittest

import more_itertools as mi
from more_itertools.more import _ichunk


class StreamTests(unittest.TestCase):
    def test_chunked(self):
        self.assertEqual(list(mi.chunked('ABCDEF', 3)), [list('ABC'), list('DEF')])
        parts = mi.chunked(range(5), 2, strict=True)
        self.assertEqual(mi.take(2, parts), [[0, 1], [2, 3]])
        with self.assertRaises(ValueError):
            next(parts)
        self.assertEqual(list(mi.chunked(range(3), None)), [[0, 1, 2]])
        with self.assertRaises(ValueError):
            mi.chunked([], None, strict=True)
        self.assertEqual(list(mi.chunked(it.count(), 0)), [])

    def test_ichunked_out_of_order(self):
        source = mi.countable(it.count())
        groups = mi.ichunked(source, 4)
        first = next(groups)
        self.assertEqual(source.items_seen, 1)
        self.assertEqual(next(first), 0)
        second, third = next(groups), next(groups)
        self.assertEqual(list(third), [8, 9, 10, 11])
        self.assertEqual(list(first), [1, 2, 3])
        self.assertEqual(list(second), [4, 5, 6, 7])
        chunk, load = _ichunk(iter('abc'), 2)
        self.assertTrue(load())
        load(None)
        self.assertEqual(list(chunk), ['a', 'b'])

    def test_split_and_slice(self):
        self.assertEqual(list(mi.sliced('abcde', 2)), ['ab', 'cd', 'e'])
        with self.assertRaises(ValueError):
            list(mi.sliced('abcde', 2, True))
        self.assertEqual(list(mi.split_at('|a||b|', '|'.__eq__)), [[], ['a'], [], ['b'], []])
        self.assertEqual(list(mi.split_at('a:b:c', ':'.__eq__, 1, True)), [['a'], [':'], list('b:c')])
        self.assertEqual(list(mi.split_before('AbCd', str.isupper)), [list('Ab'), list('Cd')])
        self.assertEqual(list(mi.split_after('a1b2', str.isdigit)), [list('a1'), list('b2')])
        self.assertEqual(list(mi.split_when([2, 1, 3], int.__gt__)), [[2], [1, 3]])
        self.assertEqual(list(mi.split_into('abc', [0, 1, None])), [[], ['a'], list('bc')])

    def test_balanced_groups(self):
        for size in range(40):
            for n in range(1, 8):
                chunks = list(mi.chunked_even(iter(range(size)), n))
                self.assertEqual(list(it.chain.from_iterable(chunks)), list(range(size)))
                lengths = list(map(len, chunks))
                if lengths:
                    self.assertLessEqual(max(lengths) - min(lengths), 1)
                    self.assertLessEqual(max(lengths), n)
                self.assertEqual(len(chunks), (size+n-1)//n)

    def test_windowed(self):
        self.assertEqual(list(mi.windowed(range(1, 7), 3, '!', 2)), [(1, 2, 3), (3, 4, 5), (5, 6, '!')])
        self.assertEqual(list(mi.windowed([], 3)), [])
        self.assertEqual(list(mi.windowed('ab', 0)), [()])
        self.assertEqual(list(mi.windowed('ab', 3)), [('a', 'b', None)])
        self.assertEqual(list(mi.windowed(range(6), 2, step=5)), [(0, 1), (5, None)])
        self.assertEqual(list(mi.triplewise(range(4))), [(0, 1, 2), (1, 2, 3)])
        self.assertEqual(list(mi.sliding_window('ab', 3)), [])
        with self.assertRaises(ValueError):
            next(mi.windowed([], 2, step=0))

    def test_peek_and_spy(self):
        head, stream = mi.spy(it.count(), 3)
        head.clear()
        p = mi.peekable(stream)
        self.assertEqual(p[:4], [0, 1, 2, 3])
        p.prepend('a', 'b')
        self.assertEqual(p.peek(), 'a')
        self.assertEqual(mi.take(6, p), ['a', 'b', 0, 1, 2, 3])
        p = mi.peekable('abc')
        self.assertEqual(p[-1], 'c')
        self.assertEqual(p[::-1], list('cba'))
        self.assertEqual(list(p), list('abc'))
        self.assertFalse(p)
        self.assertEqual(p.peek('empty'), 'empty')
        p.prepend(None)
        self.assertTrue(p)

    def test_seek(self):
        stream = mi.seekable(range(7), maxlen=2)
        cache = stream.elements()
        stream.seek(4)
        self.assertEqual(list(cache), [2, 3])
        stream.seek(0)
        self.assertEqual(stream.peek(), 2)
        self.assertEqual(mi.take(3, stream), [2, 3, 4])
        stream.relative_seek(-1)
        self.assertEqual(next(stream), 4)
        stream.seek(20)
        self.assertFalse(stream)
        stream.seek(0)
        self.assertEqual(list(stream), [5, 6])
        stream = mi.seekable('abc')
        self.assertEqual(stream.peek(), 'a')
        self.assertEqual(repr(stream.elements()), "SequenceView(['a'])")
        self.assertEqual(list(stream), list('abc'))

    def test_extended_slicing(self):
        seq = list(range(6))
        bounds = (None, -10, -3, -1, 0, 2, 6, 10)
        for a, b, c in it.product(bounds, bounds, [1, -1, 2, -3]):
            key = slice(a, b, c)
            with self.subTest(key=key):
                self.assertEqual(list(mi.islice_extended(iter(seq))[key]), seq[key])
        self.assertEqual(list(mi.islice_extended(it.count(), 110, 99, -2)), [110, 108, 106, 104, 102, 100])
        self.assertEqual(mi.take(3, mi.islice_extended(it.count(), 1, -2)), [1, 2, 3])

    def test_bucket(self):
        b = mi.bucket(range(8), lambda x: x % 2)
        odd = b[1]
        self.assertTrue(0 in b)
        self.assertEqual(next(odd), 1)
        self.assertEqual(list(b), [0, 1])
        self.assertEqual(list(odd), [3, 5, 7])
        self.assertEqual(list(b[0]), [0, 2, 4, 6])
        b = mi.bucket(it.count(1, 2), lambda x: x % 10, lambda x: x % 2)
        self.assertNotIn(2, b)
        self.assertEqual(list(b[2]), [])

    def test_composition(self):
        self.assertEqual(list(mi.windowed(map(sum, mi.chunked(range(6), 2)), 2)), [(1, 5), (5, 9)])
        self.assertEqual(list(mi.interleave_evenly([[1, 2, 3], [4, 5], [6, 7, 8]])), [1, 6, 4, 2, 7, 3, 8, 5])
        self.assertEqual(list(mi.adjacent(lambda x: x == 3, range(6))), [(i in (2, 3, 4), i) for i in range(6)])
        self.assertEqual(list(mi.groupby_transform('aaab', reducefunc=mi.ilen)), [('a', 3), ('b', 1)])
