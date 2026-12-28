"""Focused coverage for the core iterator API and its consumption behavior."""

import doctest
import unittest
from itertools import count, islice
from operator import eq, gt
from pathlib import Path

import more_itertools as mi
from more_itertools.more import _ichunk


class ChunkingTests(unittest.TestCase):
    def test_chunking_and_strict_tails(self):
        self.assertEqual(list(mi.chunked('ABCDEF', 3)), [list('ABC'), list('DEF')])
        self.assertEqual(list(mi.chunked('ABC', None)), [list('ABC')])
        self.assertEqual(list(mi.chunked('ABC', 2)), [list('AB'), ['C']])
        with self.assertRaises(ValueError):
            mi.chunked('ABC', None, strict=True)
        for chunks, first in (
            (mi.chunked('ABC', 2, strict=True), ['A', 'B']),
            (mi.sliced('ABC', 2, strict=True), 'AB'),
        ):
            self.assertEqual(next(chunks), first)
            with self.assertRaises(ValueError):
                next(chunks)
        self.assertEqual(list(mi.sliced((1, 2, 3), 2)), [(1, 2), (3,)])

    def test_lazy_children_can_be_consumed_out_of_order(self):
        pulled = []

        def source():
            for item in range(8):
                pulled.append(item)
                yield item

        children = mi.ichunked(source(), 3)
        self.assertEqual(pulled, [])
        first = next(children)
        self.assertEqual(pulled, [0])
        self.assertEqual((next(first), next(first)), (0, 1))
        self.assertEqual(pulled, [0, 1])
        second = next(children)
        third = next(children)
        self.assertEqual(pulled, list(range(7)))
        self.assertEqual(list(third), [6, 7])
        self.assertEqual(list(second), [3, 4, 5])
        self.assertEqual(list(first), [2])
        self.assertEqual(list(children), [])

    def test_chunk_loader_remains_readable_after_materializing(self):
        source = iter(range(5))
        chunk, materialize = _ichunk(source, 3)
        self.assertTrue(materialize())
        self.assertEqual(next(chunk), 0)
        materialize(None)
        self.assertEqual(list(source), [3, 4])
        self.assertEqual(list(chunk), [1, 2])

    def test_grouper_modes(self):
        self.assertEqual(list(mi.grouper('ABC', 2, fillvalue='!')), [('A', 'B'), ('C', '!')])
        self.assertEqual(list(mi.grouper('ABC', 2, 'ignore')), [('A', 'B')])
        groups = mi.grouper('ABC', 2, 'strict')
        self.assertEqual(next(groups), ('A', 'B'))
        with self.assertRaises(ValueError):
            next(groups)

    def test_split_boundaries(self):
        separator = lambda char: eq(char, ',')
        self.assertEqual(list(mi.split_at('a,,', separator)), [['a'], [], []])
        self.assertEqual(
            list(mi.split_at('a,b,', separator, maxsplit=1, keep_separator=True)),
            [['a'], [','], ['b', ',']],
        )
        self.assertEqual(list(mi.split_before('OneTwo', str.isupper)), [list('One'), list('Two')])
        self.assertEqual(list(mi.split_after('a,b,', separator)), [list('a,'), list('b,')])
        self.assertEqual(list(mi.split_when([1, 2, 0, 1, 0], gt, maxsplit=1)), [[1, 2], [0, 1, 0]])
        self.assertEqual(list(mi.split_into(range(6), [0, 2, None, 2])), [[], [0, 1], [2, 3, 4, 5]])
        self.assertEqual(list(mi.split_into(range(2), [1, 4, 2])), [[0], [1], []])


