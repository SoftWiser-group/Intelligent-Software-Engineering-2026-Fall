"""Demonstrate chunking and sliding windows on strings and one-shot streams."""

from more_itertools import chunked, windowed


def main() -> None:
    chunks = list(chunked('ABCDEF', 3))
    assert chunks == [['A', 'B', 'C'], ['D', 'E', 'F']]
    print(chunks)

    windows = list(windowed(range(1, 7), 3, fillvalue='!', step=2))
    assert windows == [(1, 2, 3), (3, 4, 5), (5, 6, '!')]
    print(windows)

    readings = (value for value in range(8))
    totals = map(sum, chunked(readings, 2, strict=True))
    changes = [right - left for left, right in windowed(totals, 2)]
    assert changes == [4, 4, 4]
    print(changes)


if __name__ == '__main__':
    main()
