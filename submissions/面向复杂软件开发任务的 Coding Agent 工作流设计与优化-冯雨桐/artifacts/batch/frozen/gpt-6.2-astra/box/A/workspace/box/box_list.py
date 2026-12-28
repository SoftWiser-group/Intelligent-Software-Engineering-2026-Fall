"""List container that boxes values on every insertion path."""
from reprlib import recursive_repr

from ._common import Container, DEFAULTS, dotted_paths, options, path_parts, plain, traverse
from .box import Box
from .converters import Formats, _to_csv
from .exceptions import BoxTypeError


class BoxList(Container, Formats, list):
    def __init__(self, iterable=(), box_class=None, **config):
        unknown = config.keys() - DEFAULTS.keys()
        if unknown:
            raise BoxTypeError(f'Unknown BoxList options: {sorted(unknown)}')
        if hasattr(self, '_box_config'):
            self._check_mutable()
            list.clear(self)
        self._box_config = dict(DEFAULTS, **config)
        self._box_config['box_class'] = box_class or Box
        self._box_config['box_intact_types'] = tuple(self._box_config['box_intact_types'])
        if not isinstance(iterable, (list, tuple)):
            iterable = list(iterable)
        self._load(iterable, {id(iterable): self})

    def _load(self, iterable, memo):
        for index, value in enumerate(iterable):
            list.append(self, self._convert(value, index, memo))

    def _path(self, key):
        if isinstance(key, tuple):
            if not key:
                raise IndexError('Empty index path')
            return key
        if isinstance(key, str) and key.startswith('['):
            return self._parse_path(key)
        return None

    def _fill(self, index, next_key=None):
        if self._box_config['default_box'] and isinstance(index, int) and index >= len(self):
            self._check_mutable()
            while len(self) <= index:
                self.append([] if len(self) == index and isinstance(next_key, int) else {})

    def __getitem__(self, key):
        path = self._path(key)
        if path:
            return traverse(self, path)
        if isinstance(key, slice):
            return type(self)(list.__getitem__(self, key), **options(self._box_config))
        self._fill(key)
        return list.__getitem__(self, key)

    def __setitem__(self, key, value):
        self._check_mutable()
        path = self._path(key)
        if path:
            node = self
            for i, part in enumerate(path[:-1]):
                if isinstance(node, BoxList):
                    node._fill(part, path[i + 1])
                elif isinstance(node, Box) and node._box_config['default_box'] and part not in node:
                    node[part] = [] if isinstance(path[i+1], int) else {}
                node = node[part]
            node[path[-1]] = value
            return
        if isinstance(key, slice):
            value = [self._convert(v, i) for i, v in enumerate(value, key.indices(len(self))[0])]
        else:
            value = self._convert(value, key, {id(self): self})
            self._fill(key)
        list.__setitem__(self, key, value)

    def __delitem__(self, key):
        self._check_mutable()
        path = self._path(key)
        if path:
            del traverse(self, path[:-1])[path[-1]]
        else:
            list.__delitem__(self, key)

    def append(self, value):
        self._check_mutable()
        list.append(self, self._convert(value, len(self), {id(self): self}))

    def extend(self, iterable):
        self._check_mutable()
        for value in list(iterable) if iterable is self else iterable:
            self.append(value)

    def insert(self, index, value):
        self._check_mutable()
        list.insert(self, index, self._convert(value, index))

    def pop(self, index=-1):
        self._check_mutable()
        return list.pop(self, index)

    def remove(self, value):
        self._check_mutable()
        list.remove(self, value)

    def clear(self):
        self._check_mutable()
        list.clear(self)

    def reverse(self):
        self._check_mutable()
        list.reverse(self)

    def sort(self, *, key=None, reverse=False):
        self._check_mutable()
        list.sort(self, key=key, reverse=reverse)

    def __iadd__(self, other):
        self.extend(other)
        return self

    def __imul__(self, count):
        self._check_mutable()
        return list.__imul__(self, count)

    def __add__(self, other):
        return type(self)(list.__add__(self, other), **options(self._box_config))

    def __mul__(self, count):
        return type(self)(list.__mul__(self, count), **options(self._box_config))

    __rmul__ = __mul__

    def _dotted_helper(self, current=''):
        return list(dotted_paths(self, current))

    def to_list(self):
        return plain(self)

    def to_csv(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_csv(self, filename, encoding, errors, **kwargs)

    @classmethod
    def from_csv(cls, csv_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return cls._read_format('csv', csv_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    @recursive_repr()
    def __repr__(self):
        return f'{type(self).__name__}({list.__repr__(self)})'

    def __str__(self):
        return str(self.to_list())
