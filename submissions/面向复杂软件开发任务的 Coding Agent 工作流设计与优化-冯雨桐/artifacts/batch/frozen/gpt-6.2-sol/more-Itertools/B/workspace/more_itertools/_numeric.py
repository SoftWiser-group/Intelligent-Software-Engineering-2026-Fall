"""Streaming numeric operations, transforms, and numeric ranges."""

from __future__ import annotations

import math
from bisect import bisect_left, insort
from cmath import exp
from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from heapq import heappop, heappush, heappushpop
from itertools import chain, islice, repeat
from operator import index, mul
from typing import Any, Generic, TypeVar, overload

__all__ = [
    'convolve', 'dft', 'dotproduct', 'idft', 'matmul', 'numeric_range',
    'outer_product', 'polynomial_derivative', 'polynomial_eval',
    'polynomial_from_roots', 'reshape', 'running_median', 'sum_of_squares',
]

_T = TypeVar('_T')
_U = TypeVar('_U')
_V = TypeVar('_V')
_NumberT = TypeVar('_NumberT')
_missing = object()


class numeric_range(Sequence[_T], Generic[_T, _U]):
    """A range-like sequence for numbers or objects with compatible steps."""

    @overload
    def __init__(self, stop: _T, /) -> None: ...

    @overload
    def __init__(self, start: _T, stop: _T, /) -> None: ...

    @overload
    def __init__(self, start: _T, stop: _T, step: _U, /) -> None: ...

    def __init__(self, *args: Any) -> None:
        if len(args) == 1:
            stop, = args
            start, step = type(stop)(0), type(stop)(1)
        elif len(args) == 2:
            start, stop = args
            step = type(start)(1)
        elif len(args) == 3:
            start, stop, step = args
        else:
            raise TypeError('numeric_range expects one to three arguments')
        self._zero = step - step
        if step == self._zero:
            raise ValueError('step must not be zero')
        self.start: _T = start
        self.stop: _T = stop
        self.step: _U = step
        self._forward = step > self._zero

    def _at(self, i: int) -> _T:
        return self.start + i * self.step

    def __bool__(self) -> bool:
        return self.start < self.stop if self._forward else self.start > self.stop

    def _length(self) -> int:
        if not self:
            return 0
        distance = self.stop - self.start if self._forward else self.start - self.stop
        stride = self.step if self._forward else -self.step
        q, r = divmod(distance, stride)
        length = int(q) + (r != self._zero)
        # Rounding in the arithmetic progression can place the estimated
        # last item exactly on the exclusive endpoint.
        if length > 1 and not self._before_stop(self._at(length - 1)):
            length -= 1
        elif self._before_stop(self._at(length)):
            length += 1
        return length

    def _before_stop(self, item: _T) -> bool:
        return item < self.stop if self._forward else item > self.stop

    def __len__(self) -> int:
        return self._length()

    def __iter__(self) -> Iterator[_T]:
        return (self._at(i) for i in range(self._length()))

    def __reversed__(self) -> Iterator[_T]:
        return (self._at(i) for i in range(self._length() - 1, -1, -1))

    @overload
    def __getitem__(self, key: int) -> _T: ...

    @overload
    def __getitem__(self, key: slice) -> numeric_range[_T, _U]: ...

    def __getitem__(self, key: int | slice) -> _T | numeric_range[_T, _U]:
        length = self._length()
        if isinstance(key, slice):
            start, stop, step = key.indices(length)
            return type(self)(self._at(start), self._at(stop), self.step * step)
        i = index(key)
        if i < 0:
            i += length
        if not 0 <= i < length:
            raise IndexError('numeric_range index out of range')
        return self._at(i)

    def index(self, value: Any, start: int = 0, stop: int | None = None) -> int:
        """Return the first index with this value, or raise ``ValueError``."""
        low, high, _ = slice(start, stop).indices(self._length())
        end = high
        try:
            while low < high:
                mid = (low + high) // 2
                item = self._at(mid)
                if (item < value) if self._forward else (value < item):
                    low = mid + 1
                else:
                    high = mid
            if low < end and self._at(low) == value:
                return low
        except TypeError:
            pass
        raise ValueError(f'{value!r} is not in numeric_range')

    def __contains__(self, value: object) -> bool:
        try:
            self.index(value)
        except ValueError:
            return False
        return True

    def count(self, value: Any) -> int:
        return int(value in self)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, numeric_range):
            return NotImplemented
        return self._identity() == other._identity()

    def _identity(self) -> tuple[Any, ...]:
        length = self._length()
        return length, self._at(0) if length else None, self.step if length > 1 else None

    def __hash__(self) -> int:
        return hash(self._identity())

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.start!r}, {self.stop!r}, {self.step!r})'

    def __reduce__(self) -> tuple[type[numeric_range], tuple[_T, _T, _U]]:
        return type(self), (self.start, self.stop, self.step)


