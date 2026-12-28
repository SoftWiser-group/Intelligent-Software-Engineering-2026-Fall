"""Run from the project root with python -m examples.pipeline."""
from more_itertools import chunked, windowed


def main():
    print(list(chunked('ABCDEF', 3)))
    print(list(windowed(range(1, 7), 3, step=2, fillvalue='!')))
    totals = map(sum, chunked(range(6), 2))
    print(list(windowed(totals, 2)))


if __name__ == '__main__':
    main()
