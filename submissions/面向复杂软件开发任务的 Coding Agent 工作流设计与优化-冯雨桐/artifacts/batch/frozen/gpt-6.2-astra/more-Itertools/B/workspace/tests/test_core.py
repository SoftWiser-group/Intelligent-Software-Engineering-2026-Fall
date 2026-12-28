import unittest
from itertools import count

import more_itertools as mi


class CoreContracts(unittest.TestCase):
    def test_chunk_boundaries(self):
        self.assertEqual(list(mi.chunked('ABCDEF', 3)), [list('ABC'), list('DEF')])
        for func, expected in [(mi.chunked, ['a', 'b']), (mi.sliced, 'ab')]:
            with self.subTest(func=func.__name__):
                chunks = func('abc', 2, strict=True)
                self.assertEqual(next(chunks), expected)
                with self.assertRaises(ValueError):
                    next(chunks)

    def test_lazy_chunks_out_of_order(self):
        source = mi.peekable(count())
        chunks = mi.ichunked(source, 3)
        a = next(chunks)
        self.assertEqual(source.peek(), 1)
        self.assertEqual(next(a), 0)
        b, c = next(chunks), next(chunks)
        self.assertEqual(list(c), [6, 7, 8])
        self.assertEqual(list(a), [1, 2])
        self.assertEqual(list(b), [3, 4, 5])

    def test_split_fields(self):
        pred = ','.__eq__
        self.assertEqual(list(mi.split_at(',a,,', pred, keep_separator=True)),
                         [[], [','], ['a'], [','], [], [','], []])
        self.assertEqual(list(mi.split_at('a,,b', pred, 1)), [['a'], [',', 'b']])
        self.assertEqual(list(mi.split_before('OneTwo', str.isupper)),
                         [list('One'), list('Two')])
        self.assertEqual(list(mi.split_after('a1b2', str.isdigit)),
                         [list('a1'), list('b2')])
        self.assertEqual(list(mi.split_when([3, 2, 1], lambda a, b: a > b, 1)),
                         [[3], [2, 1]])
        self.assertEqual(list(mi.split_into(range(3), [1, 3, 0, 2])),
                         [[0], [1, 2], [], []])

    def test_preview_and_prepend(self):
        p = mi.peekable(iter('abcd'))
        self.assertEqual(p[2::-1], list('cba'))
        self.assertEqual(p[-1], 'd')
        self.assertEqual(p.peek(), 'a')
        self.assertEqual(list(p), list('abcd'))
        self.assertFalse(p)
        p.prepend(None, 1)
        self.assertTrue(p)
        self.assertEqual(list(p), [None, 1])
        self.assertEqual(p.peek('end'), 'end')
        preview, replay = mi.spy(iter('abc'), 2)
        self.assertEqual(preview, ['a', 'b'])
        preview.clear()
        self.assertEqual(list(replay), list('abc'))

    def test_bounded_replay_and_live_view(self):
        s = mi.seekable(range(8), maxlen=2)
        view = s.elements()
        s.seek(5)
        self.assertEqual(list(view), [3, 4])
        s.seek(0)
        self.assertEqual(s.peek(), 3)
        self.assertEqual(next(s), 3)
        s.relative_seek(1)
        self.assertEqual(next(s), 5)
        s.seek(20)
        self.assertFalse(s)
        s.seek(0)
        self.assertEqual(list(s), [6, 7])
        self.assertEqual(list(view), [6, 7])

    def test_windows(self):
        self.assertEqual(list(mi.windowed(range(1, 7), 3, '!', 2)),
                         [(1, 2, 3), (3, 4, 5), (5, 6, '!')])
        self.assertEqual(list(mi.windowed(range(4), 2, step=4)), [(0, 1)])
        self.assertEqual(list(mi.windowed('a', 2)), [('a', None)])
        self.assertEqual(list(mi.pairwise(iter('abc'))), [('a', 'b'), ('b', 'c')])
        self.assertEqual(list(mi.triplewise(iter('abcd'))),
                         [('a', 'b', 'c'), ('b', 'c', 'd')])
