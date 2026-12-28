"""BoxList: an enhanced list that recursively boxes nested mappings."""

import copy
import csv

from box.box import Box, _parse_box_dots, _to_plain
from box.converters import (
    BOX_PARAMETERS,
    _from_csv,
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
    _to_csv,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
)
from box.exceptions import BoxError, BoxKeyError


class BoxList(list):
    """A list that converts dictionaries to Box objects on insertion."""

    def __new__(cls, iterable=None, **kwargs):
        obj = super().__new__(cls)
        object.__setattr__(obj, "_box_config", cls._make_config(kwargs))
        return obj

    @staticmethod
    def _make_config(kwargs):
        box_class = kwargs.get("box_class") or Box
        return {
            "default_box": kwargs.get("default_box", False),
            "default_box_attr": kwargs.get("default_box_attr", kwargs.get("box_class", Box)),
            "default_box_none_transform": kwargs.get("default_box_none_transform", True),
            "default_box_create_on_get": kwargs.get("default_box_create_on_get", True),
            "frozen_box": kwargs.get("frozen_box", False),
            "camel_killer_box": kwargs.get("camel_killer_box", False),
            "conversion_box": kwargs.get("conversion_box", True),
            "modify_tuples_box": kwargs.get("modify_tuples_box", False),
            "box_safe_prefix": kwargs.get("box_safe_prefix", "x"),
            "box_duplicates": kwargs.get("box_duplicates", "ignore"),
            "box_intact_types": tuple(kwargs.get("box_intact_types", ()) or ()),
            "box_recast": kwargs.get("box_recast", None),
            "box_dots": kwargs.get("box_dots", False),
            "box_class": box_class,
            "box_namespace": tuple(kwargs.get("box_namespace", ()) or ()),
        }

    def __init__(self, iterable=None, box_class=None, frozen_box=False, **kwargs):
        box_class = box_class or kwargs.pop("box_class", None) or Box
        requested_frozen = frozen_box or kwargs.pop("frozen_box", False)
        config = self._make_config(dict(kwargs, box_class=box_class, frozen_box=False))
        config["frozen_box"] = False
        config["box_class"] = box_class
        object.__setattr__(self, "_box_config", config)
        super().__init__()
        if iterable:
            self.extend(iterable)
        config["frozen_box"] = requested_frozen

    def _box_config_get(self):
        return object.__getattribute__(self, "_box_config")

    def _box_kwargs(self):
        cfg = self._box_config_get()
        return {
            "default_box": cfg["default_box"],
            "default_box_attr": cfg["default_box_attr"],
            "default_box_none_transform": cfg["default_box_none_transform"],
            "default_box_create_on_get": cfg["default_box_create_on_get"],
            "frozen_box": False,
            "camel_killer_box": cfg["camel_killer_box"],
            "conversion_box": cfg["conversion_box"],
            "modify_tuples_box": cfg["modify_tuples_box"],
            "box_safe_prefix": cfg["box_safe_prefix"],
            "box_duplicates": cfg["box_duplicates"],
            "box_intact_types": cfg["box_intact_types"],
            "box_recast": cfg["box_recast"],
            "box_dots": cfg["box_dots"],
            "box_class": cfg["box_class"],
        }

    def _convert(self, item):
        cfg = self._box_config_get()
        intact = cfg["box_intact_types"]
        if intact and isinstance(item, intact):
            return item
        if isinstance(item, BoxList):
            return item
        if isinstance(item, cfg["box_class"]):
            return item
        if isinstance(item, dict):
            return cfg["box_class"](item, **self._box_kwargs())
        if isinstance(item, list):
            return self.__class__(item, **self._box_kwargs())
        if isinstance(item, tuple) and cfg["modify_tuples_box"]:
            return tuple(self._convert(x) for x in item)
        return item

    def _check_frozen(self):
        if self._box_config_get()["frozen_box"]:
            raise BoxError("BoxList is frozen")

    def append(self, item):
        self._check_frozen()
        super().append(self._convert(item))

    def extend(self, iterable):
        self._check_frozen()
        for item in iterable:
            super().append(self._convert(item))

    def insert(self, index, item):
        self._check_frozen()
        super().insert(index, self._convert(item))

    def __setitem__(self, key, value):
        self._check_frozen()
        if isinstance(key, str):
            self._dotted_set(key, value)
            return
        if isinstance(key, tuple):
            self._tuple_set(key, value)
            return
        if isinstance(key, slice):
            super().__setitem__(key, [self._convert(v) for v in value])
            return
        super().__setitem__(key, self._convert(value))

    def __getitem__(self, item):
        if isinstance(item, str):
            return self._dotted_get(item)
        if isinstance(item, tuple):
            return self._tuple_get(item)
        value = super().__getitem__(item)
        return value

    def __delitem__(self, key):
        self._check_frozen()
        if isinstance(key, str):
            parts = _parse_box_dots(key if key.startswith("[") else key)
            if len(parts) == 1 and isinstance(parts[0], int):
                super().__delitem__(parts[0])
                return
            current = self
            for part in parts[:-1]:
                current = current[part]
            del current[parts[-1]]
            return
        super().__delitem__(key)

    def _tuple_get(self, key):
        current = self
        for part in key:
            if isinstance(current, (Box, dict)) and not isinstance(part, (int, slice)):
                current = current[part]
            else:
                current = current[part]
        return current

    def _tuple_set(self, key, value):
        current = self
        for part in key[:-1]:
            current = current[part]
        current[key[-1]] = value

    def _dotted_get(self, item):
        lookup = item
        if lookup.startswith("["):
            parts = _parse_box_dots_list(lookup)
        else:
            parts = _parse_box_dots(lookup)
        current = self
        for part in parts:
            if isinstance(current, Box):
                current = Box.__getitem__(current, part)
            else:
                current = current[part]
        return current

    def _dotted_set(self, item, value):
        lookup = item
        parts = _parse_box_dots_list(lookup) if lookup.startswith("[") or lookup[:1].isdigit() else _parse_box_dots(lookup)
        if lookup.startswith("["):
            parts = _parse_box_dots_list(lookup)
        current = self
        for index, part in enumerate(parts[:-1]):
            try:
                current = current[part]
            except (IndexError, KeyError):
                if self._box_config_get()["default_box"] and isinstance(part, int):
                    while len(self if current is self else current) <= part:
                        (current if isinstance(current, list) else self).append(self._empty_for(parts[index + 1]))
                    current = current[part]
                else:
                    raise
        last = parts[-1]
        converted = self._convert(value) if not isinstance(last, int) else self._convert(value)
        if isinstance(last, int) and isinstance(current, list) and self._box_config_get()["default_box"]:
            while len(current) <= last:
                current.append(None)
        current[last] = converted

    def _empty_for(self, next_part):
        if isinstance(next_part, int):
            return self.__class__(**self._box_kwargs())
        return self._box_config_get()["box_class"](**self._box_kwargs())

    def _dotted_helper(self, current=None, paths=""):
        """Generate dotted paths for every reachable node."""
        if current is None:
            current = self
            paths = ""
        results = []
        if isinstance(current, (list, BoxList)):
            for i, value in enumerate(current):
                here = f"{paths}[{i}]"
                results.append(here)
                results.extend(self._dotted_helper(value, here))
        elif isinstance(current, dict):
            for key, value in current.items():
                here = f"{paths}.{key}" if paths else str(key)
                results.append(here)
                if isinstance(value, (dict, list)):
                    results.extend(self._dotted_helper(value, here))
        return results

    def to_list(self):
        out = []
        for item in self:
            if isinstance(item, BoxList):
                out.append(item.to_list())
            elif isinstance(item, Box):
                out.append(item.to_dict())
            elif isinstance(item, list):
                out.append(_to_plain(item))
            elif isinstance(item, dict):
                out.append(_to_plain(item))
            else:
                out.append(item)
        return out

    def __copy__(self):
        return self.__class__(self.to_list(), **self._box_kwargs(), frozen_box=self._box_config_get()["frozen_box"])

    def __deepcopy__(self, memo):
        copied = self.__class__(copy.deepcopy(self.to_list(), memo), **self._box_kwargs(), frozen_box=self._box_config_get()["frozen_box"])
        memo[id(self)] = copied
        return copied

    def copy(self):
        return self.__copy__()

    def __repr__(self):
        return f"{self.__class__.__name__}({list.__repr__(self)})"

    def __add__(self, other):
        if not isinstance(other, list):
            return NotImplemented
        return self.__class__(list(self) + list(other), **self._box_kwargs())

    def __iadd__(self, other):
        self._check_frozen()
        self.extend(other)
        return self

    def __radd__(self, other):
        if not isinstance(other, list):
            return NotImplemented
        return self.__class__(list(other) + list(self), **self._box_kwargs())

    def pop(self, index=-1):
        self._check_frozen()
        return super().pop(index)

    def remove(self, value):
        self._check_frozen()
        super().remove(value)

    def clear(self):
        self._check_frozen()
        super().clear()

    def reverse(self):
        self._check_frozen()
        super().reverse()

    def sort(self, *args, **kwargs):
        self._check_frozen()
        super().sort(*args, **kwargs)

    def to_json(self, filename=None, encoding="utf-8", errors="strict", multiline=False, **json_kwargs):
        return _to_json(self.to_list(), filename=filename, encoding=encoding, errors=errors, multiline=multiline, **json_kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding="utf-8", errors="strict", multiline=False, **kwargs):
        data = _from_json(json_string=json_string, filename=filename, encoding=encoding, errors=errors, multiline=multiline)
        return cls(data, **_list_box_kwargs(kwargs))

    def to_yaml(self, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
        return _to_yaml(
            self.to_list(),
            filename=filename,
            default_flow_style=default_flow_style,
            encoding=encoding,
            errors=errors,
            **yaml_kwargs,
        )

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        data = _from_yaml(yaml_string=yaml_string, filename=filename, encoding=encoding, errors=errors)
        if isinstance(data, dict):
            # A YAML file may wrap the list; if it is a dict, try common keys.
            for key in ("data", "items", "list"):
                if key in data and isinstance(data[key], list):
                    data = data[key]
                    break
        return cls(data, **_list_box_kwargs(kwargs))

    def to_toml(self, filename=None, key_name="box_list", encoding="utf-8", errors="strict", **toml_kwargs):
        payload = {key_name: self.to_list()}
        return _to_toml(payload, filename=filename, encoding=encoding, errors=errors, **toml_kwargs)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, key_name="box_list", encoding="utf-8", errors="strict", **kwargs):
        data = _from_toml(toml_string=toml_string, filename=filename, encoding=encoding, errors=errors)
        if isinstance(data, dict):
            if key_name not in data:
                raise BoxError(f"TOML data does not contain key {key_name!r}")
            data = data[key_name]
        return cls(data, **_list_box_kwargs(kwargs))

    def to_msgpack(self, filename=None, **kwargs):
        return _to_msgpack(self.to_list(), filename=filename, **kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, **kwargs):
        data = _from_msgpack(msgpack_bytes=msgpack_bytes, filename=filename)
        return cls(data, **_list_box_kwargs(kwargs))

    def to_csv(self, filename=None, encoding="utf-8", errors="strict", **csv_kwargs):
        rows = []
        for item in self.to_list():
            if isinstance(item, dict):
                rows.append(item)
            else:
                rows.append({"value": item})
        return _to_csv(rows, filename=filename, encoding=encoding, errors=errors, **csv_kwargs)

    @classmethod
    def from_csv(cls, csv_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        csv_kwargs = {}
        data = _from_csv(csv_string=csv_string, filename=filename, encoding=encoding, errors=errors, **csv_kwargs)
        return cls(data, **_list_box_kwargs(kwargs))


def _list_box_kwargs(kwargs):
    allowed = set(BOX_PARAMETERS) | {"box_class", "frozen_box"}
    return {key: value for key, value in kwargs.items() if key in allowed}


def _parse_box_dots_list(key):
    """Parse strings like ``[0].key[1].sub`` into parts."""
    parts = []
    buf = []
    i = 0
    while i < len(key):
        char = key[i]
        if char == "[":
            if buf:
                parts.append("".join(buf))
                buf = []
            end = key.find("]", i)
            if end == -1:
                raise BoxKeyError(key)
            index_text = key[i + 1 : end].strip().strip("'\"")
            try:
                parts.append(int(index_text))
            except ValueError:
                parts.append(index_text)
            i = end + 1
            continue
        if char == ".":
            if buf:
                parts.append("".join(buf))
                buf = []
            i += 1
            continue
        buf.append(char)
        i += 1
    if buf:
        parts.append("".join(buf))
    return parts
