"""A list that recursively wraps mapping and list elements."""

from operator import index as as_index
from reprlib import recursive_repr

from ._paths import change_path, dot_paths, list_head, read_path
from ._serialization import _Serialization
from .box import Box, _convert_value, _new_container, _plain
from .converters import _from_csv, _split_options, _to_csv
from .exceptions import BoxError, BoxKeyError, BoxTypeError


class BoxList(list, _Serialization):
    """A list that boxes new elements and optionally exposes bracketed paths."""

    def __init__(self, iterable=(), *, box_class=None, **box_options):
        if "_box_options" in vars(self):
            self._guard_mutation()
        probe = Box(box_class=box_class, **box_options)
        if probe:
            unknown = ", ".join(map(str, probe))
            raise BoxTypeError(f"Unknown BoxList options: {unknown}")
        self._box_options = probe._options()
        list.__init__(self, (self._convert(value) for value in iterable))

    def _convert(self, value):
        return _convert_value(value, self._box_options)

    def _guard_mutation(self):
        if self._box_options["frozen_box"]:
            raise BoxError("BoxList is frozen")

    def _path_get(self, key, _ignore_default=False):
        if isinstance(key, str):
            if not self._box_options["box_dots"]:
                raise BoxTypeError("String indexes require box_dots=True")
            index, rest = list_head(key)
            value = list.__getitem__(self, index)
            return read_path(value, rest, _ignore_default) if rest else value
        if isinstance(key, tuple):
            if not key:
                raise BoxKeyError(key)
            node = self
            for component in key:
                node = node[component]
            return node
        value = list.__getitem__(self, key)
        return self._copy_with(value) if isinstance(key, slice) else value

    __getitem__ = _path_get

    def __setitem__(self, key, value):
        self._guard_mutation()
        if isinstance(key, tuple):
            if not key:
                raise BoxKeyError(key)
            target = self if len(key) == 1 else self[key[:-1]]
            target[key[-1]] = value
        elif isinstance(key, str):
            if not self._box_options["box_dots"]:
                raise BoxTypeError("String indexes require box_dots=True")
            index, rest = list_head(key)
            if index >= len(self) and self._box_options["default_box"]:
                additions = [self._convert({}) for _ in range(index - len(self))]
                if rest:
                    current = self._convert([] if rest.startswith("[") else {})
                    change_path(current, rest, value)
                else:
                    current = self._convert(value)
                list.extend(self, additions)
                list.append(self, current)
            elif rest:
                current = list.__getitem__(self, index)
                if (current is None and self._box_options["default_box"]
                        and self._box_options["default_box_none_transform"]):
                    current = self._convert([] if rest.startswith("[") else {})
                    change_path(current, rest, value)
                    list.__setitem__(self, index, current)
                else:
                    change_path(current, rest, value)
            else:
                list.__setitem__(self, index, self._convert(value))
        elif isinstance(key, slice):
            list.__setitem__(self, key, [self._convert(item) for item in value])
        else:
            list.__setitem__(self, as_index(key), self._convert(value))

    def __delitem__(self, key):
        self._guard_mutation()
        if isinstance(key, tuple):
            if not key:
                raise BoxKeyError(key)
            target = self if len(key) == 1 else self[key[:-1]]
            del target[key[-1]]
        elif isinstance(key, str):
            if not self._box_options["box_dots"]:
                raise BoxTypeError("String indexes require box_dots=True")
            index, rest = list_head(key)
            if rest:
                change_path(list.__getitem__(self, index), rest, None, delete=True)
            else:
                list.__delitem__(self, index)
        else:
            list.__delitem__(self, key)

    def append(self, value):
        self._guard_mutation()
        list.append(self, self._convert(value))

    def extend(self, values):
        self._guard_mutation()
        list.extend(self, [self._convert(value) for value in values])

    def insert(self, index, value):
        self._guard_mutation()
        list.insert(self, index, self._convert(value))

    def pop(self, index=-1):
        self._guard_mutation()
        return list.pop(self, index)

    def remove(self, value):
        self._guard_mutation()
        list.remove(self, value)

    def clear(self):
        self._guard_mutation()
        list.clear(self)

    def reverse(self):
        self._guard_mutation()
        list.reverse(self)

    def sort(self, *, key=None, reverse=False):
        self._guard_mutation()
        list.sort(self, key=key, reverse=reverse)

    def __iadd__(self, other):
        self.extend(other)
        return self

    def __imul__(self, count):
        self._guard_mutation()
        list.__imul__(self, count)
        return self

    def __add__(self, other):
        if not isinstance(other, list):
            return NotImplemented
        result = self.copy()
        list.extend(result, [self._convert(value) for value in other])
        return result

    def __radd__(self, other):
        if not isinstance(other, list):
            return NotImplemented
        return self._copy_with([self._convert(value) for value in other] + list(self))

    def __mul__(self, count):
        return self._copy_with(list.__mul__(self, count))

    __rmul__ = __mul__

    def _dotted_helper(self):
        return list(dot_paths(self))

    def to_list(self):
        """Return a list with native dictionaries and lists throughout."""
        return _plain(self, {})

    def to_csv(self, filename=None, encoding="utf-8", errors="strict", **csv_kwargs):
        """Write mapping elements as CSV rows with a header."""
        return _to_csv(self.to_list(), filename, encoding, errors, **csv_kwargs)

    @classmethod
    def from_csv(cls, csv_string=None, filename=None, encoding="utf-8", errors="strict",
                 **csv_kwargs):
        """Read each CSV row into a Box using the header as keys."""
        options, kwargs = _split_options(csv_kwargs)
        return cls(_from_csv(csv_string, filename, encoding, errors, **kwargs), **options)

    def copy(self):
        return self._copy_with(self)

    __copy__ = copy

    def _copy_with(self, iterable):
        result = _new_container(type(self), list)
        result.__setstate__((dict(vars(self), _box_options=self._box_options.copy()), iterable))
        return result

    def __reduce_ex__(self, protocol):
        return _new_container, (type(self), list), (vars(self).copy(), list(self))

    def __setstate__(self, state):
        attributes, values = state
        vars(self).update(attributes)
        list.extend(self, values)

    def __hash__(self):
        if not self._box_options["frozen_box"]:
            raise TypeError(f"unhashable type: {type(self).__name__!r}")
        return hash(tuple(self))

    @recursive_repr()
    def __repr__(self):
        return f"{type(self).__name__}({list.__repr__(self)})"

    __str__ = list.__repr__
