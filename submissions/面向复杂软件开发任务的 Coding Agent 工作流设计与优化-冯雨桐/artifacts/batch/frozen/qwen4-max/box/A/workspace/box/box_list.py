#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
BoxList: a list drop-in replacement that recursively converts dictionaries
into Box objects (and sub lists into BoxLists), with optional dotted-path
access, frozen mode and multi format serialization.
"""

import copy as _copy
import csv
import re

from box import converters
from box.converters import BOX_PARAMETERS
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, _exception_cause


def _resolve_box_class(box_class):
    if box_class is None:
        from box.box import Box

        return Box
    return box_class


def _parse_dot_path(path):
    """Split ``a.b[0].c`` into ``['a', 'b', 0, 'c']``."""
    tokens = []
    for match in re.finditer(r"\[(-?\d+)\]|([^.\[\]]+)", path):
        if match.group(1) is not None:
            tokens.append(int(match.group(1)))
        else:
            tokens.append(match.group(2))
    return tokens


class BoxList(list):
    """
    A list that automatically converts dictionaries to ``box_class`` objects.

    :param iterable: iterable to prepopulate the list with
    :param box_class: the Box class used to convert dictionaries (default Box)
    :param box_options: keyword options passed down to every created Box
    """

    def __init__(self, iterable=None, box_class=None, **box_options):
        self._box_config = {
            "box_class": box_class,
            "box_options": {key: value for key, value in box_options.items() if key in BOX_PARAMETERS},
            "__created": False,
            "__box_heritage": None,
        }
        if iterable is not None:
            for item in iterable:
                list.append(self, self._convert(item))
        self._box_config["__created"] = True

    # -- configuration helpers ------------------------------------------------

    @property
    def _frozen(self):
        return bool(self._box_config["box_options"].get("frozen_box"))

    @property
    def _box_dots(self):
        return bool(self._box_config["box_options"].get("box_dots"))

    @property
    def _default_box(self):
        return bool(self._box_config["box_options"].get("default_box"))

    def _check_frozen(self):
        if self._frozen and self._box_config["__created"]:
            raise BoxError("BoxList is frozen, cannot modify")

    def _propagate_heritage(self):
        heritage = self._box_config.get("__box_heritage")
        if heritage:
            parent, key = heritage
            try:
                if isinstance(parent, dict):
                    if not dict.__contains__(parent, key):
                        parent[key] = self
                elif isinstance(parent, list) and isinstance(key, int) and key >= len(parent):
                    parent[key] = self
            except (BoxError, KeyError, IndexError, TypeError):
                pass

    def _convert(self, value):
        options = self._box_config["box_options"]
        box_class = _resolve_box_class(self._box_config["box_class"])
        intact = options.get("box_intact_types") or ()
        if intact and isinstance(value, tuple(intact)):
            return value
        if isinstance(value, BoxList):
            return value
        if isinstance(value, dict):
            from box.box import Box

            if isinstance(value, Box) and isinstance(value, box_class):
                return value
            return box_class(value, **options)
        if isinstance(value, list):
            return BoxList(value, box_class=self._box_config["box_class"], **options)
        if isinstance(value, tuple) and (self._frozen or options.get("modify_tuples_box")):
            from box.box import _recursive_tuples

            return _recursive_tuples(value, box_class, recreate_tuples=bool(options.get("modify_tuples_box")), **options)
        return value

    # -- item access ------------------------------------------------------------

    def __getitem__(self, item):
        if isinstance(item, str) and self._box_dots:
            return self._dotted_get(item)
        if isinstance(item, tuple):
            value = self
            for part in item:
                value = value[part]
            return value
        if isinstance(item, slice):
            return BoxList(
                list.__getitem__(self, item),
                box_class=self._box_config["box_class"],
                **self._box_config["box_options"],
            )
        return list.__getitem__(self, item)

    def _dotted_get(self, path):
        tokens = _parse_dot_path(path)
        if not tokens or not isinstance(tokens[0], int):
            raise BoxKeyError(f"Invalid BoxList path: {path}")
        value = self
        for token in tokens:
            try:
                if isinstance(token, int):
                    value = list.__getitem__(value, token) if isinstance(value, BoxList) else value[token]
                elif isinstance(value, dict):
                    value = value[token]
                else:
                    raise BoxKeyError(f"Cannot access {token!r} on {type(value)}")
            except (KeyError, IndexError, TypeError) as err:
                raise BoxKeyError(f"Invalid path: {path}") from _exception_cause(err)
        return value

    def __setitem__(self, key, value):
        self._check_frozen()
        if isinstance(key, str) and self._box_dots:
            self._dotted_set(key, value)
            self._propagate_heritage()
            return
        if isinstance(key, int) and key >= len(self) and self._default_box:
            box_class = _resolve_box_class(self._box_config["box_class"])
            while len(self) <= key:
                list.append(self, box_class(**self._box_config["box_options"]))
        list.__setitem__(self, key, self._convert(value))
        self._propagate_heritage()

    def _dotted_set(self, path, value):
        tokens = _parse_dot_path(path)
        if not tokens or not isinstance(tokens[0], int):
            raise BoxKeyError(f"Invalid BoxList path: {path}")
        current = self
        for token in tokens[:-1]:
            if isinstance(token, int):
                if isinstance(current, (list, BoxList)) and token >= len(current) and self._default_box:
                    box_class = _resolve_box_class(self._box_config["box_class"])
                    while len(current) <= token:
                        list.append(current, box_class(**self._box_config["box_options"]))
                current = current[token]
            elif isinstance(current, dict):
                if token not in current and self._default_box:
                    box_class = _resolve_box_class(self._box_config["box_class"])
                    current[token] = box_class(**self._box_config["box_options"])
                current = current[token]
            else:
                raise BoxKeyError(f"Invalid path: {path}")
        current[tokens[-1]] = value

    def __delitem__(self, key):
        self._check_frozen()
        if isinstance(key, str) and self._box_dots:
            tokens = _parse_dot_path(key)
            parent = self._dotted_get_path_parent(tokens)
            del parent[tokens[-1]]
            return
        list.__delitem__(self, key)

    def _dotted_get_path_parent(self, tokens):
        value = self
        for token in tokens[:-1]:
            value = value[token] if not isinstance(token, int) or not isinstance(value, BoxList) else list.__getitem__(value, token)
        return value

    def __contains__(self, item):
        if isinstance(item, str) and self._box_dots:
            try:
                self._dotted_get(item)
                return True
            except (BoxKeyError, KeyError, IndexError, TypeError):
                return False
        return list.__contains__(self, item)

    # -- modification methods ------------------------------------------------------

    def append(self, p_object):
        self._check_frozen()
        list.append(self, self._convert(p_object))
        self._propagate_heritage()

    def extend(self, iterable):
        self._check_frozen()
        for item in iterable:
            list.append(self, self._convert(item))
        self._propagate_heritage()

    def insert(self, index, p_object):
        self._check_frozen()
        list.insert(self, index, self._convert(p_object))
        self._propagate_heritage()

    def pop(self, index=-1):
        self._check_frozen()
        return list.pop(self, index)

    def remove(self, value):
        self._check_frozen()
        list.remove(self, value)

    def clear(self):
        self._check_frozen()
        list.clear(self)

    def reverse(self):
        self._check_frozen()
        list.reverse(self)

    def sort(self, key=None, reverse=False):
        self._check_frozen()
        if key is not None:
            list.sort(self, key=key, reverse=reverse)
        else:
            list.sort(self, reverse=reverse)

    def __iadd__(self, other):
        self.extend(other)
        return self

    def __add__(self, other):
        if not isinstance(other, (list, BoxList)):
            raise BoxTypeError("Can only add a list or BoxList to a BoxList")
        new_list = self.copy()
        new_list.extend(other)
        return new_list

    def __radd__(self, other):
        if not isinstance(other, (list, BoxList)):
            raise BoxTypeError("Can only add a list or BoxList to a BoxList")
        new_list = BoxList(other, box_class=self._box_config["box_class"], **self._box_config["box_options"])
        new_list.extend(self)
        return new_list

    def __mul__(self, n):
        new_list = BoxList(box_class=self._box_config["box_class"], **self._box_config["box_options"])
        for _ in range(n):
            list.extend(new_list, self)
        return new_list

    __rmul__ = __mul__

    def __imul__(self, n):
        self._check_frozen()
        list.__imul__(self, n)
        return self

    # -- conversion helpers ---------------------------------------------------------

    def _dotted_helper(self):
        """All accessible dotted paths inside this BoxList."""
        from box.box import Box, _get_dot_paths

        paths = []
        for index, item in enumerate(self):
            paths.append(f"[{index}]")
            if isinstance(item, (Box, dict)):
                paths.extend(f"[{index}].{path}" for path in _get_dot_paths(item))
            elif isinstance(item, (list, BoxList)):
                sub = item if isinstance(item, BoxList) else BoxList(item)
                paths.extend(f"[{index}]{path}" for path in sub._dotted_helper())
        return paths

    def to_list(self):
        """Recursively convert back into a native python list."""
        from box.box import Box

        new_list = []
        for item in self:
            if isinstance(item, BoxList):
                new_list.append(item.to_list())
            elif isinstance(item, Box):
                new_list.append(item.to_dict())
            else:
                new_list.append(item)
        return new_list

    def copy(self):
        return _copy.copy(self)

    def __copy__(self):
        new_list = BoxList(box_class=self._box_config["box_class"], **self._box_config["box_options"])
        for item in self:
            list.append(new_list, item)
        return new_list

    def __deepcopy__(self, memo=None):
        if memo is None:
            memo = {}
        new_list = BoxList(box_class=self._box_config["box_class"], **self._box_config["box_options"])
        memo[id(self)] = new_list
        for item in self:
            list.append(new_list, _copy.deepcopy(item, memo))
        new_list._box_config["box_options"] = _copy.deepcopy(self._box_config["box_options"], memo)
        return new_list

    # -- serialization ----------------------------------------------------------------

    def to_json(self, filename=None, encoding="utf-8", errors="strict", multiline=False, **json_kwargs):
        return converters._to_json(self, filename, encoding, errors, multiline=multiline, **json_kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        data = converters._from_json(json_string, filename, encoding, errors)
        return cls(data, **kwargs)

    def to_yaml(self, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
        return converters._to_yaml(self, filename, default_flow_style, encoding, errors, **yaml_kwargs)

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        return cls(converters._from_yaml(yaml_string, filename, encoding, errors), **kwargs)

    def to_toml(self, filename=None, encoding="utf-8", errors="strict", key_name="tlist", **kwargs):
        return converters._to_toml({key_name: self.to_list()}, filename, encoding, errors, **kwargs)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, encoding="utf-8", errors="strict", key_name="tlist", **kwargs):
        data = converters._from_toml(toml_string, filename, encoding, errors)
        if key_name not in data:
            raise BoxError(f"Key name {key_name} not found in TOML data")
        return cls(data[key_name], **kwargs)

    def to_msgpack(self, filename=None, encoding="utf-8", errors="strict", **msgpack_kwargs):
        return converters._to_msgpack(self, filename, encoding, errors, **msgpack_kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        return cls(converters._from_msgpack(msgpack_bytes, filename, encoding, errors), **kwargs)

    def to_csv(self, filename, encoding="utf-8", errors="strict", **csv_kwargs):
        """Save the list of dictionaries as a CSV file (header from keys)."""
        rows = self.to_list()
        fieldnames = []
        for row in rows:
            if not isinstance(row, dict):
                raise BoxError("to_csv only supports lists of dictionaries")
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
        filename = converters._exists(filename)
        with open(filename, "w", encoding=encoding, errors=errors, newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, **csv_kwargs)
            writer.writeheader()
            writer.writerows(rows)

    @classmethod
    def from_csv(cls, filename=None, csv_string=None, encoding="utf-8", errors="strict", **kwargs):
        box_kwargs = {key: kwargs.pop(key) for key in list(kwargs) if key in BOX_PARAMETERS}
        if filename:
            with open(filename, "r", encoding=encoding, errors=errors, newline="") as handle:
                rows = list(csv.DictReader(handle, **kwargs))
        elif csv_string is not None:
            import io

            rows = list(csv.DictReader(io.StringIO(csv_string), **kwargs))
        else:
            raise BoxError("No CSV filename or string provided")
        return cls(rows, **box_kwargs)

    # -- protocol methods -----------------------------------------------------------

    def __repr__(self):
        return f"{self.__class__.__name__}({list.__repr__(self)})"

    def __str__(self):
        return list.__repr__(self)

    def __hash__(self):
        if self._frozen:
            return hash(tuple(self))
        raise BoxTypeError("unhashable type: 'BoxList'")

    def __reduce__(self):
        return self.__class__, (), self.__getstate__()

    def __getstate__(self):
        config = dict(self._box_config)
        config["__box_heritage"] = None
        return {"config": config, "items": list(self)}

    def __setstate__(self, state):
        self._box_config = state["config"]
        for item in state["items"]:
            list.append(self, item)

    def __dir__(self):
        return sorted(set(list(super().__dir__()) + [str(x) for x in self._dotted_helper() if self._box_dots]))