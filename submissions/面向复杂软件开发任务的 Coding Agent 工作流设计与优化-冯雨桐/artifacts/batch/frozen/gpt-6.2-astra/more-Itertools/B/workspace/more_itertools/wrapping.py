"""Adapt iterators, callbacks, and managed resources to iterator pipelines."""

from collections import deque
from collections.abc import Iterator, Sequence
from concurrent.futures import Future
from functools import wraps
from itertools import groupby, islice, repeat
from operator import index
from queue import Empty, Full, Queue
from threading import Event, Thread
from time import monotonic

from .grouping import chunked


def with_iter(context_manager):
    """Enter the context on iteration and exit on exhaustion or close."""
    with context_manager as source:
        for item in source:
            yield item


def side_effect(func, iterable, chunk_size=None, before=None, after=None):
    try:
        if before is not None:
            before()
        if chunk_size is None:
            for item in iterable:
                func(item)
                yield item
        else:
            for batch in chunked(iterable, chunk_size):
                func(batch)
                yield from batch
    finally:
        if after is not None:
            after()


def consumer(func):
    @wraps(func)
    def primed(*args, **kwargs):
        gen = func(*args, **kwargs)
        next(gen)
        return gen
    return primed


def make_decorator(wrapping_func, result_index=0):
    def configure(*args, **kwargs):
        def decorate(func):
            @wraps(func)
            def wrapper(*a, **kw):
                items = list(args)
                items.insert(result_index, func(*a, **kw))
                return wrapping_func(*items, **kwargs)
            return wrapper
        return decorate
    return configure


def raise_(exception, *args):
    raise exception(*args)


class countable(Iterator):
    def __init__(self, iterable):
        self._source = iter(iterable)
        self.items_seen = 0

    def __next__(self):
        item = next(self._source)
        self.items_seen += 1
        return item


class time_limited(Iterator):
    def __init__(self, limit_seconds, iterable):
        if limit_seconds < 0:
            raise ValueError('negative time limit')
        self._deadline = monotonic() + limit_seconds
        self._source = iter(iterable)
        self.timed_out = False

    def __next__(self):
        if monotonic() >= self._deadline:
            self.timed_out = True
            raise StopIteration
        item = next(self._source)
        if monotonic() > self._deadline:
            self.timed_out = True
            raise StopIteration
        return item


class AbortThread(BaseException):
    """Raised in a callback when its iterator's context has closed."""


class callback_iter(Iterator):
    def __init__(self, func, callback_kwd='callback', wait_seconds=0.1):
        if wait_seconds <= 0:
            raise ValueError('wait_seconds must be positive')
        self._func = func
        self._keyword = callback_kwd
        self._wait = wait_seconds
        self._queue = Queue(maxsize=1)
        self._cancelled = Event()
        self._future = Future()
        self._thread = None

    def _callback(self, *args, **kwargs):
        while not self._cancelled.is_set():
            try:
                self._queue.put((args, kwargs), timeout=self._wait)
                return
            except Full:
                continue
        raise AbortThread()

    def _run(self):
        try:
            value = self._func(**{self._keyword: self._callback})
        except BaseException as exc:
            self._future.set_exception(exc)
        else:
            self._future.set_result(value)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._cancelled.set()
        if self._thread is None:
            self._future.set_exception(AbortThread())
        else:
            self._thread.join()

    @property
    def done(self):
        return self._future.done()

    @property
    def result(self):
        if not self.done:
            raise RuntimeError('callback function has not completed')
        return self._future.result()

    def __next__(self):
        if self._cancelled.is_set():
            raise StopIteration
        if self._thread is None:
            self._thread = Thread(target=self._run, daemon=True)
            self._thread.start()
        while True:
            if self.done:
                try:
                    return self._queue.get_nowait()
                except Empty:
                    raise StopIteration from None
            try:
                return self._queue.get(timeout=self._wait)
            except Empty:
                continue


def _islice_helper(it, s):
    source = iter(it)
    step = 1 if s.step is None else index(s.step)
    if not step:
        raise ValueError('slice step cannot be zero')
    start, stop = s.start, s.stop
    if step > 0 and (start is None or start >= 0):
        if stop is None or stop >= 0:
            yield from islice(source, start, stop, step)
        else:
            pending = deque()
            for i, item in enumerate(islice(source, start or 0, None)):
                pending.append(item)
                if len(pending) > -stop:
                    first = pending.popleft()
                    if (i + stop) % step == 0:
                        yield first
    elif step < 0 and start is not None and start >= 0 and (stop is None or stop >= 0):
        yield from list(islice(source, start + 1))[s]
    elif step > 0 and start < 0 and (stop is None or stop < 0):
        yield from list(deque(source, maxlen=-start))[s]
    else:
        yield from list(source)[s]


class islice_extended(Iterator):
    def __init__(self, iterable, *args):
        self._source = _islice_helper(iterable, slice(*args)) if args else iter(iterable)

    def __next__(self):
        return next(self._source)

    def __getitem__(self, key):
        if not isinstance(key, slice):
            raise TypeError('expected slice')
        return type(self)(self, key.start, key.stop, key.step)


class numeric_range(Sequence):
    """Half-open arithmetic progression for numbers and date/time values."""

    def __init__(self, *args):
        if len(args) == 1:
            self.stop, = args
            self.start = type(self.stop)(0)
            self.step = type(self.stop)(1)
        elif len(args) in (2, 3):
            self.start, self.stop = args[:2]
            self.step = args[2] if len(args) == 3 else 1
        else:
            raise TypeError('expected 1 to 3 arguments')
        zero = self.step * 0
        if self.step == zero:
            raise ValueError('step cannot be zero')
        self._ascending = self.step > zero

    def __len__(self):
        distance = self.stop - self.start
        if not self._ascending:
            distance = -distance
        if distance <= self.step * 0:
            return 0
        q, r = divmod(distance, abs(self.step))
        return int(q) + bool(r)

    def _value(self, i):
        return self.start + i * self.step

    def __getitem__(self, key):
        if isinstance(key, slice):
            a, b, s = key.indices(len(self))
            return type(self)(self._value(a), self._value(b), self.step * s)
        i = index(key)
        if i < 0:
            i += len(self)
        if not 0 <= i < len(self):
            raise IndexError('numeric_range index out of range')
        return self._value(i)

    def __iter__(self):
        return map(self._value, range(len(self)))

    def __eq__(self, other):
        if not isinstance(other, numeric_range):
            return NotImplemented
        n = len(self)
        return (n == len(other) and (not n or self[0] == other[0]) and
                (n < 2 or self.step == other.step))

    def __hash__(self):
        n = len(self)
        return hash((n, self[0] if n else None, self.step if n > 1 else None))

    def __repr__(self):
        return f'numeric_range({self.start!r}, {self.stop!r}, {self.step!r})'

    def __reduce__(self):
        return type(self), (self.start, self.stop, self.step)


class run_length:
    @staticmethod
    def encode(iterable):
        for item, group in groupby(iterable):
            yield item, sum(1 for _ in group)

    @staticmethod
    def decode(iterable):
        for item, n in iterable:
            yield from repeat(item, n)
