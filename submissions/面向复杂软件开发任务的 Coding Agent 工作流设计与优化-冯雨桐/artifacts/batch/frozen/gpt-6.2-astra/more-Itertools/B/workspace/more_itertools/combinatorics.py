"""Combination generation, ranking, and reservoir sampling."""

import math
import random
import heapq
from itertools import combinations, chain, repeat, islice, permutations


def _rank(index, size):
    if index < 0:
        index += size
    if not 0 <= index < size:
        raise IndexError('index out of range')
    return index


def _length(r, n):
    if r is None:
        return n
    if not 0 <= r <= n:
        raise ValueError('invalid selection length')
    return r


def nth_combination(iterable, r, index):
    pool = tuple(iterable)
    n = len(pool)
    r = _length(r, n)
    index = _rank(index, math.comb(n, r))
    result = []
    start = 0
    for remaining in range(r - 1, -1, -1):
        for i in range(start, n):
            block = math.comb(n - i - 1, remaining)
            if index < block:
                result.append(pool[i])
                start = i + 1
                break
            index -= block
    return tuple(result)


def _comb_rank(indices, n):
    rank = 0
    start = 0
    for remaining, pos in zip(range(len(indices), 0, -1), indices):
        rank += math.comb(n - start, remaining) - math.comb(n - pos, remaining)
        start = pos + 1
    return rank


def combination_index(element, iterable):
    pool = tuple(iterable)
    indices = []
    start = 0
    for x in element:
        pos = pool.index(x, start)
        indices.append(pos)
        start = pos + 1
    return _comb_rank(indices, len(pool))


def nth_combination_with_replacement(iterable, r, index):
    pool = tuple(iterable)
    if r < 0:
        raise ValueError('negative selection length')
    if not pool and r:
        raise IndexError('empty population')
    indices = nth_combination(range(len(pool) + r - 1), r, index)
    return tuple(pool[pos - i] for i, pos in enumerate(indices))


def combination_with_replacement_index(element, iterable):
    pool = tuple(iterable)
    indices = []
    start = 0
    for i, x in enumerate(element):
        start = pool.index(x, start)
        indices.append(start + i)
    return _comb_rank(indices, len(pool) + len(indices) - 1)


def nth_product(index, *args):
    pools = tuple(map(tuple, args))
    index = _rank(index, math.prod(map(len, pools)))
    result = []
    for pool in reversed(pools):
        index, digit = divmod(index, len(pool))
        result.append(pool[digit])
    return tuple(reversed(result))


def product_index(element, *args):
    element = tuple(element)
    if len(element) != len(args):
        raise ValueError('incorrect product length')
    rank = 0
    for x, pool in zip(element, args):
        pool = tuple(pool)
        rank = rank * len(pool) + pool.index(x)
    return rank


def nth_permutation(iterable, r, index):
    pool = list(iterable)
    r = _length(r, len(pool))
    index = _rank(index, math.perm(len(pool), r))
    result = []
    for remaining in range(r - 1, -1, -1):
        digit, index = divmod(index, math.perm(len(pool) - 1, remaining))
        result.append(pool.pop(digit))
    return tuple(result)


def permutation_index(element, iterable):
    pool = list(iterable)
    rank = 0
    for x in element:
        pos = pool.index(x)
        rank = rank * len(pool) + pos
        pool.pop(pos)
    return rank


def distinct_permutations(iterable, r=None):
    """Generate each ordered multiset selection once."""
    pool = list(iterable)
    r = len(pool) if r is None else r
    if not 0 <= r <= len(pool):
        return
    try:
        pool = sorted(pool)
    except TypeError:
        pass
    groups = []
    keys = []
    for item in pool:
        try:
            g = keys.index(item)
        except ValueError:
            keys.append(item)
            groups.append([])
            g = len(groups) - 1
        groups[g].append(item)
    # Each stack entry records which group supplied that position. On
    # backtracking, resume the parent's search at the following group.
    used = [0] * len(groups)
    path = []
    chosen = []
    candidate = 0
    while True:
        if len(path) == r:
            yield tuple(path)
        elif candidate < len(groups):
            group = groups[candidate]
            if used[candidate] < len(group):
                path.append(group[used[candidate]])
                used[candidate] += 1
                chosen.append(candidate)
                candidate = 0
            else:
                candidate += 1
            continue

        if not chosen:
            return
        previous = chosen.pop()
        path.pop()
        used[previous] -= 1
        candidate = previous + 1


def distinct_combinations(iterable, r):
    if r < 0:
        raise ValueError('r must be nonnegative')
    pool = tuple(iterable)

    def visit(start, prefix):
        if len(prefix) == r:
            yield prefix
            return
        seen = []
        for i in range(start, len(pool) - r + len(prefix) + 1):
            if pool[i] not in seen:
                seen.append(pool[i])
                yield from visit(i + 1, prefix + (pool[i],))
    yield from visit(0, ())


