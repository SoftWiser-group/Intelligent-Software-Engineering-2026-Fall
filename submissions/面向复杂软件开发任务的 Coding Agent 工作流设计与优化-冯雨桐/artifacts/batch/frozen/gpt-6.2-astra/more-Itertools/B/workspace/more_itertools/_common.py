"""Shared protocol and type names for the public interfaces."""

from decimal import Decimal
from fractions import Fraction
from typing import Any, Callable, Iterator, Protocol, Sequence, Type, TypeVar, Union

_T = TypeVar('_T')
_T1 = TypeVar('_T1')
_T2 = TypeVar('_T2')
_T3 = TypeVar('_T3')
_T4 = TypeVar('_T4')
_U = TypeVar('_U')
_V = TypeVar('_V')
_W = TypeVar('_W')
_T_co = TypeVar('_T_co', covariant=True)
_GenFn = TypeVar('_GenFn', bound=Callable[..., Iterator[Any]])
_NumberT = TypeVar('_NumberT', float, Decimal, Fraction)
_Raisable = Union[BaseException, Type[BaseException]]
_marker = object()


class _SizedIterable(Protocol[_T_co]):
    def __iter__(self) -> Iterator[_T_co]: ...
    def __len__(self) -> int: ...


class _SizedReversible(_SizedIterable[_T_co], Protocol[_T_co]):
    def __reversed__(self) -> Iterator[_T_co]: ...


class _SupportsSlicing(Protocol[_T_co]):
    def __getitem__(self, key: slice, /) -> Sequence[_T_co]: ...


class _SupportsLessThan(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...


_SupportsLessThanT = TypeVar('_SupportsLessThanT', bound=_SupportsLessThan)
