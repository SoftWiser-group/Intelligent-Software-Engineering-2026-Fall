"""List counterpart of Box, including mixed mapping/list paths."""

from operator import index

from ._core import check_mutable, convert, dot_paths, get_path, native, parse_path, set_path
from .box import Box
from .converters import FormatMixin, _to_csv, _to_toml, load_container
from .exceptions import BoxKeyError


class BoxList(FormatMixin, list):
    def to_csv(self, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return _to_csv(self, filename, encoding, errors, **kwargs)

    @classmethod
    def from_csv(cls, csv_string=None, filename=None, encoding='utf-8', errors='strict', **kwargs):
        return load_container(cls, 'csv', csv_string, filename, dict(kwargs, encoding=encoding, errors=errors))

    def to_toml(self, filename=None, encoding='utf-8', errors='strict', key_name='box_list', **kwargs):
        return _to_toml({key_name: self}, filename, encoding, errors, **kwargs)

    def __init__(self, iterable=(), box_class=None, **options):
        self._box_config = Box(box_class=box_class, **options)._box_config
        list.__init__(self, (self._convert(item) for item in iterable))

    def _convert(self, value):
        return convert(value, self._box_config)

    def _parts(self, key):
        if isinstance(key, tuple):
            if not key:
                raise IndexError('Empty BoxList path')
            return key
        if isinstance(key, str) and self._box_config['box_dots']:
            parts = parse_path(key)
            if not isinstance(parts[0], int):
                raise BoxKeyError(key)
            return parts
        return ()

    def __getitem__(self, key):
        parts = self._parts(key)
        if parts:
            return get_path(self, parts)
        result = list.__getitem__(self, key)
        if isinstance(key, slice):
            return type(self)(result, **self._box_config)
        return result

    def __setitem__(self, key, value):
        check_mutable(self)
        parts = self._parts(key)
        if parts:
            set_path(self, parts, value, self._box_config['default_box'])
        elif isinstance(key, slice):
            list.__setitem__(self, key, [self._convert(item) for item in value])
        else:
            pos = index(key)
            item = self._convert(value)
            if pos >= len(self) and self._box_config['default_box']:
                list.extend(self, (self._convert({}) for _ in range(pos - len(self))))
                list.append(self, item)
            else:
                list.__setitem__(self, pos, item)

    def __delitem__(self, key):
        check_mutable(self)
        parts = self._parts(key)
        if parts:
            del get_path(self, parts[:-1], strict=True)[parts[-1]]
        else:
            list.__delitem__(self, key)

    def _dotted_helper(self, current=''):
        return list(dot_paths(self, current))

    def to_list(self):
        return native(self)

    def append(self, item):
        check_mutable(self)
        list.append(self, self._convert(item))

    def extend(self, items):
        check_mutable(self)
        list.extend(self, [self._convert(item) for item in items])

    def insert(self, pos, item):
        check_mutable(self)
        list.insert(self, pos, self._convert(item))

    def clear(self):
        check_mutable(self)
        list.clear(self)

    def pop(self, pos=-1):
        check_mutable(self)
        return list.pop(self, pos)

    def remove(self, value):
        check_mutable(self)
        list.remove(self, value)

    def reverse(self):
        check_mutable(self)
        list.reverse(self)

    def sort(self, **kwargs):
        check_mutable(self)
        list.sort(self, **kwargs)

    def __iadd__(self, items):
        self.extend(items)
        return self

    def __imul__(self, count):
        check_mutable(self)
        return list.__imul__(self, count)

    def copy(self):
        return type(self)(self, **self._box_config)
