"""Slice-1 test suite: grouping/chunking, lookahead, windows, splitting,
grouping helpers, and selection (contract matrix C1-C9), plus the recipes.

Run with: python -m unittest discover -s tests -v
"""

import doctest
import unittest
from itertools import count, islice

import more_itertools as mi
from more_itertools import more, recipes
from more_itertools.more import _ichunk, _islice_helper


class PackagingTests(unittest.TestCase):
    """C12 (partial): unified API entry point and version."""

    def test_version(self):
        self.assertEqual(mi.__version__, '10.8.0')
        self.assertEqual(more.__version__, '10.8.0')

    def test_star_exports(self):
        for name in ('chunked', 'windowed', 'peekable', 'seekable', 'spy'):
            self.assertIn(name, mi.__all__)
            self.assertTrue(hasattr(mi, name))

    def test_recipes_module_access(self):
        from more_itertools import recipes as r

        self.assertEqual(list(r.grouper('ABCDEF', 3)), [('A', 'B', 'C'), ('D', 'E', 'F')])


class ChunkedTests(unittest.TestCase):
    """C1: chunked."""

    def test_even(self):
        self.assertEqual(
            list(mi.chunked('ABCDEF', 3)), [['A', 'B', 'C'], ['D', 'E', 'F']]
        )

    def test_odd(self):
        self.assertEqual(
            list(mi.chunked('ABCDE', 3)), [['A', 'B', 'C'], ['D', 'E']]
        )

    def test_none(self):
        self.assertEqual(list(mi.chunked('ABCDE', None)), [list('ABCDE')])

    def test_strict(self):
        self.assertEqual(
            list(mi.chunked('ABCDEF', 3, strict=True)),
            [['A', 'B', 'C'], ['D', 'E', 'F']],
        )
        it = mi.chunked('ABCDE', 3, strict=True)
        self.assertEqual(next(it), ['A', 'B', 'C'])
        with self.assertRaises(ValueError):
            next(it)

    def test_strict_none(self):
        with self.assertRaises(ValueError):
            mi.chunked('ABCDE', None, strict=True)

    def test_empty(self):
        self.assertEqual(list(mi.chunked([], 3)), [])


class IchunkedTests(unittest.TestCase):
    """C2: lazy chunking."""

    def test_even(self):
        self.assertEqual(
            [list(c) for c in mi.ichunked('ABCDEF', 3)],
            [['A', 'B', 'C'], ['D', 'E', 'F']],
        )

    def test_odd(self):
        self.assertEqual(
            [list(c) for c in mi.ichunked('ABCDE', 3)],
            [['A', 'B', 'C'], ['D', 'E']],
        )

    def test_out_of_order(self):
        it = mi.ichunked(count(), 4)
        c1, c2, c3 = next(it), next(it), next(it)
        self.assertEqual(list(c2), [4, 5, 6, 7])
        self.assertEqual(list(c1), [0, 1, 2, 3])
        self.assertEqual(list(c3), [8, 9, 10, 11])

    def test_laziness(self):
        def source():
            yield 0
            raise RuntimeError('consumed too far')

        it = mi.ichunked(source(), 1)
        chunk = next(it)
        self.assertEqual(next(chunk), 0)

    def test_ichunk_helper(self):
        source = iter(range(6))
        chunk1, ensure1 = _ichunk(source, 2)
        self.assertTrue(ensure1())
        self.assertEqual([next(chunk1) for _ in range(2)], [0, 1])
        ensure1(None)
        chunk2, ensure2 = _ichunk(source, 2)
        self.assertTrue(ensure2())
        self.assertEqual([next(chunk2) for _ in range(2)], [2, 3])

    def test_empty(self):
        self.assertEqual([list(c) for c in mi.ichunked([], 3)], [])


class SlicedSplitIntoTests(unittest.TestCase):
    """C2: sliced / split_into."""

    def test_sliced(self):
        self.assertEqual(
            list(mi.sliced((1, 2, 3, 4, 5, 6), 3)), [(1, 2, 3), (4, 5, 6)]
        )
        self.assertEqual(
            list(mi.sliced((1, 2, 3, 4, 5), 3)), [(1, 2, 3), (4, 5)]
        )

    def test_sliced_strict(self):
        with self.assertRaises(ValueError):
            list(mi.sliced((1, 2, 3, 4, 5), 3, strict=True))

    def test_split_into(self):
        self.assertEqual(
            list(mi.split_into([1, 2, 3, 4, 5, 6], [1, 2, 3])),
            [[1], [2, 3], [4, 5, 6]],
        )
        self.assertEqual(
            list(mi.split_into([1, 2, 3, 4], [1, 2, 3, 4])),
            [[1], [2, 3], [4], []],
        )
        self.assertEqual(
            list(mi.split_into([1, 2, 3, 4, 5, 6], [2, None])),
            [[1, 2], [3, 4, 5, 6]],
        )