class LookaheadTests(unittest.TestCase):
    def test_peekable_remaining_items_and_prepend(self):
        items = mi.peekable('abcd')
        self.assertEqual(items.peek(), 'a')
        self.assertEqual(items[1], 'b')
        self.assertEqual(items[-1], 'd')
        self.assertEqual(items[::-2], ['d', 'b'])
        self.assertEqual(next(items), 'a')
        items.prepend('x', 'y')
        self.assertEqual(list(items), list('xybcd'))
        self.assertFalse(items)
        self.assertIsNone(items.peek(None))
        with self.assertRaises(StopIteration):
            items.peek()
        items.prepend('z')
        self.assertEqual(next(items), 'z')

    def test_bounded_peekable_slice_and_spy(self):
        items = mi.peekable(count())
        self.assertEqual(items[6:2:-2], [6, 4])
        self.assertEqual(items[:5:2], [0, 2, 4])
        self.assertEqual(next(items), 0)
        preview, replay = mi.spy(items, 3)
        self.assertEqual(preview, [1, 2, 3])
        self.assertEqual(list(islice(replay, 5)), [1, 2, 3, 4, 5])
        self.assertEqual(mi.spy('ab', 10)[0], ['a', 'b'])

    def test_seekable_bounded_live_view(self):
        items = mi.seekable(count(), maxlen=2)
        view = items.elements()
        self.assertEqual(list(islice(items, 4)), [0, 1, 2, 3])
        self.assertEqual(list(view), [2, 3])
        items.seek(0)
        self.assertEqual(items.peek(), 2)
        self.assertEqual(list(islice(items, 4)), [2, 3, 4, 5])
        self.assertEqual(view[:], [4, 5])

    def test_seekable_forward_relative_and_exhaustion(self):
        items = mi.seekable(range(8))
        items.seek(5)
        self.assertEqual(next(items), 5)
        items.relative_seek(-3)
        self.assertEqual(next(items), 3)
        items.seek(20)
        self.assertFalse(items)
        self.assertEqual(items.peek(default='empty'), 'empty')
        items.seek(0)
        self.assertEqual(next(items), 0)
        uncached = mi.seekable('ab', maxlen=0)
        self.assertEqual(uncached.peek(), 'a')
        self.assertEqual(list(uncached), ['a', 'b'])
        self.assertEqual(list(uncached.elements()), [])


class WindowTests(unittest.TestCase):
    def test_stepped_padding(self):
        self.assertEqual(
            list(mi.windowed(range(1, 7), 3, fillvalue='!', step=2)),
            [(1, 2, 3), (3, 4, 5), (5, 6, '!')],
        )
        self.assertEqual(list(mi.windowed(range(3), 4)), [(0, 1, 2, None)])
        self.assertEqual(list(mi.windowed(range(4), 2, step=4)), [(0, 1)])
        self.assertEqual(list(mi.windowed(range(5), 2, step=4)), [(0, 1), (4, None)])
        self.assertEqual(list(mi.windowed([], 3)), [])
        self.assertEqual(list(mi.windowed([], 0)), [()])
        with self.assertRaises(ValueError):
            list(mi.windowed(range(4), 2, step=0))

    def test_full_windows_pairs_and_triples(self):
        self.assertEqual(list(mi.recipes.sliding_window(range(3), 4)), [])
        self.assertEqual(list(mi.sliding_window(range(5), 3)), [(0, 1, 2), (1, 2, 3), (2, 3, 4)])
        self.assertEqual(list(mi.sliding_window(range(10), 9)), [tuple(range(9)), tuple(range(1, 10))])
        self.assertEqual(list(mi.pairwise('ABC')), [('A', 'B'), ('B', 'C')])
        self.assertEqual(list(mi.triplewise('ABCD')), [('A', 'B', 'C'), ('B', 'C', 'D')])
        self.assertEqual(next(mi.windowed(count(), 3)), (0, 1, 2))

    def test_readme_examples_and_version(self):
        readme = Path(__file__).resolve().parents[1] / 'README.rst'
        self.assertEqual(doctest.testfile(str(readme), module_relative=False).failed, 0)
        self.assertEqual(mi.__version__, '10.8.0')


if __name__ == '__main__':
    unittest.main()
