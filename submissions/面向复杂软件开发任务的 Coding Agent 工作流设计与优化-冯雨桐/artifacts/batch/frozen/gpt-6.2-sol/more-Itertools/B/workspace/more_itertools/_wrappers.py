"""Iterator adapters, extended slicing, and stream transformations."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable, Iterator, Mapping
from concurrent.futures import Future
from functools import wraps
from itertools import chain, count, dropwhile, islice, repeat
from operator import index
from queue import Empty, Full, Queue
from threading import Event, Thread
from time import monotonic
from typing import Any, ContextManager, NoReturn, TypeVar, overload

__all__ = [
    'AbortThread', 'adjacent', 'always_iterable', 'always_reversible', 'callback_iter',
    'collapse', 'consumer', 'count_cycle', 'countable', 'doublestarmap', 'filter_except',
    'filter_map', 'islice_extended', 'iter_suppress', 'lstrip', 'make_decorator',
    'map_except', 'map_if', 'mark_ends', 'padded', 'raise_', 'repeat_each', 'repeat_last',
    'rstrip', 'run_length', 'side_effect', 'strip', 'takewhile_inclusive', 'time_limited',
    'value_chain', 'with_iter',
]

_T = TypeVar('_T')
_U = TypeVar('_U')
_GenFn = TypeVar('_GenFn', bound=Callable[..., Iterator[Any]])
_marker = object()
_CallbackItem = tuple[tuple[Any, ...], dict[str, Any]]


def _islice_helper(it: Iterable[_T], s: slice) -> Iterator[_T]:
    """Apply a slice to a stream, buffering only what the slice requires."""
    source = iter(it)
    step = 1 if s.step is None else index(s.step)
    start = None if s.start is None else index(s.start)
    stop = None if s.stop is None else index(s.stop)
    if step == 0:
        raise ValueError('slice step cannot be zero')
    if step > 0:
        if start is not None and start < 0:
            # A negative start can only select from the tail.
            tail: deque[_T] = deque(maxlen=-start)
            length = 0
            for length, item in enumerate(source, 1):
                tail.append(item)
            left, right, stride = slice(start, stop, step).indices(length)
            offset = length - len(tail)
            yield from islice(tail, left - offset, max(0, right - offset), stride)
        elif stop is not None and stop < 0:
            pending = deque()
            for item in islice(source, start or 0, None):
                pending.append(item)
                if len(pending) > -stop:
                    yield pending.popleft()
                    for _ in range(step - 1):
                        try:
                            pending.append(next(source))
                        except StopIteration:
                            return
                        pending.popleft()
        else:
            yield from islice(source, start, stop, step)
        return

    if start is not None and start >= 0:
        if stop is None or stop >= 0:
            floor = 0 if stop is None else stop + 1
            if floor <= start:
                yield from list(islice(source, floor, start + 1))[::step]
        else:
            prefix = list(islice(source, start + 1))
            # A long enough input moves a negative stop past the start.
            length = len(prefix) + sum(1 for _ in islice(source, max(0, start - stop + 1 - len(prefix))))
            _, right, _ = slice(start, stop, step).indices(length)
            if right + 1 < len(prefix):
                yield from prefix[right + 1 :][::step]
    elif stop is not None and stop < 0:
        tail = deque(source, maxlen=max(-stop, -(start or -1)))
        yield from list(tail)[slice(start, stop, step)]
    else:
        floor = 0 if stop is None else stop + 1
        yield from list(islice(source, floor, None))[slice(start, None, step)]


class islice_extended(Iterator[_T]):
    """An iterator that supports Python slice notation, including reverse slices."""

    def __init__(self, iterable: Iterable[_T], *args: int | None) -> None:
        self._iterator = _islice_helper(iterable, slice(*args)) if args else iter(iterable)

    def __iter__(self) -> islice_extended[_T]:
        return self

    def __next__(self) -> _T:
        return next(self._iterator)

    def __getitem__(self, key: slice) -> islice_extended[_T]:
        if not isinstance(key, slice):
            raise TypeError('islice_extended requires a slice')
        return islice_extended(_islice_helper(self._iterator, key))


class AbortThread(BaseException):
    """Signal that callback iteration was cancelled before completion."""


class callback_iter(Iterator[_CallbackItem]):
    """Translate callbacks from a background function to an iterator of calls."""

    def __init__(self, func: Callable[..., Any], callback_kwd: str = 'callback',
                 wait_seconds: float = 0.1) -> None:
        if wait_seconds <= 0:
            raise ValueError('wait_seconds must be positive')
        self._func = func
        self._callback_kwd = callback_kwd
        self._wait = wait_seconds
        self._queue: Queue[_CallbackItem] = Queue(maxsize=1)
        self._cancelled = Event()
        self._future: Future[Any] = Future()
        self._started = False
        self._closed = False
        self._exhausted = False

    def _start(self) -> None:
        if not self._started and not self._closed:
            self._started = True
            Thread(target=self._worker, daemon=True).start()

    def _callback(self, *args: Any, **kwargs: Any) -> None:
        while not self._cancelled.is_set():
            try:
                self._queue.put((args, kwargs), timeout=self._wait)
            except Full:
                continue
            if not self._cancelled.is_set():
                return
        raise AbortThread

    def _worker(self) -> None:
        self._future.set_running_or_notify_cancel()
        try:
            result = self._func(**{self._callback_kwd: self._callback})
        except BaseException as exc:
            self._future.set_exception(exc)
        else:
            self._future.set_result(result)

    def __enter__(self) -> callback_iter:
        self._start()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self._closed = True
        if not self.done:
            self._cancelled.set()

    def __iter__(self) -> callback_iter:
        return self

    def __next__(self) -> _CallbackItem:
        if self._closed or self._exhausted:
            raise StopIteration
        self._start()
        while True:
            try:
                if self.done:
                    return self._queue.get_nowait()
                return self._queue.get(timeout=self._wait)
            except Empty:
                if self.done:
                    try:
                        return self._queue.get_nowait()
                    except Empty:
                        self._exhausted = True
                        self._future.result()
                        raise StopIteration from None

    def _reader(self) -> Iterator[_CallbackItem]:
        return iter(self)

    @property
    def done(self) -> bool:
        """Whether the producer has finished running."""
        return self._future.done()

    @property
    def result(self) -> Any:
        """Return the result of the producer or raise its exception."""
        if self._cancelled.is_set():
            raise AbortThread
        if not self.done:
            raise RuntimeError('producer has not finished')
        return self._future.result()


class time_limited(Iterator[_T]):
    """Yield items produced before a monotonic time limit expires."""

    def __init__(self, limit_seconds: float, iterable: Iterable[_T]) -> None:
        if limit_seconds < 0:
            raise ValueError('limit_seconds must be nonnegative')
        self._deadline = monotonic() + limit_seconds
        self._source = iter(iterable)
        self._zero = limit_seconds == 0
        self.timed_out = False

    def __iter__(self) -> time_limited[_T]:
        return self

    def __next__(self) -> _T:
        if self.timed_out or self._zero:
            self.timed_out = True
            raise StopIteration
        item = next(self._source)
        if monotonic() > self._deadline:
            self.timed_out = True
            raise StopIteration
        return item


class countable(Iterator[_T]):
    """Count items as they are successfully pulled from an iterable."""

    def __init__(self, iterable: Iterable[_T]) -> None:
        self._source = iter(iterable)
        self.items_seen = 0

    def __iter__(self) -> countable[_T]:
        return self

    def __next__(self) -> _T:
        item = next(self._source)
        self.items_seen += 1
        return item


class run_length:
    """Encode and decode consecutive runs of equal items."""

    @staticmethod
    def encode(iterable: Iterable[_T]) -> Iterator[tuple[_T, int]]:
        from itertools import groupby
        from ._selection import ilen

        return ((item, ilen(group)) for item, group in groupby(iterable))

    @staticmethod
    def decode(iterable: Iterable[tuple[_T, int]]) -> Iterator[_T]:
        return chain.from_iterable(repeat(item, length) for item, length in iterable)


def always_iterable(obj: Any, base_type: type | tuple[type, ...] | None = (str, bytes)) -> Iterator[Any]:
    """Return an iterator over an iterable, scalar, or empty ``None`` value."""
    if obj is None:
        return iter(())
    if base_type is not None and isinstance(obj, base_type):
        return iter((obj,))
    try:
        return iter(obj)
    except TypeError:
        return iter((obj,))


def always_reversible(iterable: Iterable[_T]) -> Iterator[_T]:
    """Reverse the input, caching it if it cannot be reversed directly."""
    try:
        return reversed(iterable)
    except TypeError:
        return reversed(tuple(iterable))


def collapse(iterable: Iterable[Any], base_type: type | tuple[type, ...] | None = None,
             levels: int | None = None) -> Iterator[Any]:
    """Flatten nested iterables, treating text and binary strings as atomic."""
    def atomic(item: Any) -> bool:
        return isinstance(item, (str, bytes)) or (base_type is not None and isinstance(item, base_type))

    if atomic(iterable):
        yield iterable
        return
    stack = [iter(iterable)]
    while stack:
        for item in stack[-1]:
            if (levels is not None and len(stack) > levels) or atomic(item):
                yield item
                continue
            try:
                nested = iter(item)
            except TypeError:
                yield item
            else:
                stack.append(nested)
                break
        else:
            stack.pop()


def value_chain(*args: Any) -> Iterator[Any]:
    """Concatenate iterable and scalar arguments, treating strings as scalar."""
    for item in args:
        if item is None:
            yield None
        else:
            yield from always_iterable(item)


def with_iter(context_manager: ContextManager[Iterable[_T]]) -> Iterator[_T]:
    """Iterate over the value managed by a context manager."""
    with context_manager as iterable:
        yield from iterable


def side_effect(func: Callable[[Any], object], iterable: Iterable[_T], chunk_size: int | None = None,
                before: Callable[[], object] | None = None, after: Callable[[], object] | None = None,
                ) -> Iterator[_T]:
    """Run a side effect before yielding each item or chunk of items."""
    from .more import chunked

    try:
        if before is not None:
            before()
        if chunk_size is None:
            for item in iterable:
                func(item)
                yield item
        else:
            for block in chunked(iterable, chunk_size):
                func(block)
                yield from block
    finally:
        if after is not None:
            after()


def padded(iterable: Iterable[_T], fillvalue: _U | None = None,
           n: int | None = None, next_multiple: bool = False) -> Iterator[_T | _U | None]:
    """Yield the input and then pad to a minimum length or a multiple of it."""
    if n is None:
        yield from iterable
        yield from repeat(fillvalue)
    else:
        if n < 1:
            raise ValueError('n must be positive')
        size = 0
        for size, item in enumerate(iterable, 1):
            yield item
        pad = ((-size) % n if size else n) if next_multiple else n - size
        yield from repeat(fillvalue, pad)


def repeat_each(iterable: Iterable[_T], n: int = 2) -> Iterator[_T]:
    """Repeat each input item *n* times."""
    return chain.from_iterable(repeat(item, n) for item in iterable)


def repeat_last(iterable: Iterable[_T], default: _U | None = None) -> Iterator[_T | _U | None]:
    """Yield input items, then repeat the last one or the default indefinitely."""
    last: _T | _U | None = default
    for last in iterable:
        yield last
    yield from repeat(last)


def count_cycle(iterable: Iterable[_T], n: int | None = None) -> Iterator[tuple[int, _T]]:
    """Cycle through the input up to *n* times, labeling each cycle."""
    if n is not None and n <= 0:
        return
    pool = []
    for item in iterable:
        pool.append(item)
        yield 0, item
    if pool:
        for cycle_index in count(1) if n is None else range(1, n):
            for item in pool:
                yield cycle_index, item


def mark_ends(iterable: Iterable[_T]) -> Iterator[tuple[bool, bool, _T]]:
    """Label each item with flags identifying the first and last items."""
    source = iter(iterable)
    for previous in source:
        first = True
        for item in source:
            yield first, False, previous
            first = False
            previous = item
        yield first, True, previous
        return


def adjacent(predicate: Callable[[_T], object], iterable: Iterable[_T], distance: int = 1,
             ) -> Iterator[tuple[bool, _T]]:
    """Label items within *distance* of a predicate match."""
    if distance < 0:
        raise ValueError('distance must be nonnegative')
    pending: deque[_T] = deque()
    latest = -distance - 1
    length = 0
    for i, item in enumerate(iterable):
        length = i + 1
        if predicate(item):
            latest = i
        pending.append(item)
        if len(pending) > distance:
            yield latest >= i - 2 * distance, pending.popleft()
    for i, item in enumerate(pending, length - len(pending)):
        yield latest >= i - distance, item


def lstrip(iterable: Iterable[_T], pred: Callable[[_T], object]) -> Iterator[_T]:
    """Drop matching items from the beginning of an iterable."""
    return dropwhile(pred, iterable)


def rstrip(iterable: Iterable[_T], pred: Callable[[_T], object]) -> Iterator[_T]:
    """Drop the final run of matching items from an iterable."""
    pending = []
    for item in iterable:
        if pred(item):
            pending.append(item)
        else:
            yield from pending
            pending.clear()
            yield item


def strip(iterable: Iterable[_T], pred: Callable[[_T], object]) -> Iterator[_T]:
    """Drop matching items from both ends of an iterable."""
    return rstrip(lstrip(iterable, pred), pred)


def filter_except(validator: Callable[[_T], object], iterable: Iterable[_T],
                  *exceptions: type[BaseException]) -> Iterator[_T]:
    """Yield items for which validation does not raise a specified exception."""
    for item in iterable:
        try:
            validator(item)
        except exceptions:
            continue
        yield item


def map_except(function: Callable[[_T], _U], iterable: Iterable[_T],
               *exceptions: type[BaseException]) -> Iterator[_U]:
    """Yield mapped items, skipping specified exceptions."""
    for item in iterable:
        try:
            result = function(item)
        except exceptions:
            continue
        yield result


def map_if(iterable: Iterable[_T], pred: Callable[[_T], object], func: Callable[[_T], _U],
           func_else: Callable[[_T], Any] | None = None) -> Iterator[Any]:
    """Map each item with the function selected by *pred*."""
    for item in iterable:
        if pred(item):
            yield func(item)
        else:
            yield item if func_else is None else func_else(item)


def filter_map(func: Callable[[_T], _U | None], iterable: Iterable[_T]) -> Iterator[_U]:
    """Yield mapped items other than ``None``."""
    for result in map(func, iterable):
        if result is not None:
            yield result


def doublestarmap(func: Callable[..., _U], iterable: Iterable[Mapping[str, Any]]) -> Iterator[_U]:
    """Call *func* for each input mapping, unpacking it as keyword arguments."""
    return (func(**kwargs) for kwargs in iterable)


def iter_suppress(iterable: Iterable[_T], *exceptions: type[BaseException]) -> Iterator[_T]:
    """Yield items until the iterable raises a specified exception."""
    try:
        yield from iterable
    except exceptions:
        return


def takewhile_inclusive(predicate: Callable[[_T], object], iterable: Iterable[_T]) -> Iterator[_T]:
    """Yield through the first item that fails the predicate."""
    for item in iterable:
        yield item
        if not predicate(item):
            return


def raise_(exception: type[BaseException], *args: Any) -> NoReturn:
    """Raise an exception created with the supplied arguments."""
    raise exception(*args)


def consumer(func: _GenFn) -> _GenFn:
    """Prime the decorated generator so it is ready to receive values."""
    from typing import cast

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Iterator[Any]:
        generator = func(*args, **kwargs)
        next(generator)
        return generator

    return cast(_GenFn, wrapper)


def make_decorator(wrapping_func: Callable[..., _U], result_index: int = 0) -> Callable[..., Any]:
    """Create a decorator that inserts a function's return value into a wrapper."""
    def decorator(*wrapping_args: Any, **wrapping_kwargs: Any) -> Callable[..., Any]:
        def outer_wrapper(func: Callable[..., Any]) -> Callable[..., _U]:
            @wraps(func)
            def inner_wrapper(*args: Any, **kwargs: Any) -> _U:
                positional = list(wrapping_args)
                positional.insert(result_index, func(*args, **kwargs))
                return wrapping_func(*positional, **wrapping_kwargs)
            return inner_wrapper
        return outer_wrapper
    return decorator
