"""Preview and replay one-shot iterators."""

from collections import deque
from collections.abc import Iterator, Sequence
from itertools import islice, tee
from operator import index

from ._common import _marker
from .recipes import take


class peekable(Iterator):
    """An iterator with non-consuming peek, indexing, and ordered prepend."""

    def __init__(self, iterable):
        self._source = iter(iterable)
        self._cache = deque()

    def __next__(self):
        if self._cache:
            return self._cache.popleft()
        return next(self._source)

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
            step = 1 if key.step is None else index(key.step)
            if step == 0:
                raise ValueError('slice step cannot be zero')
            bound = key.stop if step > 0 else key.start
            if bound is None or any(i is not None and i < 0 for i in (key.start, key.stop)):
                self._cache.extend(self._source)
            else:
                self._fill(index(bound) + (step < 0))
            return list(self._cache)[key]
        position = index(key)
        if position < 0:
            self._cache.extend(self._source)
        else:
            self._fill(position + 1)
        return self._cache[position]

    def _fill(self, length):
        self._cache.extend(islice(self._source, max(0, length - len(self._cache))))


def spy(iterable, n=1):
    """Return (preview list, replay iterator) with independent cursors."""
    preview, replay = tee(iterable)
    return take(n, preview), replay


class SequenceView(Sequence):
    """Read-only, live view of a sequence."""

    def __init__(self, target):
        if not isinstance(target, Sequence):
            raise TypeError('target must be a sequence')
        self._target = target

    def __len__(self):
        return len(self._target)

    def __getitem__(self, key):
        if isinstance(key, slice) and isinstance(self._target, deque):
            return list(self._target)[key]
        return self._target[key]

    def __iter__(self):
        return iter(self._target)

    def __repr__(self):
        return f'{type(self).__name__}({self._target!r})'


class seekable(Iterator):
    """Cache items for replay. Index zero denotes the oldest retained item."""

    def __init__(self, iterable, maxlen=None):
        self._source = peekable(iterable)
        self._cache = [] if maxlen is None else deque(maxlen=maxlen)
        self._position = 0
        self._maxlen = maxlen

    def __next__(self):
        if self._position < len(self._cache):
            item = self._cache[self._position]
            self._position += 1
            return item
        item = next(self._source)
        self._cache.append(item)
        self._position = len(self._cache)
        return item

    def seek(self, index):
        """Move to a cache-relative index, advancing the source as needed."""
        if index < 0:
            raise ValueError('seek index must be nonnegative')
        self._position = min(index, len(self._cache))
        for _ in islice(self, index - self._position):
            pass

    def relative_seek(self, count):
        self.seek(max(0, self._position + count))

    def peek(self, default=_marker):
        if self._maxlen == 0:
            return self._source.peek(default)
        try:
            item = next(self)
        except StopIteration:
            if default is _marker:
                raise
            return default
        self._position -= 1
        return item

    def __bool__(self):
        try:
            self.peek()
        except StopIteration:
            return False
        return True

    def elements(self):
        return SequenceView(self._cache)
