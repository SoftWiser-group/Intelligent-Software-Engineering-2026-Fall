"""Look ahead, replay items, and slice a stream."""
from collections import deque
from collections.abc import Iterator, Sequence
from itertools import islice, tee
from operator import index

from ._common import _marker, take


def spy(iterable, n=1):
    preview, replay = tee(iterable)
    return take(n, preview), replay


class peekable(Iterator):
    def __init__(self, iterable):
        self._source = iter(iterable)
        self._cache = deque()

    def __next__(self):
        return self._cache.popleft() if self._cache else next(self._source)

    def peek(self, default=_marker):
        if not self._cache:
            try:
                self._cache.append(next(self._source))
            except StopIteration:
                if default is _marker:
                    raise
                return default
        return self._cache[0]

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def prepend(self, *items):
        self._cache.extendleft(reversed(items))

    def __getitem__(self, key):
        if isinstance(key, slice):
            step = 1 if key.step is None else key.step
            if step == 0:
                raise ValueError('slice step cannot be zero')
            end = key.stop if step > 0 else None if key.start is None else key.start + 1
            if any(x is not None and x < 0 for x in (key.start, key.stop)):
                end = None
        else:
            key = index(key)
            end = None if key < 0 else key + 1
        missing = None if end is None else max(0, end - len(self._cache))
        self._cache.extend(islice(self._source, missing))
        if isinstance(key, slice):
            return list(self._cache)[key]
        return self._cache[key]


class SequenceView(Sequence):
    """Read-only live view over a sequence."""
    def __init__(self, target):
        if not isinstance(target, Sequence):
            raise TypeError('target must be a sequence')
        self._target = target

    def __len__(self):
        return len(self._target)

    def __getitem__(self, i):
        if isinstance(i, slice) and isinstance(self._target, deque):
            return list(self._target)[i]
        return self._target[i]

    def __repr__(self):
        return f'{type(self).__name__}({self._target!r})'


class seekable(Iterator):
    """Seek using indices relative to the oldest item retained in the cache."""
    def __init__(self, iterable, maxlen=None):
        self._source = iter(iterable)
        self._cache = [] if maxlen is None else deque(maxlen=maxlen)
        self._position = 0
        self._pending = _marker  # one preview slot even when maxlen is zero

    def __next__(self):
        if self._position < len(self._cache):
            value = self._cache[self._position]
            self._position += 1
        elif self._pending is not _marker:
            value, self._pending = self._pending, _marker
        else:
            value = next(self._source)
            self._cache.append(value)
            self._position = len(self._cache)
        return value

    def seek(self, index):
        self._position = max(0, min(index, len(self._cache)))
        for _ in islice(self, max(0, index - self._position)):
            pass

    def relative_seek(self, count):
        self.seek(self._position + count)

    def peek(self, default=_marker):
        try:
            value = next(self)
        except StopIteration:
            if default is _marker:
                raise
            return default
        if self._position:
            self._position -= 1
        else:
            self._pending = value
        return value

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def elements(self):
        return SequenceView(self._cache)


def _islice_helper(it, s):
    start, stop = s.start, s.stop
    step = 1 if s.step is None else s.step
    if not step:
        raise ValueError('slice step cannot be zero')
    if step > 0:
        if start is not None and start < 0:
            # Retain only the requested suffix and translate absolute stops.
            tail = deque(maxlen=-start)
            size = 0
            for size, value in enumerate(it, 1):
                tail.append(value)
            a, b, stride = s.indices(size)
            offset = size - len(tail)
            yield from islice(tail, a-offset, max(0, b-offset), stride)
        elif stop is None or stop >= 0:
            yield from islice(it, start, stop, step)
        else:
            source = islice(it, start or 0, None)
            lag = deque(islice(source, -stop))
            for i, value in enumerate(source):
                old = lag.popleft()
                lag.append(value)
                if i % step == 0:
                    yield old
    elif start is not None and start >= 0 and (stop is None or stop >= 0):
        lower = 0 if stop is None else stop + 1
        yield from list(islice(it, lower, start + 1))[::step]
    elif stop is not None and stop < 0:
        tail = deque(maxlen=-stop)
        size = 0
        for size, value in enumerate(it, 1):
            tail.append(value)
        offset = size - len(tail)
        data = list(tail)
        for i in range(*s.indices(size)):
            yield data[i - offset]
    else:
        yield from list(it)[s]


class islice_extended(Iterator):
    def __init__(self, iterable, *args):
        self._source = iter(iterable)
        if args:
            self._source = _islice_helper(self._source, slice(*args))

    def __next__(self):
        return next(self._source)

    def __getitem__(self, key):
        if not isinstance(key, slice):
            raise TypeError('expected a slice')
        return type(self)(_islice_helper(self, key))
