"""Exercise the iterator API with finite sequences and one-shot sources."""

import cmath
import itertools as it
import pickle
import unittest
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from unittest.mock import patch

import more_itertools as mi
from more_itertools import more, recipes


class PublicApiTests(unittest.TestCase):
    def test_exports(self):
        self.assertEqual(mi.__version__, '10.8.0')
        self.assertEqual(len(mi.__all__), len(set(mi.__all__)))
        for module in (more, recipes):
            for name in module.__all__:
                with self.subTest(name=name):
                    self.assertIs(getattr(mi, name), getattr(module, name))
                    self.assertTrue(name in mi.__all__)
        self.assertIs(mi.padnone, mi.pad_none)


class ChunkAndWindowTests(unittest.TestCase):
    def test_chunked_preserves_one_shot_source_and_validates_final_chunk(self):
        source = iter('ABCDEFG')
        chunks = mi.chunked(source, 3, strict=True)
        self.assertEqual(next(chunks), ['A', 'B', 'C'])
        self.assertEqual(next(chunks), ['D', 'E', 'F'])
        with self.assertRaises(ValueError):
            next(chunks)
        self.assertEqual(list(mi.chunked(range(3), None)), [[0, 1, 2]])
        self.assertEqual(list(mi.chunked('abc', 0)), [])
        with self.assertRaises(ValueError):
            mi.chunked('abc', None, strict=True)

    def test_ichunked_prefetches_one_and_supports_out_of_order_reads(self):
        seen = []

        def source():
            for value in range(7):
                seen.append(value)
                yield value

        chunks = mi.ichunked(source(), 3)
        first = next(chunks)
        self.assertEqual(seen, [0])
        self.assertEqual(next(first), 0)
        second = next(chunks)
        self.assertEqual(seen, [0, 1, 2, 3])
        third = next(chunks)
        self.assertEqual(list(third), [6])
        self.assertEqual(list(first), [1, 2])
        self.assertEqual(list(second), [3, 4, 5])
        self.assertEqual(list(chunks), [])

    def test_dividing_and_slicing(self):
        self.assertEqual(list(mi.sliced('ABCDE', 2)), ['AB', 'CD', 'E'])
        with self.assertRaises(ValueError):
            list(mi.sliced('ABCDE', 2, strict=True))
        self.assertEqual(list(map(list, mi.divide(3, range(7)))), [[0, 1, 2], [3, 4], [5, 6]])
        self.assertEqual(list(map(list, mi.distribute(3, range(7)))), [[0, 3, 6], [1, 4], [2, 5]])
        self.assertEqual(list(mi.chunked_even(range(7), 3)), [[0, 1, 2], [3, 4], [5, 6]])
        self.assertEqual(list(mi.constrained_batches(['a', 'abcd', 'bc', 'de'], 3, strict=False)),
                         [('a',), ('abcd',), ('bc',), ('de',)])
        with self.assertRaises(ValueError):
            list(mi.constrained_batches(['abcd'], 3))

    def test_splits(self):
        self.assertEqual(list(mi.split_at('a,,b,', ','.__eq__, keep_separator=True)),
                         [['a'], [','], [], [','], ['b'], [','], []])
        self.assertEqual(list(mi.split_at('a,b,c', ','.__eq__, maxsplit=1)),
                         [['a'], ['b', ',', 'c']])
        self.assertEqual(list(mi.split_before('OneTwo', str.isupper)),
                         [list('One'), list('Two')])
        self.assertEqual(list(mi.split_after('a1b2', str.isdigit)), [list('a1'), list('b2')])
        self.assertEqual(list(mi.split_when([1, 3, 2, 3, 0], lambda a, b: a > b, 1)),
                         [[1, 3], [2, 3, 0]])
        self.assertEqual(list(mi.split_into(range(6), [1, 0, 2, None, 2])),
                         [[0], [], [1, 2], [3, 4, 5]])

    def test_windows_with_padding_steps_and_empty_input(self):
        self.assertEqual(list(mi.windowed(range(1, 7), 3, '!', 2)),
                         [(1, 2, 3), (3, 4, 5), (5, 6, '!')])
        self.assertEqual(list(mi.windowed('abcdef', 2, '-', 5)), [('a', 'b'), ('f', '-')])
        self.assertEqual(list(mi.windowed('abcde', 2, '-', 5)), [('a', 'b')])
        self.assertEqual(list(mi.windowed('A', 3, '-')), [('A', '-', '-')])
        self.assertEqual(list(mi.windowed([], 3)), [])
        self.assertEqual(list(mi.windowed([], 0)), [()])
        with self.assertRaises(ValueError):
            list(mi.windowed('A', 3, step=0))
        self.assertEqual(list(mi.windowed_complete('abc', 2)),
                         [((), ('a', 'b'), ('c',)), (('a',), ('b', 'c'), ())])

    def test_iterable_windows_and_context(self):
        self.assertEqual(list(mi.pairwise('abc')), [('a', 'b'), ('b', 'c')])
        self.assertEqual(list(mi.triplewise('abcd')), [('a', 'b', 'c'), ('b', 'c', 'd')])
        self.assertEqual(list(mi.sliding_window(iter('ab'), 3)), [])
        self.assertEqual(list(mi.sliding_window(range(10), 9)),
                         [tuple(range(9)), tuple(range(1, 10))])
        self.assertEqual(list(mi.stagger(range(4), longest=True)),
                         [(None, 0, 1), (0, 1, 2), (1, 2, 3), (2, 3, None), (3, None, None)])
        calls = []

        def predicate(value):
            calls.append(value)
            return value == 2

        self.assertEqual(list(mi.adjacent(predicate, range(5))),
                         [(False, 0), (True, 1), (True, 2), (True, 3), (False, 4)])
        self.assertEqual(calls, list(range(5)))


