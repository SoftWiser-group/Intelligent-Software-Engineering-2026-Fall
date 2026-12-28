"""List container with recursive conversion and optional dotted indexing."""

from ._common import BOX_DEFAULTS, convert, dot_paths, options, parse_path, path_get, path_parent, plain
from .converters import FormatMixin, _from_csv, _to_csv
from .exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError


def _new_list(cls):
    return list.__new__(cls)


class BoxList(FormatMixin, list):
    """A list that converts dictionaries and lists as they are added."""

    _format_root = list

    def __init__(self, iterable=(), **kwargs):
        from .box import Box

        unknown = set(kwargs).difference(BOX_DEFAULTS)
        if unknown:
            raise BoxTypeError(f'Unexpected BoxList options: {", ".join(sorted(unknown))}')
        config = {**BOX_DEFAULTS, 'box_dots': True, **kwargs}
        config['box_class'] = config['box_class'] or Box
        if not isinstance(config['box_class'], type) or not issubclass(config['box_class'], Box):
            raise BoxTypeError('box_class must be a Box subclass')
        if config['box_duplicates'] not in ('ignore', 'warn', 'error'):
            raise BoxValueError('box_duplicates must be ignore, warn, or error')
        namespace = config['box_namespace']
        config['box_namespace'] = (namespace,) if isinstance(namespace, str) else tuple(namespace)
        intact = config['box_intact_types']
        config['box_intact_types'] = (intact,) if isinstance(intact, type) else tuple(intact)
        if hasattr(self, '_box_config'):
            self._check_mutable()
        self._initialize(iterable, config, {})

    def _initialize(self, iterable, config, memo):
        self._box_config = config
        memo[id(iterable)] = (iterable, self)
        values = [self._convert(value, index, memo) for index, value in enumerate(iterable)]
        list.__init__(self, values)

    def _check_mutable(self):
        if self._box_config['frozen_box']:
            raise BoxError('BoxList is frozen')

    def _convert(self, value, index=None, memo=None):
        return convert(value, self._box_config, self._box_config['box_class'], index, memo)

    def _as_path(self, key):
        return isinstance(key, tuple) or (isinstance(key, str) and self._box_config['box_dots'])

    def __getitem__(self, key):
        if self._as_path(key):
            try:
                return path_get(self, parse_path(key))
            except (KeyError, IndexError, TypeError) as exc:
                raise BoxKeyError(key) from exc
        value = list.__getitem__(self, key)
        return self._with_values(value) if isinstance(key, slice) else value

    def _assign_index(self, index, value, *, extend=False):
        self._check_mutable()
        if extend and index >= len(self):
            padding = [self._convert({}, i) for i in range(len(self), index)]
            padding.append(self._convert(value, index))
            list.extend(self, padding)
        else:
            list.__setitem__(self, index, self._convert(value, index))

    def __setitem__(self, key, value):
        self._check_mutable()
        if self._as_path(key):
            from .box import Box

            create = self._box_config['default_box']
            try:
                parent, last = path_parent(self, parse_path(key), create=create)
                if isinstance(parent, BoxList) and isinstance(last, int):
                    parent._assign_index(last, value, extend=create)
                elif isinstance(parent, Box):
                    parent._check_mutable()
                    parent._store(parent._normalize(last), value)
                else:
                    parent[last] = value
            except (KeyError, IndexError, TypeError) as exc:
                if isinstance(exc, BoxError) and not isinstance(exc, BoxKeyError):
                    raise
                raise BoxKeyError(key) from exc
        elif isinstance(key, slice):
            start, _, step = key.indices(len(self))
            list.__setitem__(self, key, [self._convert(item, start + step * i) for i, item in enumerate(value)])
        else:
            list.__setitem__(self, key, self._convert(value, key))

    def __delitem__(self, key):
        self._check_mutable()
        if self._as_path(key):
            try:
                parent, last = path_parent(self, parse_path(key))
                if parent is self:
                    list.__delitem__(self, last)
                else:
                    del parent[last]
            except (KeyError, IndexError, TypeError) as exc:
                raise BoxKeyError(key) from exc
        else:
            list.__delitem__(self, key)

    def append(self, value):
        self._check_mutable()
        list.append(self, self._convert(value, len(self)))

    def extend(self, iterable):
        self._check_mutable()
        list.extend(self, [self._convert(value, index) for index, value in enumerate(iterable, len(self))])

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

    def _with_values(self, values):
        result = _new_list(type(self))
        result.__setstate__((options(self._box_config), values))
        return result

    def copy(self):
        return self._with_values(list(self))

    __copy__ = copy

    def __add__(self, other):
        if not isinstance(other, list):
            return NotImplemented
        incoming = [self._convert(value, index) for index, value in enumerate(other, len(self))]
        return self._with_values(list(self) + incoming)

    def __radd__(self, other):
        if not isinstance(other, list):
            return NotImplemented
        return self._with_values([self._convert(value, index) for index, value in enumerate(other)] + list(self))

    def __iadd__(self, other):
        self.extend(other)
        return self

    def __mul__(self, count):
        return self._with_values(list.__mul__(self, count))

    __rmul__ = __mul__

    def __imul__(self, count):
        self._check_mutable()
        return list.__imul__(self, count)

    def __repr__(self):
        return f'{type(self).__name__}({list.__repr__(self)})'

    def __str__(self):
        return list.__repr__(self)

    def __getstate__(self):
        return options(self._box_config), list(self)

    def __setstate__(self, state):
        self._box_config, values = state
        list.__init__(self, values)

    def __reduce_ex__(self, protocol):
        return _new_list, (type(self),), self.__getstate__()

    def __hash__(self):
        if not self._box_config['frozen_box']:
            raise BoxTypeError('unhashable type: mutable BoxList')
        return hash(tuple(self))

    def _dotted_helper(self, current=''):
        return list(dot_paths(self, current))

    def to_list(self):
        """Export recursively to a plain list."""
        return plain(self)

    def _format_data(self):
        return self.to_list()

    def to_csv(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_csv(self.to_list(), filename, encoding, errors, **kwargs)

    @classmethod
    def from_csv(cls, csv_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return cls._from_format(_from_csv, csv_string, filename, dict(kwargs, encoding=encoding, errors=errors))
