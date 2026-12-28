"""Usage examples for more_itertools. Run: python examples/demo.py"""

from more_itertools import chunked, peekable, seekable, spy, windowed, pairwise

print(list(chunked('ABCDEF', 3)))  # [['A', 'B', 'C'], ['D', 'E', 'F']]
print(list(windowed([1, 2, 3, 4, 5], 3)))  # [(1, 2, 3), (2, 3, 4), (3, 4, 5)]
print(list(pairwise('ABC')))  # [('A', 'B'), ('B', 'C')]

p = peekable('abc')
print(p.peek(), next(p), list(p))  # a a ['b', 'c']

head, it = spy('abcdef', 2)
print(head, ''.join(it))  # ['a', 'b'] abcdef

s = seekable('xyz')
print(list(s))
s.seek(0)
print(next(s))  # x
