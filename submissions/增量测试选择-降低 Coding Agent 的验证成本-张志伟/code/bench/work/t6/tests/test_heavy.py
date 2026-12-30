"""Broad, slow regression matrix unrelated to the injected defects.

These 500 cases exercise no library code, so coverage-based selection never
picks them -- they model the "full suite" cost a real repository pays on every
verification run.
"""
import pytest


@pytest.mark.parametrize("seed", range(400))
def test_checksum_matrix(seed):
    total = 0
    for i in range(250_000):
        total = (total + i * seed) % 1_000_003
    assert total >= 0


@pytest.mark.parametrize("n", range(100))
def test_string_matrix(n):
    text = ("ab" * 500)[: n * 10]
    assert len(text) == n * 10