class LookaheadTests(unittest.TestCase):
    def test_peekable_indices_and_prepending_after_exhaustion(self):
        p = mi.peekable('abcd')
        self.assertTrue(p)
        self.assertEqual((p.peek(), p[2], p[:3:2]), ('a', 'c', ['a', 'c']))
        self.assertEqual(next(p), 'a')
        self.assertEqual(p[-1], 'd')
        self.assertEqual(p[::-1], ['d', 'c', 'b'])
        p.prepend('x', 'y')
        self.assertEqual(''.join(p), 'xybcd')
        self.assertFalse(p)
        self.assertEqual(p.peek(None), None)
        with self.assertRaises(StopIteration):
            p.peek()
        p.prepend('z')
        self.assertEqual(next(p), 'z')

    def test_spy_replays_even_after_preview_mutation(self):
        preview, source = mi.spy(it.count(), 3)
        self.assertEqual(preview, [0, 1, 2])
        preview.clear()
        self.assertEqual(mi.take(5, source), [0, 1, 2, 3, 4])

    def test_seek_and_relative_seek(self):
        source = mi.seekable(range(10))
        cache = source.elements()
        self.assertEqual(repr(cache), 'SequenceView([])')
        self.assertEqual(source.peek(), 0)
        self.assertEqual(cache[:], [0])
        source.seek(5)
        self.assertEqual(next(source), 5)
        source.relative_seek(-3)
        self.assertEqual(next(source), 3)
        source.seek(99)
        self.assertFalse(source)
        source.seek(0)
        self.assertEqual(next(source), 0)
        self.assertEqual(list(cache), list(range(10)))

    def test_bounded_seek_cache(self):
        source = mi.seekable(it.count(), maxlen=2)
        self.assertEqual(mi.take(4, source), [0, 1, 2, 3])
        self.assertEqual(list(source.elements()), [2, 3])
        source.seek(0)
        self.assertEqual(mi.take(4, source), [2, 3, 4, 5])
        no_cache = mi.seekable('ab', maxlen=0)
        self.assertEqual((no_cache.peek(), no_cache.peek(), next(no_cache)), ('a', 'a', 'a'))
        self.assertEqual(list(no_cache), ['b'])

    def test_extended_slicing_matches_sequence_slicing(self):
        data = list('abcdef')
        stops = [None, -10, -3, 0, 1, 4, 10]
        for start, stop, step in it.product(stops, stops, [None, -3, -1, 1, 2]):
            s = slice(start, stop, step)
            self.assertEqual(list(mi.islice_extended(iter(data))[s]), data[s], s)
        self.assertEqual(list(mi.islice_extended(it.count(), 110, 99, -2)),
                         [110, 108, 106, 104, 102, 100])
        self.assertEqual(mi.take(3, mi.islice_extended(it.count(), 1, -2)), [1, 2, 3])