class SplitTests(unittest.TestCase):
    """C3: split_at / before / after / when."""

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
                mi.split_at('abcdcba', lambda x: x == 'b', keep_separator=True)
            ),
            [['a'], ['b'], ['c', 'd', 'c'], ['b'], ['a']],
        )
        self.assertEqual(list(mi.split_at([], lambda x: True)), [[]])

    def test_split_before(self):
        self.assertEqual(
            list(mi.split_before('OneTwo', lambda s: s.isupper())),
            [['O', 'n', 'e'], ['T', 'w', 'o']],
        )
        self.assertEqual(
            list(
                mi.split_before(range(10), lambda n: n % 3 == 0, maxsplit=2)
            ),
            [[0, 1, 2], [3, 4, 5], [6, 7, 8, 9]],
        )

    def test_split_after(self):
        self.assertEqual(
            list(mi.split_after('one1two2', lambda s: s.isdigit())),
            [['o', 'n', 'e', '1'], ['t', 'w', 'o', '2']],
        )
        self.assertEqual(
            list(mi.split_after(range(10), lambda n: n % 3 == 0, maxsplit=2)),
            [[0], [1, 2, 3], [4, 5, 6, 7, 8, 9]],
        )

    def test_split_when(self):
        self.assertEqual(
            list(
                mi.split_when(
                    [1, 2, 3, 3, 2, 5, 2, 4, 2], lambda x, y: x > y
                )
            ),
            [[1, 2, 3, 3], [2, 5], [2, 4], [2]],
        )
        self.assertEqual(list(mi.split_when([], lambda x, y: True)), [])


class PeekableTests(unittest.TestCase):
    """C4: peekable."""

    def test_peek_default(self):
        p = mi.peekable([])
        self.assertEqual(p.peek('hi'), 'hi')
        with self.assertRaises(StopIteration):
            p.peek()

    def test_prepend(self):
        p = mi.peekable([1, 2, 3])
        p.prepend(10, 11, 12)
        self.assertEqual(next(p), 10)
        self.assertEqual(p.peek(), 11)
        self.assertEqual(list(p), [11, 12, 1, 2, 3])

    def test_indexing(self):
        p = mi.peekable('abcd')
        self.assertEqual(p[0], 'a')
        self.assertEqual(p[1], 'b')
        self.assertEqual(next(p), 'a')
        self.assertEqual(p[-1], 'd')

    def test_slicing(self):
        p = mi.peekable('abcd')
        self.assertEqual(p[:2], ['a', 'b'])
        self.assertEqual(list(p), list('abcd'))

    def test_truthiness(self):
        p = mi.peekable(['a'])
        self.assertTrue(p)
        list(p)
        self.assertFalse(p)


class SeekableTests(unittest.TestCase):
    """C5: seekable."""

    def test_reset(self):
        it = mi.seekable(map(str, count()))
        self.assertEqual([next(it) for _ in range(3)], ['0', '1', '2'])
        it.seek(0)
        self.assertEqual([next(it) for _ in range(3)], ['0', '1', '2'])
        self.assertEqual(list(islice(it, 100)), [str(n) for n in range(3, 103)])

    def test_seek_past_end(self):
        it = mi.seekable(map(str, range(20)))
        it.seek(10)
        self.assertEqual(next(it), '10')
        it.seek(20)
        self.assertEqual(list(it), [])
        it.seek(0)
        self.assertEqual(next(it), '0')

    def test_relative_seek(self):
        it = mi.seekable(map(str, range(20)))
        [next(it) for _ in range(3)]
        it.relative_seek(2)
        self.assertEqual(next(it), '5')
        it.relative_seek(-3)
        self.assertEqual(next(it), '3')
        it.relative_seek(-3)
        self.assertEqual(next(it), '1')
        it.relative_seek(-100)  # clamps at 0
        self.assertEqual(next(it), '0')

    def test_peek_and_bool(self):
        it = mi.seekable('1234')
        self.assertTrue(it)
        self.assertEqual(it.peek(), '1')
        self.assertEqual(list(it), ['1', '2', '3', '4'])
        self.assertFalse(it)
        self.assertEqual(it.peek(default='empty'), 'empty')

    def test_elements_view(self):
        it = mi.seekable(map(str, range(10)))
        [next(it) for _ in range(3)]
        elements = it.elements()
        self.assertEqual(list(elements), ['0', '1', '2'])
        next(it)
        self.assertEqual(list(elements), ['0', '1', '2', '3'])
        self.assertIsInstance(elements, mi.SequenceView)

    def test_maxlen(self):
        it = mi.seekable(map(str, count()), maxlen=2)
        [next(it) for _ in range(4)]
        self.assertEqual(list(it.elements()), ['2', '3'])
        it.seek(0)
        self.assertEqual(
            [next(it) for _ in range(5)], ['2', '3', '4', '5', '6']
        )