def dotproduct(vec1: Iterable[Any], vec2: Iterable[Any]) -> Any:
    """Sum corresponding products, stopping at the shorter input."""
    return sum(map(mul, vec1, vec2))


def _sumprod(a: Iterable[Any], b: Iterable[Any]) -> Any:
    if hasattr(math, 'sumprod'):
        return math.sumprod(a, b)
    return dotproduct(a, b)


def _complex_sumprod(v1: Iterable[complex], v2: Iterable[complex]) -> complex:
    """Compute a compensated dot product for complex inputs."""
    pairs = [(complex(a), complex(b)) for a, b in zip(v1, v2)]
    real = math.fsum(part for a, b in pairs for part in (a.real * b.real, -a.imag * b.imag))
    imag = math.fsum(part for a, b in pairs for part in (a.real * b.imag, a.imag * b.real))
    return complex(real, imag)


def _fourier(signal: Iterable[complex], inverse: bool) -> Iterator[complex]:
    from decimal import Decimal

    values = tuple(signal)
    if any(isinstance(item, Decimal) for item in values):
        raise TypeError('Fourier transforms do not accept Decimal inputs')
    n = len(values)
    if not n:
        return
    sign = 1 if inverse else -1
    roots = [exp(sign * 1j * math.tau * k / n) for k in range(n)]
    for k in range(n):
        value = _complex_sumprod(values, (roots[k * j % n] for j in range(n)))
        yield value / n if inverse else value


def dft(xarr: Iterable[complex]) -> Iterator[complex]:
    """Yield the discrete Fourier transform of a finite signal."""
    return _fourier(xarr, False)


def idft(Xarr: Iterable[complex]) -> Iterator[complex]:
    """Yield the inverse discrete Fourier transform of a finite spectrum."""
    return _fourier(Xarr, True)


def convolve(signal: Iterable[Any], kernel: Iterable[Any]) -> Iterator[Any]:
    """Compute linear convolution, buffering the finite kernel and a signal window."""
    weights = tuple(reversed(tuple(kernel)))
    n = len(weights)
    if not n:
        return
    window = deque(repeat(0, n), maxlen=n)
    seen = False
    for value in signal:
        seen = True
        window.append(value)
        yield _sumprod(window, weights)
    if seen:
        for _ in range(n - 1):
            window.append(0)
            yield _sumprod(window, weights)


def outer_product(func: Callable[..., _V], xs: Iterable[_T], ys: Iterable[_U],
                  *args: Any, **kwargs: Any) -> Iterator[tuple[_V, ...]]:
    """Apply a binary function to every pair, returning one tuple per row."""
    columns = tuple(ys)
    for x in xs:
        yield tuple(func(x, y, *args, **kwargs) for y in columns)


def polynomial_from_roots(roots: Iterable[Any]) -> list[Any]:
    """Return the coefficients of a monic polynomial in descending power order."""
    coefficients = [1]
    for root in roots:
        coefficients = list(convolve(coefficients, (1, -root)))
    return coefficients


def polynomial_eval(coefficients: Iterable[Any], x: Any) -> Any:
    """Evaluate a polynomial given its descending-power coefficients."""
    coefficients = tuple(coefficients)
    terms = [coefficient * x ** i if i else coefficient
             for i, coefficient in enumerate(reversed(coefficients))]
    if any(isinstance(term, complex) for term in terms):
        return complex(math.fsum(complex(t).real for t in terms),
                       math.fsum(complex(t).imag for t in terms))
    if all(isinstance(t, (float, int)) for t in terms) and any(isinstance(t, float) for t in terms):
        return math.fsum(terms)
    return sum(terms)


def polynomial_derivative(coefficients: Iterable[Any]) -> list[Any]:
    """Return the first derivative in descending power order."""
    coefficients = tuple(coefficients)
    return [coefficient * power for coefficient, power in zip(coefficients, range(len(coefficients) - 1, 0, -1))]


def sum_of_squares(it: Iterable[Any]) -> Any:
    """Sum the squares of the input values."""
    from itertools import tee

    return _sumprod(*tee(it))


