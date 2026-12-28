"""Shared sentinels, protocols and iterator primitives."""
from collections.abc import Iterator
from decimal import Decimal
from fractions import Fraction
from itertools import islice, zip_longest
from typing import Any, Callable, Protocol, TypeVar, Union

_marker = object()
_T = TypeVar('_T')
_T1 = TypeVar('_T1')
_T2 = TypeVar('_T2')
_T3 = TypeVar('_T3')
_T4 = TypeVar('_T4')
_T5 = TypeVar('_T5')
_U = TypeVar('_U')
_V = TypeVar('_V')
_W = TypeVar('_W')
_T_co = TypeVar('_T_co', covariant=True)
_GenFn = TypeVar('_GenFn', bound=Callable[..., Iterator[Any]])
_NumberT = TypeVar('_NumberT', float, Decimal, Fraction)
_Raisable = Union[BaseException, type[BaseException]]


class _SizedIterable(Protocol[_T_co]):
    def __len__(self) -> int: ...
    def __iter__(self) -> Iterator[_T_co]: ...


class _SizedReversible(_SizedIterable[_T_co], Protocol[_T_co]):
    def __reversed__(self) -> Iterator[_T_co]: ...


class _SupportsSlicing(Protocol[_T_co]):
    def __getitem__(self, index: slice) -> _T_co: ...


class _SupportsLessThan(Protocol):
    def __lt__(self, other: Any) -> bool: ...


_SupportsLessThanT = TypeVar('_SupportsLessThanT', bound=_SupportsLessThan)


def take(n, iterable):
    """Collect up to n items in a list. None collects the remainder."""
    return list(islice(iterable, n))


def strict_zip(*iterables):
    for row in zip_longest(*iterables, fillvalue=_marker):
        if any(item is _marker for item in row):
            raise ValueError('iterables have different lengths')
        yield row


def duplicates(iterable, key):
    seen = set()
    unhashable = []
    for item in iterable:
        value = item if key is None else key(item)
        try:
            fresh = value not in seen
            if fresh:
                seen.add(value)
        except TypeError:
            fresh = value not in unhashable
            if fresh:
                unhashable.append(value)
        yield item, value, fresh
