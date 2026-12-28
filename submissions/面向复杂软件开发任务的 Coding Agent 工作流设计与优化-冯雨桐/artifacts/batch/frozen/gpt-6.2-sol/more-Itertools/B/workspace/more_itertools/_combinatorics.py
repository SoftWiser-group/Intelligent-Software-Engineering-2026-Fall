"""Combinatorial generators and direct ranking of ordered selections."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from itertools import combinations
from math import comb, perm, prod
from operator import index as as_index
from random import choice, choices, sample, shuffle
from typing import TypeVar

__all__ = [
    'combination_index', 'combination_with_replacement_index', 'derangements',
    'distinct_combinations', 'distinct_permutations', 'gray_product',
    'multinomial', 'nth_combination', 'nth_combination_with_replacement',
    'nth_permutation', 'nth_product', 'partial_product', 'partitions',
    'permutation_index', 'powerset', 'powerset_of_sets', 'product_index',
    'random_combination', 'random_combination_with_replacement',
    'random_derangement', 'random_permutation', 'random_product', 'set_partitions',
]

_T = TypeVar('_T')


def _rank(index: int, size: int) -> int:
    index = as_index(index)
    if index < 0:
        index += size
    if not 0 <= index < size:
        raise IndexError('selection index out of range')
    return index


def _selection_size(r: int, n: int) -> int:
    r = as_index(r)
    if not 0 <= r <= n:
        raise ValueError('r must be between zero and the size of the iterable')
    return r


def _unrank_combination(n: int, r: int, index: int) -> Iterator[int]:
    remaining = comb(n, r)
    index = _rank(index, remaining)
    start = 0
    while r:
        # Skipping candidates through position i removes C(n-i-1, r-1)
        # selections for each skipped position. Binary-search the prefix sum.
        lo, hi = start, n - r
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if remaining - comb(n - mid, r) <= index:
                lo = mid
            else:
                hi = mid - 1
        index -= remaining - comb(n - lo, r)
        yield lo
        start = lo + 1
        r -= 1
        remaining = comb(n - start, r)


def nth_combination(iterable: Iterable[_T], r: int, index: int) -> tuple[_T, ...]:
    """Return the combination at *index* in itertools order."""
    pool = tuple(iterable)
    return tuple(pool[i] for i in _unrank_combination(len(pool), _selection_size(r, len(pool)), index))


def nth_combination_with_replacement(iterable: Iterable[_T], r: int, index: int) -> tuple[_T, ...]:
    """Return a combination with replacement at *index* in itertools order."""
    pool = tuple(iterable)
    r = as_index(r)
    if r < 0:
        raise ValueError('r must not be negative')
    if not r or not pool:
        _rank(index, int(r == 0))
        return ()
    return tuple(pool[i - j] for j, i in enumerate(_unrank_combination(len(pool) + r - 1, r, index)))


def nth_permutation(iterable: Iterable[_T], r: int | None, index: int) -> tuple[_T, ...]:
    """Return the permutation at *index* without generating earlier selections."""
    pool = list(iterable)
    n = len(pool)
    r = n if r is None else _selection_size(r, n)
    index = _rank(index, perm(n, r))
    result = []
    for j in range(r):
        digit, index = divmod(index, perm(n - j - 1, r - j - 1))
        result.append(pool.pop(digit))
    return tuple(result)


def nth_product(index: int, *args: Iterable[_T]) -> tuple[_T, ...]:
    """Return the Cartesian product tuple at *index*."""
    pools = [tuple(arg) for arg in args]
    index = _rank(index, prod(map(len, pools)))
    result = []
    for pool in reversed(pools):
        index, digit = divmod(index, len(pool))
        result.append(pool[digit])
    return tuple(reversed(result))


def product_index(element: Iterable[_T], *args: Iterable[_T]) -> int:
    """Return the first Cartesian product rank of *element*."""
    values = tuple(element)
    if len(values) != len(args):
        raise ValueError('element has the wrong number of coordinates')
    rank = 0
    for value, iterable in zip(values, args):
        pool = tuple(iterable)
        rank = rank * len(pool) + pool.index(value)
    return rank


def combination_index(element: Iterable[_T], iterable: Iterable[_T]) -> int:
    """Return the first itertools combination rank of *element*."""
    pool = tuple(iterable)
    values = tuple(element)
    n, r, start, rank = len(pool), len(values), 0, 0
    for value in values:
        pos = pool.index(value, start, n - r + 1)
        rank += comb(n - start, r) - comb(n - pos, r)
        start = pos + 1
        r -= 1
    return rank


def combination_with_replacement_index(element: Iterable[_T], iterable: Iterable[_T]) -> int:
    """Return the first rank of a combination with replacement."""
    pool = tuple(iterable)
    values = tuple(element)
    r, start, rank = len(values), 0, 0
    for value in values:
        pos = pool.index(value, start)
        width = len(pool) + r - 1
        rank += comb(width - start, r) - comb(width - pos, r)
        start = pos
        r -= 1
    return rank


def permutation_index(element: Iterable[_T], iterable: Iterable[_T]) -> int:
    """Return the first itertools permutation rank of *element*."""
    pool = list(iterable)
    values = tuple(element)
    r = _selection_size(len(values), len(pool))
    rank = 0
    for j, value in enumerate(values):
        pos = pool.index(value)
        rank += pos * perm(len(pool) - 1, r - j - 1)
        pool.pop(pos)
    return rank


def distinct_permutations(iterable: Iterable[_T], r: int | None = None) -> Iterator[tuple[_T, ...]]:
    """Yield unique permutations without creating duplicate branches."""
    items = list(iterable)
    try:
        items = sorted(items)
    except TypeError:
        pass
    groups: list[list[_T]] = []
    hashed: dict[_T, list[_T]] = {}
    for item in items:
        try:
            group = hashed.get(item)
            if group is None:
                group = [item]
                hashed[item] = group
                groups.append(group)
            else:
                group.append(item)
        except TypeError:
            for group in groups:
                if group[0] is item or group[0] == item:
                    group.append(item)
                    break
            else:
                groups.append([item])
    r = len(items) if r is None else as_index(r)
    if not 0 <= r <= len(items):
        return
    if r == 0:
        yield ()
        return

    # Iterative backtracking avoids recursion depth limits for long inputs.
    used = [0] * len(groups)
    chosen = [0] * r
    next_group = [0] * r
    output: list[_T] = []
    depth = 0
    while depth >= 0:
        if depth == r:
            yield tuple(output)
        else:
            for j in range(next_group[depth], len(groups)):
                if used[j] < len(groups[j]):
                    next_group[depth] = j + 1
                    chosen[depth] = j
                    output.append(groups[j][used[j]])
                    used[j] += 1
                    depth += 1
                    break
            else:
                next_group[depth] = 0
                depth -= 1
                if depth >= 0:
                    used[chosen[depth]] -= 1
                    output.pop()
            continue
        depth -= 1
        used[chosen[depth]] -= 1
        output.pop()


def distinct_combinations(iterable: Iterable[_T], r: int) -> Iterator[tuple[_T, ...]]:
    """Yield one copy of each distinct positional combination."""
    pool = tuple(iterable)
    r = as_index(r)
    if r < 0:
        raise ValueError('r must not be negative')
    if r == 0:
        yield ()
        return
    if r > len(pool):
        return
    from ._selection import unique_everseen

    def candidates(start: int, width: int) -> Iterator[tuple[int, _T]]:
        stop = len(pool) - width + 1
        return unique_everseen(((i, pool[i]) for i in range(start, stop)), key=lambda p: p[1])

    output: list[_T] = []
    stack = [candidates(0, r)]
    while stack:
        for i, value in stack[-1]:
            if len(stack) == r:
                yield (*output, value)
            else:
                output.append(value)
                stack.append(candidates(i + 1, r - len(output)))
                break
        else:
            stack.pop()
            if output:
                output.pop()


def derangements(iterable: Iterable[_T], r: int | None = None) -> Iterator[tuple[_T, ...]]:
    """Yield positional permutations that have no fixed points."""
    pool = tuple(iterable)
    n = len(pool)
    r = n if r is None else as_index(r)
    if r < 0:
        raise ValueError('r must not be negative')
    if r > n:
        return
    if r == 0:
        yield ()
        return
    used = set()
    positions: list[int] = []
    candidates = [0] * r
    depth = 0
    while depth >= 0:
        if depth == r:
            yield tuple(pool[i] for i in positions)
        else:
            for i in range(candidates[depth], n):
                if i != depth and i not in used:
                    candidates[depth] = i + 1
                    used.add(i)
                    positions.append(i)
                    depth += 1
                    break
            else:
                candidates[depth] = 0
                depth -= 1
                if depth >= 0:
                    used.remove(positions.pop())
            continue
        depth -= 1
        used.remove(positions.pop())


def random_derangement(iterable: Iterable[_T]) -> tuple[_T, ...]:
    """Select a uniformly random positional derangement."""
    pool = tuple(iterable)
    if len(pool) == 1:
        raise ValueError('no derangement exists for a single item')
    order = list(range(len(pool)))
    while True:
        shuffle(order)
        if all(i != j for i, j in enumerate(order)):
            return tuple(pool[i] for i in order)


def random_product(*args: Iterable[_T], repeat: int = 1) -> tuple[_T, ...]:
    """Draw a random Cartesian product tuple."""
    pools = [tuple(arg) for arg in args] * repeat
    return tuple(map(choice, pools))


def random_permutation(iterable: Iterable[_T], r: int | None = None) -> tuple[_T, ...]:
    """Draw a random permutation of length *r*."""
    pool = tuple(iterable)
    return tuple(sample(pool, len(pool) if r is None else r))


def random_combination(iterable: Iterable[_T], r: int) -> tuple[_T, ...]:
    """Draw a random subsequence of length *r* in input order."""
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(sample(range(len(pool)), r)))


def random_combination_with_replacement(iterable: Iterable[_T], r: int) -> tuple[_T, ...]:
    """Draw indices with replacement and return their items in input order."""
    pool = tuple(iterable)
    return tuple(pool[i] for i in sorted(choices(range(len(pool)), k=r)))


def powerset(iterable: Iterable[_T]) -> Iterator[tuple[_T, ...]]:
    """Yield all positional subsets, ordered by size."""
    pool = tuple(iterable)
    for width in range(len(pool) + 1):
        yield from combinations(pool, width)


def powerset_of_sets(iterable: Iterable[_T], *, baseset: type = set) -> Iterator[set[_T] | frozenset[_T]]:
    """Yield all subsets as sets or frozensets, ignoring duplicate values."""
    atoms = [baseset((item,)) for item in dict.fromkeys(iterable)]
    for parts in powerset(atoms):
        yield baseset().union(*parts)


def partitions(iterable: Iterable[_T]) -> Iterator[list[list[_T]]]:
    """Yield all partitions into contiguous groups, ordered by group count."""
    pool = list(iterable)
    if not pool:
        yield []
        return
    for cuts in powerset(range(1, len(pool))):
        boundaries = (0, *cuts, len(pool))
        yield [pool[a:b] for a, b in zip(boundaries, boundaries[1:])]


def set_partitions(
    iterable: Iterable[_T], k: int | None = None, min_size: int | None = None,
    max_size: int | None = None,
) -> Iterator[list[list[_T]]]:
    """Yield set partitions with optional block count and size constraints."""
    pool = list(iterable)
    n = len(pool)
    if k is not None and k < 1:
        raise ValueError('k must be positive')
    minimum = 1 if min_size is None else max(1, min_size)
    maximum = n if max_size is None else max_size

    def build(start: int, blocks: int) -> Iterator[list[list[_T]]]:
        count = n - start
        if not minimum * blocks <= count <= maximum * blocks:
            return
        if blocks == 0:
            yield []
        elif blocks == 1:
            yield [pool[start:]]
        elif count == blocks:
            yield [[item] for item in pool[start:]]
        else:
            item = pool[start]
            for partition in build(start + 1, blocks - 1):
                yield [[item], *partition]
            for partition in build(start + 1, blocks):
                for i, group in enumerate(partition):
                    if len(group) < maximum:
                        yield [*partition[:i], [item, *group], *partition[i + 1:]]

    # A smaller temporary block may grow when preceding items are inserted.
    def bounded_build(start: int, blocks: int) -> Iterator[list[list[_T]]]:
        if blocks == 0:
            if start == n:
                yield []
        elif n - start >= blocks and n - start <= maximum * blocks:
            if blocks == 1:
                yield [pool[start:]]
                return
            item = pool[start]
            for partition in bounded_build(start + 1, blocks - 1):
                yield [[item], *partition]
            for partition in bounded_build(start + 1, blocks):
                for i, group in enumerate(partition):
                    if len(group) < maximum:
                        yield [*partition[:i], [item, *group], *partition[i + 1:]]

    for blocks in range(1, n + 1) if k is None else (k,):
        if minimum * blocks <= n <= maximum * blocks:
            if minimum == 1:
                yield from build(0, blocks)
            else:
                for partition in bounded_build(0, blocks):
                    if all(len(group) >= minimum for group in partition):
                        yield partition


def gray_product(*iterables: Iterable[_T]) -> Iterator[tuple[_T, ...]]:
    """Yield the Cartesian product with one coordinate change at a time."""
    pools = [tuple(iterable) for iterable in iterables]
    if any(len(pool) < 2 for pool in pools):
        raise ValueError('each iterable must have at least two items')
    positions = [0] * len(pools)
    direction = [1] * len(pools)
    while True:
        yield tuple(pool[i] for pool, i in zip(pools, positions))
        for j, pool in enumerate(pools):
            proposed = positions[j] + direction[j]
            if 0 <= proposed < len(pool):
                positions[j] = proposed
                break
            direction[j] = -direction[j]
        else:
            return


def partial_product(*iterables: Iterable[_T]) -> Iterator[tuple[_T, ...]]:
    """Advance one coordinate at a time until every input value has appeared."""
    sources = list(map(iter, iterables))
    row = []
    for source in sources:
        try:
            row.append(next(source))
        except StopIteration:
            return
    yield tuple(row)
    for i, source in enumerate(sources):
        for row[i] in source:
            yield tuple(row)


def multinomial(*counts: int) -> int:
    """Return the number of distinct arrangements with the given counts."""
    total, result = 0, 1
    for count in counts:
        if count < 0:
            raise ValueError('counts must be nonnegative')
        total += count
        result *= comb(total, count)
    return result