class FirstLastSpyTests(unittest.TestCase):
    """C6: spy / first / last / nth_or_last / one."""

    def test_spy(self):
        head, it = mi.spy('abcdefg')
        self.assertEqual(head, ['a'])
        self.assertEqual(list(it), list('abcdefg'))
        head, it = mi.spy([1, 2, 3], 10)
        self.assertEqual(head, [1, 2, 3])
        self.assertEqual(list(it), [1, 2, 3])

    def test_spy_lazy(self):
        head, it = mi.spy(count(), 2)
        self.assertEqual(head, [0, 1])
        self.assertEqual(next(it), 0)

    def test_first(self):
        self.assertEqual(mi.first([0, 1]), 0)
        self.assertEqual(mi.first([], 'd'), 'd')
        with self.assertRaises(ValueError):
            mi.first([])

    def test_last(self):
        self.assertEqual(mi.last([0, 1, 2, 3]), 3)
        self.assertEqual(mi.last(iter([0, 1, 2, 3])), 3)
        self.assertEqual(mi.last([], 'd'), 'd')
        with self.assertRaises(ValueError):
            mi.last([])

    def test_nth_or_last(self):
        self.assertEqual(mi.nth_or_last([0, 1, 2, 3], 2), 2)
        self.assertEqual(mi.nth_or_last([0, 1], 2), 1)
        self.assertEqual(mi.nth_or_last([], 0, 'd'), 'd')
        with self.assertRaises(ValueError):
            mi.nth_or_last([], 0)

    def test_one(self):
        self.assertEqual(mi.one([42]), 42)
        with self.assertRaises(ValueError):
            mi.one([])
        with self.assertRaises(ValueError):
            mi.one([1, 2])
        with self.assertRaises(IndexError):
            mi.one([], too_short=IndexError('too few'))
        with self.assertRaises(RuntimeError):
            mi.one([1, 2], too_long=RuntimeError)


class WindowedTests(unittest.TestCase):
    """C7: windowed / pairwise / triplewise / sliding_window."""

    def test_basic(self):
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5], 3)),
            [(1, 2, 3), (2, 3, 4), (3, 4, 5)],
        )

    def test_fillvalue(self):
        self.assertEqual(list(mi.windowed([1, 2, 3], 4)), [(1, 2, 3, None)])
        self.assertEqual(
            list(mi.windowed([1, 2, 3, 4, 5, 6], 3, fillvalue='!', step=2)),
            [(1, 2, 3), (3, 4, 5), (5, 6, '!')],
        )

    def test_zero_and_empty(self):
        self.assertEqual(list(mi.windowed([1, 2, 3], 0)), [()])
        self.assertEqual(list(mi.windowed([], 3)), [])
        with self.assertRaises(ValueError):
            list(mi.windowed([1], -1))
        with self.assertRaises(ValueError):
            list(mi.windowed([1], 1, step=0))

    def test_pairwise_triplewise(self):
        self.assertEqual(
            list(mi.pairwise('ABCD')), [('A', 'B'), ('B', 'C'), ('C', 'D')]
        )
        self.assertEqual(
            list(mi.triplewise('ABCDE')),
            [('A', 'B', 'C'), ('B', 'C', 'D'), ('C', 'D', 'E')],
        )

    def test_sliding_window(self):
        self.assertEqual(
            list(mi.sliding_window(range(6), 4)),
            [(0, 1, 2, 3), (1, 2, 3, 4), (2, 3, 4, 5)],
        )
        self.assertEqual(list(mi.sliding_window(range(3), 4)), [])
        self.assertEqual(list(mi.sliding_window(range(3), 1)), [(0,), (1,), (2,)])
        # Exercise both internal helpers (islice and deque paths).
        self.assertEqual(
            list(recipes._sliding_window_islice(range(5), 3)),
            list(recipes._sliding_window_deque(range(5), 3)),
        )
        self.assertEqual(
            list(mi.sliding_window(range(30), 25)),
            list(recipes._sliding_window_deque(range(30), 25)),
        )