class ProcessingTests(unittest.TestCase):
    def test_groups_and_uniqueness(self):
        grouped = mi.bucket('abacca', key=str.upper, validator=lambda key: key.isupper())
        self.assertNotIn('a', grouped)
        self.assertIn('C', grouped)
        self.assertEqual(sorted(grouped), ['A', 'B', 'C'])
        self.assertEqual(list(grouped['A']), ['a'] * 3)
        self.assertEqual(list(grouped['C']), ['c'] * 2)
        self.assertEqual(list(mi.groupby_transform('aBb', str.upper, str.lower, ''.join)),
                         [('A', 'a'), ('B', 'bb')])
        self.assertEqual([list(g) for g in mi.consecutive_groups([1, 2, 9, 10, 20])],
                         [[1, 2], [9, 10], [20]])
        self.assertEqual(list(mi.classify_unique('otto')),
                         [('o', True, True), ('t', True, True), ('t', False, False), ('o', True, False)])
        self.assertEqual(list(mi.unique_everseen([[1], [1], [2]])), [[1], [2]])
        self.assertEqual(list(mi.unique_in_window([0, 1, 0, 2, 3, 0], 3)), [0, 1, 2, 3, 0])
        self.assertFalse(mi.all_unique('ABCb', str.lower))
        self.assertEqual(mi.unique_to_each('mississippi', 'missouri'), [['p', 'p'], ['o', 'u', 'r']])

    def test_combining_streams(self):
        self.assertEqual(list(mi.interleave([1, 2, 3], 'ab')), [1, 'a', 2, 'b'])
        self.assertEqual(list(mi.interleave_longest([1, 2, 3], 'ab')), [1, 'a', 2, 'b', 3])
        self.assertEqual(list(mi.interleave_evenly([[1, 2, 3], [4, 5], [6, 7, 8]])),
                         [1, 6, 4, 2, 7, 3, 8, 5])
        self.assertEqual(list(map(list, mi.unzip(iter([('a', 1), ('b', 2)])))),
                         [['a', 'b'], [1, 2]])
        self.assertEqual(mi.sort_together([(4, 3, 2, 1), 'abcd']), [(1, 2, 3, 4), ('d', 'c', 'b', 'a')])
        self.assertEqual(list(mi.zip_broadcast([1, 2], 'x', strict=True)), [(1, 'x'), (2, 'x')])
        with self.assertRaises(ValueError):
            list(mi.zip_broadcast([1, 2], 'x', [3], strict=True))
        self.assertEqual(list(mi.value_chain(None, 'ab', [1, [2]], 3)), [None, 'ab', 1, [2], 3])
        self.assertEqual(list(mi.collapse([(1, 2), ([3, 4], [[5]])])), [1, 2, 3, 4, 5])
        self.assertEqual(list(mi.collapse([('a', ['b']), ('c', ['d'])], levels=1)),
                         ['a', ['b'], 'c', ['d']])

    def test_transforms_and_selection(self):
        self.assertEqual(list(mi.filter_except(int, ['1', '2', 'three'], ValueError)), ['1', '2'])
        self.assertEqual(list(mi.map_except(int, ['1', None], ValueError, TypeError)), [1])
        self.assertEqual(list(mi.filter_map(lambda x: x if x < 2 else None, range(3))), [0, 1])
        self.assertEqual(list(mi.map_if(range(4), lambda x: x % 2, lambda x: x * 2)), [0, 2, 2, 6])
        self.assertEqual(list(mi.extract(it.count(), [7, 4, 11, 11, 14])), [7, 4, 11, 11, 14])
        self.assertEqual(list(mi.rlocate([0, 1, 0, 1])), [3, 1])
        self.assertEqual(list(mi.strip([0, 0, 1, 0, 2, 0], lambda x: not x)), [1, 0, 2])
        self.assertEqual(mi.nth_or_last(iter('ab'), 5), 'b')
        self.assertEqual(mi.last([], 'default'), 'default')
        self.assertEqual(mi.first([None]), None)
        self.assertEqual(mi.one([42]), 42)
        with self.assertRaises(RuntimeError):
            mi.one([42, 43], too_long=RuntimeError)
        counts = []
        self.assertEqual(list(mi.strictly_n('ab', 1, too_long=counts.append)), ['a'])
        self.assertEqual(counts, [2])
        self.assertEqual(mi.minmax([5, 30], key=str), (30, 5))
        self.assertEqual(mi.argmax([1, 3, 3, 2]), 1)
        self.assertEqual(mi.argmin('bcadea'), 2)
        self.assertTrue(mi.exactly_n([True, False, True], 2))
        self.assertFalse(mi.is_sorted([1, 2, 2], strict=True))
        self.assertEqual(''.join(mi.longest_common_prefix(['abcd', 'abc', 'abf'])), 'ab')
        self.assertTrue(mi.iequals('abc', iter('abc'), list('abc')))

    def test_summary_and_context(self):
        self.assertEqual(mi.map_reduce('abbccc', str.upper, lambda _: 1, sum),
                         {'A': 1, 'B': 2, 'C': 3})
        self.assertEqual(mi.join_mappings(x={'a': 1}, y={'a': 2, 'b': 3}),
                         {'a': {'x': 1, 'y': 2}, 'b': {'y': 3}})
        events = []

        @contextmanager
        def manager():
            events.append('enter')
            try:
                yield range(5)
            finally:
                events.append('exit')

        values = mi.with_iter(manager())
        self.assertEqual(next(values), 0)
        values.close()
        self.assertEqual(events, ['enter', 'exit'])
        sums = []
        self.assertEqual(list(mi.side_effect(lambda chunk: sums.append(sum(chunk)), range(5), 2)),
                         list(range(5)))
        self.assertEqual(sums, [1, 5, 4])
        chunker = mi.make_decorator(mi.chunked)
        self.assertEqual(list(chunker(2)(range)(4)), [[0, 1], [2, 3]])
        tracked = mi.countable(range(2))
        self.assertEqual(tracked.items_seen, 0)
        self.assertEqual(list(tracked), [0, 1])
        self.assertEqual(tracked.items_seen, 2)
        self.assertEqual(''.join(mi.run_length.decode(mi.run_length.encode('aaabbba'))), 'aaabbba')

    def test_callback_adapter_and_clock(self):
        def worker(emit):
            emit(1, color='red')
            emit(2, color='blue')
            return 3

        with mi.callback_iter(worker, callback_kwd='emit', wait_seconds=0.01) as source:
            self.assertEqual(next(source), ((1,), {'color': 'red'}))
            with self.assertRaises(RuntimeError):
                _ = source.result
            self.assertEqual(list(source), [((2,), {'color': 'blue'})])
        self.assertTrue(source.done)
        self.assertEqual(source.result, 3)
        with mi.callback_iter(worker, callback_kwd='emit', wait_seconds=0.01) as source:
            next(source)
        with self.assertRaises(mi.AbortThread):
            _ = source.result

        def failing_worker(callback):
            callback('first')
            raise LookupError('worker error')

        with mi.callback_iter(failing_worker) as source:
            self.assertEqual(list(source), [(('first',), {})])
        with self.assertRaisesRegex(LookupError, 'worker error'):
            _ = source.result
        with patch.object(more, 'monotonic', side_effect=[0, 0.5, 1.5]):
            limited = mi.time_limited(1, 'abc')
            self.assertEqual(list(limited), ['a'])
            self.assertTrue(limited.timed_out)


