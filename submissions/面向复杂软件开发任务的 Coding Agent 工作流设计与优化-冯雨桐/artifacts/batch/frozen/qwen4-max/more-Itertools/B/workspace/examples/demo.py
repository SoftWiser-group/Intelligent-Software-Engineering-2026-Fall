"""Example: data chunking and sliding-window processing with More-Itertools.

Run with: python examples/demo.py
"""

from more_itertools import chunked, ichunked, peekable, spy, windowed


def main():
    # 1. Fixed-size chunking of a dataset.
    print('chunked:', list(chunked('ABCDEF', 3)))
    # -> [['A', 'B', 'C'], ['D', 'E', 'F']]

    # 2. Lazy chunking of a large (potentially infinite) stream.
    chunks = ichunked(range(10), 4)
    print('ichunked first chunk:', list(next(chunks)))
    # -> [0, 1, 2, 3]

    # 3. Sliding windows for stream processing.
    print('windowed:', list(windowed([1, 2, 3, 4, 5], 3)))
    # -> [(1, 2, 3), (2, 3, 4), (3, 4, 5)]

    # 4. Stepped windows with a fill value (e.g. moving averages).
    data = [1, 2, 3, 4, 5, 6]
    averages = [sum(w) / len(w) for w in windowed(data, 3, fillvalue=0, step=2)]
    print('stepped window averages:', averages)

    # 5. Lookahead without consuming.
    p = peekable(iter(data))
    print('peek:', p.peek(), '| then next:', next(p))
    head, rest = spy(data, 2)
    print('spy head:', head, '| full stream intact:', list(rest))


if __name__ == '__main__':
    main()