class IsliceExtendedTests(unittest.TestCase):
    def test_negative_indices(self):
        self.assertEqual(
            list(mi.islice_extended(iter('abcdefgh'), -4, -1)),
            ['e', 'f', 'g'],
        )
        self.assertEqual(
            list(_islice_helper(iter('abcdef'), slice(-3, None))),
            ['d', 'e', 'f'],
        )

    def test_negative_step_infinite(self):
        self.assertEqual(
            list(mi.islice_extended(count(), 110, 99, -2)),
            [110, 108, 106, 104, 102, 100],
        )

    def test_slice_notation(self):
        it = mi.islice_extended(map(str, count()))[10:20:2]
        self.assertEqual(list(it), ['10', '12', '14', '16', '18'])

    def test_matches_list_slicing(self):
        data = list(range(10))
        for s in (
            slice(2, -1),
            slice(2, -1, 2),
            slice(None, None, -1),
            slice(-2, None, -1),
            slice(8, 2, -3),
            slice(None, -3),
        ):
            self.assertEqual(
                list(mi.islice_extended(iter(data), s.start, s.stop, s.step)),
                data[s],
                msg=repr(s),
            )


class GroupingTests(unittest.TestCase):
    """C8: bucket / groupby_transform / map_reduce / distribute / divide /
    adjacent / interleave*."""

    def test_bucket(self):
        s = mi.bucket(['a1', 'b1', 'c1', 'a2', 'b2', 'c2', 'b3'], key=lambda x: x[0])
        self.assertEqual(sorted(s), ['a', 'b', 'c'])
        a = s['a']
        self.assertEqual(next(a), 'a1')
        self.assertEqual(next(a), 'a2')
        self.assertEqual(list(s['b']), ['b1', 'b2', 'b3'])

    def test_bucket_validator(self):
        it = count(1, 2)
        s = mi.bucket(it, key=lambda x: x % 10, validator=lambda x: x in {1, 3, 5, 7, 9})
        self.assertNotIn(2, s)
        self.assertEqual(list(s[2]), [])
        self.assertIn(3, s)

    def test_groupby_transform(self):
        self.assertEqual(
            list(
                mi.groupby_transform(
                    'aAAbBBcCC',
                    lambda k: k.upper(),
                    lambda v: v.lower(),
                    lambda g: ''.join(g),
                )
            ),
            [('A', 'aaa'), ('B', 'bbb'), ('C', 'ccc')],
        )

    def test_map_reduce(self):
        result = mi.map_reduce('abbccc', lambda x: x.upper(), lambda x: 1, sum)
        self.assertEqual(sorted(result.items()), [('A', 1), ('B', 2), ('C', 3)])
        with self.assertRaises(KeyError):
            result['Z']

    def test_distribute(self):
        self.assertEqual(
            [list(c) for c in mi.distribute(3, [1, 2, 3, 4, 5, 6, 7])],
            [[1, 4, 7], [2, 5], [3, 6]],
        )
        self.assertEqual(
            [list(c) for c in mi.distribute(5, [1, 2, 3])],
            [[1], [2], [3], [], []],
        )

    def test_divide(self):
        self.assertEqual(
            [list(c) for c in mi.divide(3, [1, 2, 3, 4, 5, 6, 7])],
            [[1, 2, 3], [4, 5], [6, 7]],
        )
        self.assertEqual(
            [list(c) for c in mi.divide(5, iter([1, 2, 3]))],
            [[1], [2], [3], [], []],
        )

    def test_adjacent(self):
        self.assertEqual(
            list(mi.adjacent(lambda x: x == 3, range(6))),
            [(False, 0), (False, 1), (True, 2), (True, 3), (True, 4), (False, 5)],
        )
        self.assertEqual(
            list(mi.adjacent(lambda x: x == 3, range(6), distance=2)),
            [(False, 0), (True, 1), (True, 2), (True, 3), (True, 4), (True, 5)],
        )
        calls = []

        def pred(x):
            calls.append(x)
            return x == 3

        list(mi.adjacent(pred, range(6)))
        self.assertEqual(calls, list(range(6)))  # called once per item

    def test_interleave(self):
        self.assertEqual(
            list(mi.interleave([1, 2, 3], [4, 5], [6, 7, 8])),
            [1, 4, 6, 2, 5, 7],
        )
        self.assertEqual(
            list(mi.interleave_longest([1, 2, 3], [4, 5], [6, 7, 8])),
            [1, 4, 6, 2, 5, 7, 3, 8],
        )

    def test_interleave_evenly(self):
        self.assertEqual(
            list(mi.interleave_evenly([[1, 2, 3, 4, 5], ['a', 'b']])),
            [1, 2, 'a', 3, 4, 'b', 5],
        )
        self.assertEqual(
            list(mi.interleave_evenly([[1, 2, 3], [4, 5], [6, 7, 8]])),
            [1, 6, 4, 2, 7, 3, 8, 5],
        )
        self.assertEqual(
            list(
                mi.interleave_evenly(
                    [iter(range(6)), iter('abc')], lengths=[6, 3]
                )
            ),
            [0, 1, 'a', 2, 3, 'b', 4, 5, 'c'],
        )

    def test_chunked_even(self):
        self.assertEqual(
            list(mi.chunked_even([1, 2, 3, 4, 5, 6, 7], 3)),
            [[1, 2, 3], [4, 5], [6, 7]],
        )
        self.assertEqual(list(mi.chunked_even([], 3)), [])
        lengths = [len(c) for c in mi.chunked_even(range(100), 7)]
        self.assertLessEqual(max(lengths) - min(lengths), 1)

    def test_padded_repeat_each(self):
        self.assertEqual(list(mi.padded([1, 2, 3], '?', 5)), [1, 2, 3, '?', '?'])
        self.assertEqual(
            list(mi.padded([1, 2, 3, 4], n=3, next_multiple=True)),
            [1, 2, 3, 4, None, None],
        )
        self.assertEqual(
            list(mi.repeat_each('ABC', 3)),
            ['A', 'A', 'A', 'B', 'B', 'B', 'C', 'C', 'C'],
        )