class CombinatoricAndNumericTests(unittest.TestCase):
    def test_ranking_and_unranking(self):
        cases = [(it.combinations, mi.nth_combination, mi.combination_index),
                 (it.permutations, mi.nth_permutation, mi.permutation_index),
                 (it.combinations_with_replacement, mi.nth_combination_with_replacement,
                  mi.combination_with_replacement_index)]
        for generate, unrank, rank in cases:
            pool = tuple('abcd')
            rows = list(generate(pool, 3))
            for index, row in enumerate(rows):
                self.assertEqual(unrank(iter(pool), 3, index), row)
                self.assertEqual(unrank(iter(pool), 3, index - len(rows)), row)
                self.assertEqual(rank(row, iter(pool)), index)
        self.assertEqual(mi.nth_product(-1, 'ab', range(3)), ('b', 2))
        self.assertEqual(mi.product_index([8, 2], range(10), range(5)), 42)
        with self.assertRaises(IndexError):
            mi.nth_product(0, [], [1])

    def test_distinct_combinatorics(self):
        self.assertEqual(list(mi.distinct_permutations([1, 0, 1], 2)), [(0, 1), (1, 0), (1, 1)])
        self.assertEqual(len(list(mi.distinct_permutations(iter([1, True, '3'])))), 3)
        self.assertEqual(list(mi.distinct_combinations([0, 0, 1], 2)), [(0, 0), (0, 1)])
        self.assertEqual(list(mi.derangements(range(3), 2)), [(1, 0), (1, 2), (2, 0)])
        self.assertEqual(list(mi.set_partitions('abc', 2)),
                         [[['a'], ['b', 'c']], [['a', 'b'], ['c']], [['b'], ['a', 'c']]])
        self.assertEqual(list(mi.partitions('ab')), [[['a', 'b']], [['a'], ['b']]])
        self.assertEqual(list(mi.gray_product('AB', 'CD')),
                         [('A', 'C'), ('B', 'C'), ('B', 'D'), ('A', 'D')])
        self.assertEqual(list(mi.partial_product('AB', 'C', 'DE')),
                         [('A', 'C', 'D'), ('B', 'C', 'D'), ('B', 'C', 'E')])
        self.assertEqual(set(mi.powerset_of_sets([1, 1, 2], baseset=frozenset)),
                         {frozenset(), frozenset({1}), frozenset({2}), frozenset({1, 2})})

    def test_sampling(self):
        selection = mi.sample(iter(range(100)), 10, strict=True)
        self.assertEqual(len(set(selection)), 10)
        self.assertTrue(set(selection) <= set(range(100)))
        self.assertEqual(mi.sample('ABC', 3, weights=[0, 1, 0]), ['B'])
        self.assertEqual(Counter(mi.sample('AB', 4, counts=[3, 1], strict=True)),
                         Counter(A=3, B=1))
        self.assertEqual(mi.sample('A', 2, counts=[10**30], strict=True), ['A', 'A'])
        with self.assertRaises(ValueError):
            mi.sample([42], 2, strict=True)
        permutation = mi.random_derangement('abcd')
        self.assertEqual(set(permutation), set('abcd'))
        self.assertTrue(all(a != b for a, b in zip(permutation, 'abcd')))

    def test_numeric_range(self):
        self.assertEqual(list(mi.numeric_range(3.5)), [0., 1., 2., 3.])
        interval = mi.numeric_range(Fraction(1, 2), Fraction(5, 2), Fraction(1, 2))
        self.assertEqual(tuple(interval), (Fraction(1, 2), 1, Fraction(3, 2), 2))
        self.assertEqual(list(interval[::-1]), list(reversed(interval)))
        self.assertEqual(interval.index(Fraction(3, 2)), 2)
        self.assertEqual(pickle.loads(pickle.dumps(interval)), interval)
        self.assertEqual(list(mi.numeric_range(Decimal('2.1'), Decimal('5.1'))),
                         list(map(Decimal, ['2.1', '3.1', '4.1'])))
        self.assertEqual(list(mi.numeric_range(datetime(2025, 1, 1), datetime(2025, 1, 3),
                                               timedelta(days=1))),
                         [datetime(2025, 1, 1), datetime(2025, 1, 2)])

    def test_numeric_recipes(self):
        signal = [1, 2 - 1j, -1j, -1 + 2j]
        spectrum = [2, -2 - 2j, -2j, 4 + 4j]
        self.assertTrue(all(map(cmath.isclose, mi.dft(signal), spectrum)))
        self.assertTrue(all(map(cmath.isclose, mi.idft(spectrum), signal)))
        self.assertEqual(list(mi.convolve([1, -1, -20], [1, -3])), [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_from_roots([5, -4, 3]), [1, -4, -17, 60])
        self.assertEqual(mi.polynomial_eval([1, -4, -17, 60], 2.5), 8.125)
        self.assertEqual(mi.polynomial_derivative([1, -4, -17, 60]), [3, -8, -17])
        self.assertEqual(list(mi.matmul([(7, 5), (3, 5)], [(2, 5), (7, 9)])), [(49, 80), (41, 60)])
        self.assertEqual(list(mi.reshape([(0, 1), (2, 3), (4, 5)], (2, 1, 3, 1))),
                         [(((0,), (1,), (2,)),), (((3,), (4,), (5,)),)])
        self.assertEqual(list(mi.running_median([5.0, 9.0, 4.0, 12.0, 8.0, 9.0], maxlen=3)),
                         [5.0, 7.0, 5.0, 9.0, 8.0, 9.0])
        self.assertEqual(mi.ilen(mi.sieve(1000)), 168)
        self.assertEqual(mi.nth_prime(100), 547)
        self.assertEqual(mi.nth_prime(200_000_000, approximate=True), 4217820427)
        self.assertTrue(mi.is_prime(18_446_744_073_709_551_557))
        self.assertFalse(mi.is_prime(561))
        self.assertEqual(list(mi.factor(360)), [2, 2, 2, 3, 3, 5])
        self.assertEqual(list(mi.factor(223 * 227)), [223, 227])
        self.assertEqual(mi.totient(9), 6)
        self.assertEqual(mi.multinomial(3, 4, 2), 1260)


class RecipeTests(unittest.TestCase):
    def test_grouping_and_adapters(self):
        self.assertEqual(list(recipes.grouper('ABCD', 3, fillvalue='x')),
                         [('A', 'B', 'C'), ('D', 'x', 'x')])
        self.assertEqual(list(recipes.grouper('ABCD', 3, 'ignore')), [('A', 'B', 'C')])
        with self.assertRaises(ValueError):
            list(recipes.batched('ABCD', 3, strict=True))
        self.assertEqual(''.join(recipes.roundrobin('ABC', 'D', 'EF')), 'ADEBFC')
        self.assertEqual(list(recipes.iter_index('ABCDABCD', 'AB')), [0, 4])
        self.assertEqual(list(recipes.iter_index(range(20), 4, 2, 5)), [4])
        even, odd = recipes.partition(lambda x: x % 2, range(6))
        self.assertEqual(list(odd), [1, 3, 5])
        self.assertEqual(list(even), [0, 2, 4])
        before, after = recipes.before_and_after(str.isupper, 'ABCdEfGhI')
        self.assertEqual(''.join(before), 'ABC')
        self.assertEqual(''.join(after), 'dEfGhI')
        self.assertEqual(recipes.take(5, recipes.pad_none(range(3))), [0, 1, 2, None, None])


if __name__ == '__main__':
    unittest.main()
