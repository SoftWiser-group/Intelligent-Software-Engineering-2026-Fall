"""Examples across the functional modules and unified public namespace."""
import itertools as it
import unittest
from collections import Counter

import more_itertools as mi


class PublicApiTests(unittest.TestCase):
    def test_namespace(self):
        self.assertEqual(mi.__version__, '10.8.0')
        self.assertEqual(len(set(mi.__all__)), len(mi.__all__))
        for module in (mi.more, mi.recipes):
            for name in module.__all__:
                self.assertIs(getattr(module, name), getattr(mi, name))

    def test_transforms(self):
        cases = [
            (mi.padded([1, 2, 3, 4], n=3, next_multiple=True), [1, 2, 3, 4, None, None]),
            (mi.repeat_each('ab', 2), list('aabb')),
            (mi.intersperse(':', 'abcde', 2), list('ab:cd:e')),
            (mi.always_iterable('abc'), ['abc']),
            (mi.always_reversible(iter('abc')), list('cba')),
            (mi.collapse([('a', ['b']), ('c', ['d'])], levels=1), ['a', ['b'], 'c', ['d']]),
            (mi.strip('..a.b..', '.'.__eq__), list('a.b')),
            (mi.map_if(range(3), bool, str), [0, '1', '2']),
            (mi.filter_map(lambda x: x if x != 1 else None, range(3)), [0, 2]),
            (mi.filter_except(int, ['1', 'bad', 2], ValueError), ['1', 2]),
            (mi.map_except(int, ['1', 'bad', 2], ValueError), [1, 2]),
            (mi.run_length.decode(mi.run_length.encode('abbccc')), list('abbccc')),
            (mi.count_cycle('ab', 2), [(0, 'a'), (0, 'b'), (1, 'a'), (1, 'b')]),
            (mi.mark_ends('ab'), [(True, False, 'a'), (False, True, 'b')]),
            (mi.longest_common_prefix(['abcd', 'abc', 'abf']), list('ab')),
            (mi.rlocate('abcb', 'b'.__eq__), [3, 1]),
            (mi.windowed_complete('abc', 2), [((), ('a', 'b'), ('c',)), (('a',), ('b', 'c'), ())]),
            (mi.takewhile_inclusive(lambda x: x < 3, range(5)), [0, 1, 2, 3]),
        ]
        for stream, expected in cases:
            with self.subTest(stream=stream):
                self.assertEqual(list(stream), expected)
        self.assertTrue(mi.exactly_n(range(10), 3, lambda x: x < 3))
        self.assertTrue(mi.all_unique(['A', 'a']))
        self.assertFalse(mi.all_unique(['A', 'a'], str.lower))
        self.assertFalse(mi.is_sorted([3, 2, 2], reverse=True, strict=True))

    def test_combining(self):
        self.assertEqual(list(mi.stagger(range(3))), [(None, 0, 1), (0, 1, 2)])
        self.assertEqual(list(mi.zip_offset('0123', 'abcdef', offsets=(0, 1), longest=True)), [('0', 'b'), ('1', 'c'), ('2', 'd'), ('3', 'e'), (None, 'f')])
        self.assertEqual(list(mi.zip_broadcast('abc', 0, 'xyz', scalar_types=None)), [('a', 0, 'x'), ('b', 0, 'y'), ('c', 0, 'z')])
        with self.assertRaises(ValueError):
            list(mi.zip_broadcast([1, 2, 3], [4], 0, strict=True))
        self.assertEqual([list(col) for col in mi.unzip(zip('abc', range(3)))], [list('abc'), [0, 1, 2]])
        self.assertEqual(mi.sort_together([[3, 1, 2], [0, 1, 0], 'cba'], key_list=(1, 2)), [(2, 3, 1), (0, 0, 1), ('a', 'c', 'b')])
        self.assertEqual(mi.unique_to_each('mississippi', 'missouri'), [list('pp'), list('our')])
        self.assertEqual(list(mi.interleave('abc', '12')), list('a1b2'))
        self.assertEqual(list(mi.interleave_longest('abc', '12')), list('a1b2c'))
        self.assertEqual(list(mi.interleave_evenly([range(1, 6), 'ab'])), [1, 2, 'a', 3, 4, 'b', 5])
        result = list(mi.interleave_randomly('abcd', '123'))
        self.assertEqual(''.join(x for x in result if x.isalpha()), 'abcd')
        self.assertEqual(''.join(x for x in result if x.isdigit()), '123')
        self.assertEqual(mi.join_mappings(a={1: 2, 2: 3}, b={1: 4}), {1: {'a': 2, 'b': 4}, 2: {'a': 3}})
        self.assertEqual(list(mi.constrained_batches(['abc', 'de', 'f'], 4)), [('abc',), ('de', 'f')])

    def test_sampling(self):
        for k in (0, 1, 3, 8):
            weighted = mi.sample('abc', k, weights=iter([1, 2, 3]))
            self.assertEqual(len(set(weighted)), min(k, 3))
            counted = mi.sample('abc', k, counts=iter([1, 2, 3]))
            self.assertEqual(len(counted), min(k, 6))
            self.assertFalse(Counter(counted) - Counter(a=1, b=2, c=3))
        with self.assertRaises(ValueError):
            mi.sample('ab', 3, strict=True)
        for length in range(2, 8):
            row = mi.random_derangement(range(length))
            self.assertEqual(sorted(row), list(range(length)))
            self.assertTrue(all(i != j for i, j in enumerate(row)))