class SelectionTests(unittest.TestCase):
    """C9: uniqueness / exception-aware mapping / strictly_n."""

    def test_unique_everseen(self):
        self.assertEqual(
            list(mi.unique_everseen('AAAABBBCCDAABBB')), ['A', 'B', 'C', 'D']
        )
        self.assertEqual(
            list(mi.unique_everseen([[1, 2], [2, 3], [1, 2]])),
            [[1, 2], [2, 3]],
        )

    def test_unique_justseen(self):
        self.assertEqual(
            list(mi.unique_justseen('AAAABBBCCDAABBB')),
            ['A', 'B', 'C', 'D', 'A', 'B'],
        )

    def test_duplicates(self):
        self.assertEqual(
            list(mi.duplicates_everseen('mississippi')),
            ['s', 'i', 's', 's', 'i', 'p', 'i'],
        )
        self.assertEqual(
            list(mi.duplicates_justseen('mississippi')), ['s', 's', 'p']
        )

    def test_classify_unique(self):
        self.assertEqual(
            list(mi.classify_unique('otto')),
            [
                ('o', True, True),
                ('t', True, True),
                ('t', False, False),
                ('o', True, False),
            ],
        )

    def test_unique_in_window(self):
        self.assertEqual(
            list(mi.unique_in_window([0, 1, 0, 2, 3, 0], 3)), [0, 1, 2, 3, 0]
        )
        self.assertEqual(list(mi.unique_in_window('aab', n=1)), ['a', 'a', 'b'])

    def test_filter_map_except(self):
        iterable = ['1', '2', 'three', '4', None]
        self.assertEqual(
            list(mi.filter_except(int, iterable, ValueError, TypeError)),
            ['1', '2', '4'],
        )
        self.assertEqual(
            list(mi.map_except(int, iterable, ValueError, TypeError)), [1, 2, 4]
        )
        with self.assertRaises(ZeroDivisionError):
            list(mi.map_except(lambda x: 1 / x, [1, 0], ValueError))

    def test_map_if(self):
        self.assertEqual(
            list(mi.map_if(range(-5, 5), lambda x: x > 3, lambda x: 'toobig')),
            [-5, -4, -3, -2, -1, 0, 1, 2, 3, 'toobig'],
        )

    def test_strictly_n(self):
        self.assertEqual(list(mi.strictly_n('abcd', 4)), list('abcd'))
        with self.assertRaises(ValueError):
            list(mi.strictly_n('ab', 3))
        with self.assertRaises(ValueError):
            list(mi.strictly_n('abc', 2))
        counts = []
        self.assertEqual(
            list(
                mi.strictly_n(
                    'abcdef', 4, too_long=lambda n: counts.append(n)
                )
            ),
            ['a', 'b', 'c', 'd'],
        )
        self.assertEqual(counts, [5])

    def test_iequals_ilen(self):
        self.assertTrue(mi.iequals('abc', ['a', 'b', 'c'], iter('abc')))
        self.assertFalse(mi.iequals('abc', 'acb'))
        self.assertEqual(mi.ilen(x for x in range(100)), 100)