def derangements(iterable, r=None):
    pool = tuple(iterable)
    for order in permutations(range(len(pool)), r):
        if all(i != j for i, j in enumerate(order)):
            yield tuple(map(pool.__getitem__, order))


def random_derangement(iterable):
    pool = tuple(iterable)
    order = list(range(len(pool)))
    if len(order) == 1:
        raise ValueError('no derangement for a singleton')
    while True:
        random.shuffle(order)
        if all(i != j for i, j in enumerate(order)):
            return tuple(map(pool.__getitem__, order))


def powerset(iterable):
    pool = tuple(iterable)
    return chain.from_iterable(combinations(pool, r) for r in range(len(pool) + 1))


def powerset_of_sets(iterable, *, baseset=set):
    return map(baseset, powerset(dict.fromkeys(iterable)))


def partitions(iterable):
    pool = list(iterable)
    for cuts in powerset(range(1, len(pool))):
        yield [pool[a:b] for a, b in zip((0,) + cuts, cuts + (len(pool),))]


def set_partitions(iterable, k=None, min_size=None, max_size=None):
    pool = list(iterable)
    if k is not None and k < 1:
        raise ValueError('k must be positive')

    def visit(start, blocks):
        if blocks == 1:
            yield [pool[start:]]
        elif blocks <= len(pool) - start:
            item = pool[start]
            for rest in visit(start + 1, blocks - 1):
                yield [[item], *rest]
            for rest in visit(start + 1, blocks):
                for i, block in enumerate(rest):
                    yield rest[:i] + [[item, *block]] + rest[i + 1:]
    for blocks in (range(1, len(pool) + 1) if k is None else [k]):
        if blocks > len(pool):
            continue
        for result in visit(0, blocks):
            if all((min_size is None or len(b) >= min_size) and
                   (max_size is None or len(b) <= max_size) for b in result):
                yield result


def gray_product(*iterables):
    pools = tuple(map(tuple, iterables))
    if any(len(pool) < 2 for pool in pools):
        raise ValueError('each pool needs at least two items')
    positions = [0] * len(pools)
    steps = [1] * len(pools)
    while True:
        yield tuple(p[i] for p, i in zip(pools, positions))
        for k, pool in enumerate(pools):
            pos = positions[k] + steps[k]
            if 0 <= pos < len(pool):
                positions[k] = pos
                break
            steps[k] *= -1
        else:
            return


def partial_product(*iterables):
    sources = list(map(iter, iterables))
    try:
        row = [next(s) for s in sources]
    except StopIteration:
        return
    yield tuple(row)
    for i, source in enumerate(sources):
        for row[i] in source:
            yield tuple(row)


def random_combination(iterable, r):
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(random.sample(range(len(pool)), r)))


def random_combination_with_replacement(iterable, r):
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(random.choices(range(len(pool)), k=r)))


def random_product(*args, repeat=1):
    return tuple(random.choice(p) for p in list(map(tuple, args)) * repeat)


def random_permutation(iterable, r=None):
    pool = tuple(iterable)
    return tuple(random.sample(pool, len(pool) if r is None else r))


def _sample_unweighted(iterator, k, strict):
    iterator = iter(iterator)
    result = list(islice(iterator, k))
    if strict and len(result) < k:
        raise ValueError('sample exceeds population')
    if k:
        for i, x in enumerate(iterator, k + 1):
            j = random.randrange(i)
            if j < k:
                result[j] = x
    random.shuffle(result)
    return result


def _sample_weighted(iterator, k, weights, strict):
    def priorities():
        for item, weight in zip(iterator, weights):
            if weight <= 0:
                raise ValueError('weights must be positive')
            yield random.expovariate(weight), item
    chosen = heapq.nsmallest(k, priorities(), key=lambda pair: pair[0])
    if strict and len(chosen) < k:
        raise ValueError('sample exceeds population')
    return [item for _, item in chosen]


def _sample_counted(population, k, counts, strict):
    if k == 0:
        return []
    reservoir = []
    total = 0
    for item, count in zip(population, counts):
        if count < 0:
            raise ValueError('negative count')
        combined = total + count
        size = min(k, combined)
        # Sample positions, then reuse a random subset of the old reservoir.
        # A very large multiplicity costs no more space than a small one.
        picks = random.sample(range(combined), size)
        old = sum(i < total for i in picks)
        reservoir = random.sample(reservoir, old) + [item] * (size - old)
        total = combined
    if strict and total < k:
        raise ValueError('sample exceeds population')
    random.shuffle(reservoir)
    return reservoir


def sample(iterable, k, weights=None, *, counts=None, strict=False):
    if k < 0 or (weights is not None and counts is not None):
        raise ValueError('invalid sample parameters')
    if weights is not None:
        return _sample_weighted(iterable, k, weights, strict)
    if counts is not None:
        return _sample_counted(iterable, k, counts, strict)
    return _sample_unweighted(iterable, k, strict)
