"""Adapt callback, generator and context-managed interfaces to streams."""
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from queue import Empty, Queue
from threading import Event
from time import monotonic

from ._common import _marker
from .grouping import chunked


def with_iter(context_manager):
    with context_manager as iterable:
        yield from iterable


def side_effect(func, iterable, chunk_size=None, before=None, after=None):
    try:
        if before is not None:
            before()
        if chunk_size is None:
            for item in iterable:
                func(item)
                yield item
        else:
            for group in chunked(iterable, chunk_size):
                func(group)
                yield from group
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


def raise_(exception, *args):
    raise exception(*args)


def make_decorator(wrapping_func, result_index=0):
    def factory(*args, **kwargs):
        def decorate(func):
            @wraps(func)
            def wrapped(*inner_args, **inner_kwargs):
                arguments = list(args)
                arguments.insert(result_index, func(*inner_args, **inner_kwargs))
                return wrapping_func(*arguments, **kwargs)
            return wrapped
        return decorate
    return factory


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
            raise ValueError('limit must be nonnegative')
        self._deadline = monotonic() + limit_seconds
        self._zero = limit_seconds == 0
        self._source = iter(iterable)
        self.timed_out = False

    def __next__(self):
        if not (self.timed_out or self._zero):
            item = next(self._source)
            if monotonic() <= self._deadline:
                return item
        self.timed_out = True
        raise StopIteration


class AbortThread(BaseException):
    """Signal cooperative cancellation on the next callback."""


class callback_iter(Iterator):
    """Iterate over (args, kwargs) while a worker executes func."""
    def __init__(self, func, callback_kwd='callback', wait_seconds=0.1):
        if wait_seconds < 0:
            raise ValueError('negative polling interval')
        self._func = func
        self._keyword = callback_kwd
        self._wait = wait_seconds
        self._messages = Queue()
        self._stop = Event()
        self._pool = None
        self._future = None
        self._stream = self._reader()

    def __enter__(self):
        self._pool = ThreadPoolExecutor(max_workers=1)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._stop.set()
        self._pool.shutdown(wait=True)
        self._stream.close()

    def __next__(self):
        return next(self._stream)

    def _callback(self, *args, **kwargs):
        if self._stop.is_set():
            raise AbortThread
        self._messages.put((args, kwargs))

    def _reader(self):
        if self._pool is None:
            raise RuntimeError('callback_iter requires a with block')
        self._future = self._pool.submit(self._func, **{self._keyword: self._callback})
        self._future.add_done_callback(lambda _: self._messages.put(_marker))
        while True:
            try:
                message = self._messages.get(timeout=self._wait)
            except Empty:
                continue
            if message is _marker:
                return
            yield message

    @property
    def done(self):
        return self._future is not None and self._future.done()

    @property
    def result(self):
        if self.done:
            return self._future.result()
        if self._stop.is_set():
            raise AbortThread
        raise RuntimeError('function has not finished')