class RecipesTests(unittest.TestCase):
    def test_grouper(self):
        self.assertEqual(
            list(recipes.grouper('ABCDEFG', 3, incomplete='fill', fillvalue='x')),
            [('A', 'B', 'C'), ('D', 'E', 'F'), ('G', 'x', 'x')],
        )
        self.assertEqual(
            list(recipes.grouper('ABCDEFG', 3, incomplete='ignore')),
            [('A', 'B', 'C'), ('D', 'E', 'F')],
        )
        with self.assertRaises(ValueError):
            list(recipes.grouper('ABCDEFG', 3, incomplete='strict'))

    def test_nth_combination(self):
        self.assertEqual(recipes.nth_combination(range(5), 3, 5), (0, 3, 4))
        with self.assertRaises(ValueError):
            recipes.nth_combination(range(5), 6, 0)
        with self.assertRaises(IndexError):
            recipes.nth_combination(range(5), 3, 100)

    def test_misc(self):
        self.assertEqual(recipes.take(3, count()), [0, 1, 2])
        self.assertEqual(
            list(recipes.roundrobin('ABC', 'D', 'EF')),
            ['A', 'D', 'E', 'B', 'F', 'C'],
        )
        self.assertEqual(
            list(recipes.powerset([1, 2])), [(), (1,), (2,), (1, 2)]
        )
        self.assertEqual(recipes.first_true(range(10), pred=lambda x: x > 5), 6)
        self.assertEqual(
            list(recipes.sieve(30)), [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
        )
        self.assertEqual(
            list(recipes.batched('ABCDEFG', 3)),
            [('A', 'B', 'C'), ('D', 'E', 'F'), ('G',)],
        )
        with self.assertRaises(ValueError):
            list(recipes.batched('ABCDEFG', 3, strict=True))


class MiscTests(unittest.TestCase):
    def test_run_length(self):
        self.assertEqual(
            list(mi.run_length.encode('abbcccdddd')),
            [('a', 1), ('b', 2), ('c', 3), ('d', 4)],
        )
        self.assertEqual(
            list(mi.run_length.decode([('a', 1), ('b', 2)])), ['a', 'b', 'b']
        )

    def test_make_decorator(self):
        chunker = mi.make_decorator(mi.chunked, result_index=0)

        @chunker(3)
        def iter_range(n):
            return iter(range(n))

        self.assertEqual(
            list(iter_range(9)), [[0, 1, 2], [3, 4, 5], [6, 7, 8]]
        )

    def test_countable(self):
        it = mi.countable(map(str, range(10)))
        self.assertEqual(it.items_seen, 0)
        next(it), next(it)
        list(it)
        self.assertEqual(it.items_seen, 10)

    def test_consumer(self):
        received = []

        @mi.consumer
        def sink():
            while True:
                received.append((yield))

        t = sink()
        t.send('red')
        t.send('fish')
        self.assertEqual(received, ['red', 'fish'])


def load_tests(loader, tests, ignore):
    tests.addTests(doctest.DocTestSuite(more))
    tests.addTests(doctest.DocTestSuite(recipes))
    return tests


if __name__ == '__main__':
    unittest.main()