def _is_scalar(value: Any, stringlike: type | tuple[type, ...] | None = (str, bytes)) -> bool:
    """Return whether *value* is non-iterable or a configured string type."""
    if stringlike is not None and isinstance(value, stringlike):
        return True
    try:
        iter(value)
    except TypeError:
        return True
    return False


def _flatten_tensor(tensor: Iterable[Any]) -> Iterator[Any]:
    """Flatten the iterable dimensions of a tensor in depth-first order."""
    stack = [iter(tensor)]
    while stack:
        for first in stack[-1]:
            if _is_scalar(first):
                yield first
                yield from stack[-1]
            else:
                stack.append(iter(first))
                break
        else:
            stack.pop()


def reshape(matrix: Iterable[Any], shape: int | Iterable[int]) -> Iterator[Any]:
    """Flatten the input and rebuild it into the requested shape."""
    try:
        width = index(shape)
    except TypeError:
        dimensions = tuple(map(index, shape))
    else:
        if width < 1:
            raise ValueError('column count must be positive')
        source = chain.from_iterable(matrix)
        while True:
            row = tuple(islice(source, width))
            if not row:
                return
            yield row
    if any(size < 0 for size in dimensions):
        raise ValueError('dimensions must be nonnegative')
    source = _flatten_tensor(matrix)
    exhausted = False

    def build(level: int) -> Iterator[Any]:
        nonlocal exhausted
        for _ in range(dimensions[level]):
            if exhausted:
                return
            if level == len(dimensions) - 1:
                value = next(source, _missing)
                if value is _missing:
                    exhausted = True
                    return
                yield value
            else:
                row = tuple(build(level + 1))
                if row or not exhausted:
                    yield row

    if dimensions:
        yield from build(0)


def matmul(m1: Iterable[Iterable[Any]], m2: Iterable[Iterable[Any]]) -> Iterator[tuple[Any, ...]]:
    """Multiply two matrices, consuming the left input a row at a time."""
    columns = tuple(zip(*m2))
    for row in m1:
        row = tuple(row)
        yield tuple(_sumprod(row, column) for column in columns)


class _Reverse:
    def __init__(self, value: Any) -> None:
        self.value = value

    def __lt__(self, other: _Reverse) -> bool:
        return other.value < self.value


def _running_median_minheap_only(iterator: Iterable[_NumberT]) -> Iterator[_NumberT]:
    """Maintain lower and upper heaps, reversing order without arithmetic."""
    lower: list[_Reverse] = []
    upper: list[Any] = []
    for item in iterator:
        heappush(upper, heappushpop(lower, _Reverse(item)).value)
        if len(upper) > len(lower):
            heappush(lower, _Reverse(heappop(upper)))
        if len(lower) > len(upper):
            yield lower[0].value
        else:
            yield (lower[0].value + upper[0]) / 2


def _running_median_minheap_and_maxheap(iterator: Iterable[_NumberT]) -> Iterator[_NumberT]:
    """Use native max-heap operations when the runtime provides them."""
    import heapq

    if not hasattr(heapq, 'heappushpop_max'):
        yield from _running_median_minheap_only(iterator)
        return
    lower: list[Any] = []
    upper: list[Any] = []
    for item in iterator:
        heappush(upper, heapq.heappushpop_max(lower, item))
        if len(upper) > len(lower):
            heapq.heappush_max(lower, heappop(upper))
        yield lower[0] if len(lower) > len(upper) else (lower[0] + upper[0]) / 2


def _running_median_windowed(iterator: Iterable[_NumberT], maxlen: int) -> Iterator[_NumberT]:
    """Maintain the sorted values of the active sliding window."""
    window: deque[_NumberT] = deque()
    ordered: list[Any] = []
    for item in iterator:
        if len(window) == maxlen:
            ordered.pop(bisect_left(ordered, window.popleft()))
        window.append(item)
        insort(ordered, item)
        middle = len(ordered) // 2
        if len(ordered) % 2:
            yield ordered[middle]
        else:
            yield (ordered[middle - 1] + ordered[middle]) / 2


def running_median(iterable: Iterable[_NumberT], *, maxlen: int | None = None) -> Iterator[_NumberT]:
    """Yield cumulative medians, or medians of the latest *maxlen* values."""
    if maxlen is None:
        return _running_median_minheap_and_maxheap(iterable)
    maxlen = index(maxlen)
    if maxlen < 1:
        raise ValueError('maxlen must be positive')
    return _running_median_windowed(iterable, maxlen)
