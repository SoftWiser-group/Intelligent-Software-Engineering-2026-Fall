"""Enumerate, rank and unrank arrangements without materializing their space."""
from itertools import chain, combinations, permutations
from math import comb, perm, prod
import random

from ._common import strict_zip


def powerset(iterable):
    pool = tuple(iterable)
    return chain.from_iterable(combinations(pool, r) for r in range(len(pool) + 1))


def powerset_of_sets(iterable, *, baseset=set):
    return map(baseset, powerset(dict.fromkeys(iterable)))


def distinct_permutations(iterable, r=None):
    items = list(iterable)
    try:
        items = sorted(items)
    except TypeError:
        pass
    r = len(items) if r is None else r
    if not 0 <= r <= len(items):
        return
    # Each column groups equal items. Preserve original objects within a column.
    keys, columns = [], []
    for value in items:
        try:
            i = keys.index(value)
        except ValueError:
            keys.append(value)
            columns.append([value])
        else:
            columns[i].append(value)
    # Track the current path explicitly so long repeated runs need no recursion.
    used = [0] * len(columns)
    prefix = []
    path = []
    i = 0
    while True:
        if len(prefix) == r:
            yield tuple(prefix)
        else:
            while i < len(columns) and used[i] == len(columns[i]):
                i += 1
            if i < len(columns):
                prefix.append(columns[i][used[i]])
                path.append(i)
                used[i] += 1
                i = 0
                continue
        if not path:
            return
        i = path.pop()
        used[i] -= 1
        prefix.pop()
        i += 1


def distinct_combinations(iterable, r):
    if r < 0:
        raise ValueError('negative combination length')
    pool = tuple(iterable)
    prefix = []

    def visit(start, left):
        if not left:
            yield tuple(prefix)
            return
        seen = []
        for i in range(start, len(pool) - left + 1):
            if pool[i] not in seen:
                seen.append(pool[i])
                prefix.append(pool[i])
                yield from visit(i + 1, left - 1)
                prefix.pop()
    yield from visit(0, r)


def derangements(iterable, r=None):
    pool = tuple(iterable)
    for indices in permutations(range(len(pool)), len(pool) if r is None else r):
        if all(i != j for i, j in enumerate(indices)):
            yield tuple(pool[i] for i in indices)


def random_derangement(iterable):
    pool = tuple(iterable)
    indices = list(range(len(pool)))
    if len(pool) == 1:
        raise ValueError('a singleton has no derangement')
    while True:
        random.shuffle(indices)
        if all(i != j for i, j in enumerate(indices)):
            return tuple(pool[i] for i in indices)


def partitions(iterable):
    pool = list(iterable)
    for cuts in powerset(range(1, len(pool))):
        yield [pool[a:b] for a, b in zip((0, *cuts), (*cuts, len(pool)))]


def set_partitions(iterable, k=None, min_size=None, max_size=None):
    pool = list(iterable)
    if k is not None and k < 1:
        raise ValueError('k must be positive')
    lower = 1 if min_size is None else min_size
    upper = len(pool) if max_size is None else max_size

    def visit(start, groups):
        left = len(pool) - start
        if groups == 1:
            yield [pool[start:]]
        elif left == groups:
            yield [[x] for x in pool[start:]]
        else:
            item = pool[start]
            for rest in visit(start + 1, groups - 1):
                yield [[item], *rest]
            for rest in visit(start + 1, groups):
                for i, block in enumerate(rest):
                    yield [*rest[:i], [item, *block], *rest[i+1:]]

    for groups in range(1, len(pool) + 1) if k is None else (k,):
        if groups <= len(pool) and groups * lower <= len(pool) <= groups * upper:
            for part in visit(0, groups):
                if all(lower <= len(block) <= upper for block in part):
                    yield part


def _rank_index(index, size):
    if index < 0:
        index += size
    if not 0 <= index < size:
        raise IndexError('index out of range')
    return index


def _length(n, r):
    if not 0 <= r <= n:
        raise ValueError('invalid selection length')


def nth_product(index, *args):
    pools = list(map(tuple, args))
    index = _rank_index(index, prod(map(len, pools)))
    result = []
    for pool in reversed(pools):
        index, digit = divmod(index, len(pool))
        result.append(pool[digit])
    return tuple(reversed(result))


def product_index(element, *args):
    rank = 0
    for value, arg in strict_zip(element, args):
        pool = tuple(arg)
        rank = rank * len(pool) + pool.index(value)
    return rank


def nth_permutation(iterable, r, index):
    pool = list(iterable)
    n = len(pool)
    r = n if r is None else r
    _length(n, r)
    index = _rank_index(index, perm(n, r))
    result = []
    for i in range(r):
        digit, index = divmod(index, perm(n - i - 1, r - i - 1))
        result.append(pool.pop(digit))
    return tuple(result)


def permutation_index(element, iterable):
    pool = list(iterable)
    values = tuple(element)
    _length(len(pool), len(values))
    rank = 0
    for i, value in enumerate(values):
        position = pool.index(value)
        rank += position * perm(len(pool) - 1, len(values) - i - 1)
        pool.pop(position)
    return rank


def _combination_positions(n, r, index):
    _length(n, r)
    index = _rank_index(index, comb(n, r))
    start = 0
    for remaining in range(r - 1, -1, -1):
        while True:
            size = comb(n - start - 1, remaining)
            if index < size:
                break
            index -= size
            start += 1
        yield start
        start += 1


def nth_combination(iterable, r, index):
    pool = tuple(iterable)
    return tuple(pool[i] for i in _combination_positions(len(pool), r, index))


def nth_combination_with_replacement(iterable, r, index):
    pool = tuple(iterable)
    if r < 0:
        raise ValueError('negative combination length')
    if not pool and r:
        raise IndexError(index)
    n = max(0, len(pool) + r - 1)
    positions = _combination_positions(n, r, index)
    return tuple(pool[pos - i] for i, pos in enumerate(positions))


def _combination_rank(element, iterable, replacement):
    pool = tuple(iterable)
    values = tuple(element)
    r = len(values)
    n = len(pool) + (r - 1 if replacement else 0)
    start = rank = 0
    for i, value in enumerate(values):
        shift = i if replacement else 0
        position = pool.index(value, start - shift) + shift
        # Sum the sizes of all skipped prefix blocks (hockey-stick identity).
        rank += comb(n-start, r-i) - comb(n-position, r-i)
        start = position + 1
    return rank


def combination_index(element, iterable):
    return _combination_rank(element, iterable, False)


def combination_with_replacement_index(element, iterable):
    return _combination_rank(element, iterable, True)


def gray_product(*iterables):
    pools = list(map(tuple, iterables))
    if any(len(p) < 2 for p in pools):
        raise ValueError('every input must contain at least two items')
    indices = [0] * len(pools)
    directions = [1] * len(pools)
    while True:
        yield tuple(pool[i] for pool, i in zip(pools, indices))
        for j, pool in enumerate(pools):
            step = indices[j] + directions[j]
            if 0 <= step < len(pool):
                indices[j] = step
                break
            directions[j] *= -1
        else:
            return


def partial_product(*iterables):
    streams = list(map(iter, iterables))
    try:
        row = [next(stream) for stream in streams]
    except StopIteration:
        return
    yield tuple(row)
    for i, stream in enumerate(streams):
        for value in stream:
            row[i] = value
            yield tuple(row)
