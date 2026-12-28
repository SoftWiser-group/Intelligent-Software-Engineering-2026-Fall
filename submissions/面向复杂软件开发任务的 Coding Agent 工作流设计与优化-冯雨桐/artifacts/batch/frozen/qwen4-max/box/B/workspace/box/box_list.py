"""Enhanced list class with automatic Box conversion and dotted access."""

import re
from keyword import iskeyword

from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxWarning, _exception_cause

NO_DEFAULT = object()

BOX_PARAMETERS = (
    "default_box",
    "default_box_attr",
    "default_box_none_transform",
    "default_box_create_on_get",
    "frozen_box",
    "camel_killer_box",
    "conversion_box",
    "modify_tuples_box",
    "box_safe_prefix",
    "box_duplicates",
    "box_intact_types",
    "box_recast",
    "box_dots",
    "box_class",
    "box_namespace",
)


def _default_box_config():
    return {
        "default_box": False,
        "default_box_attr": NO_DEFAULT,
        "default_box_none_transform": True,
        "default_box_create_on_get": True,
        "frozen_box": False,
        "camel_killer_box": False,
        "conversion_box": True,
        "modify_tuples_box": False,
        "box_safe_prefix": "x",
        "box_duplicates": "ignore",
        "box_intact_types": (),
        "box_recast": None,
        "box_dots": False,
        "box_class": None,
        "box_namespace": (),
    }


def _validate_config(config):
    if config["box_duplicates"] not in ("ignore", "warn", "error"):
        raise BoxError("box_duplicates must be one of 'ignore', 'warn' or 'error'")
    if not isinstance(config["box_namespace"], tuple):
        config["box_namespace"] = tuple(config["box_namespace"])
    if config["box_recast"] is None:
        config["box_recast"] = {}
    if config["box_intact_types"] is None:
        config["box_intact_types"] = ()


def _public_config(config):
    return {key: config[key] for key in BOX_PARAMETERS if key in config}


def _parse_dots(key):
    """Split a dotted path such as ``a.b[0].c`` into ['a', 'b', 0, 'c']."""
    tokens = []
    for part in key.split("."):
        if not part:
            continue
        match = re.match(r"^([^\[\]]*)((?:\[\d+\])*)$", part)
        if match is None:
            raise BoxKeyError(f"Invalid dotted path: {key}")
        name, indexes = match.groups()
        if name:
            tokens.append(name)
        for index in re.findall(r"\[(\d+)\]", indexes):
            tokens.append(int(index))
    return tokens


def _is_dotted(key):
    return isinstance(key, str) and ("." in key or "[" in key)


def _recursive_tuples(tuples, box_class, recreate_tuples=False, **kwargs):
    out = []
    for item in tuples:
        if isinstance(item, dict):
            out.append(box_class(item, **kwargs))
        elif isinstance(item, BoxList):
            out.append(item)
        elif isinstance(item, list):
            out.append(BoxList(item, box_class=box_class, **kwargs))
        elif isinstance(item, tuple) and recreate_tuples:
            out.append(_recursive_tuples(item, box_class, recreate_tuples=recreate_tuples, **kwargs))
        else:
            out.append(item)
    return tuple(out)


def _make_hashable(value):
    if isinstance(value, dict):
        return frozenset((k, _make_hashable(v)) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return tuple(_make_hashable(v) for v in value)
    if isinstance(value, set):
        return frozenset(value)
    try:
        hash(value)
    except TypeError:
        return repr(value)
    return value


class BoxList(list):
    """Drop-in replacement for ``list`` that converts contained dicts to Boxes."""

    def __new__(cls, iterable=None, box_class=None, **box_options):
        obj = super().__new__(cls)
        config = _default_box_config()
        config.update(box_options)
        config["box_class"] = box_class
        _validate_config(config)
        config["__created"] = False
        object.__setattr__(obj, "_box_config", config)
        return obj

    def __init__(self, iterable=None, box_class=None, **box_options):
        config = self._box_config
        for key, value in box_options.items():
            if key in BOX_PARAMETERS:
                config[key] = value
        if box_class is not None:
            config["box_class"] = box_class
        _validate_config(config)
        if iterable is not None:
            for item in iterable:
                list.append(self, self._convert(item))
        config["__created"] = True
        if config["frozen_box"]:
            config["__hash"] = hash(_make_hashable(list(self)))

    def __box_config(self):
        return self._box_config

    def _get_box_class(self):
        box_class = self._box_config["box_class"]
        if box_class is None:
            from box.box import Box

            box_class = Box
            self._box_config["box_class"] = Box
        return box_class

    def _convert(self, value):
        config = self._box_config
        intact = config["box_intact_types"]
        if intact and isinstance(value, tuple(intact)):
            return value
        box_class = self._get_box_class()
        options = _public_config(config)
        if isinstance(value, dict) and not isinstance(value, box_class):
            return box_class(value, **options)
        if isinstance(value, BoxList):
            return value
        if isinstance(value, list):
            return BoxList(value, **options)
        if isinstance(value, tuple):
            if config["modify_tuples_box"]:
                tuple_options = {k: v for k, v in options.items() if k != "box_class"}
                return _recursive_tuples(value, box_class, recreate_tuples=True, **tuple_options)
            return value
        return value

    def _check_frozen(self):
        if self._box_config["frozen_box"]:
            raise BoxError("BoxList is frozen on creation, cannot be modified")

    def _traverse(self, tokens, create=False):
        current = self
        for token in tokens:
            if isinstance(token, int):
                if not isinstance(current, list):
                    raise BoxKeyError(f"Cannot index non-list with [{token}]")
                if token >= len(current):
                    if create and self._box_config["default_box"]:
                        box_class = self._get_box_class()
                        options = _public_config(self._box_config)
                        while len(current) <= token:
                            list.append(current, box_class(**options))
                    else:
                        raise BoxKeyError(f"List index {token} out of range")
                current = list.__getitem__(current, token) if isinstance(current, BoxList) else current[token]
            else:
                if not isinstance(current, dict):
                    raise BoxKeyError(f"Cannot access key {token!r} on non-dict")
                if token not in current:
                    if create and self._box_config["default_box"]:
                        box_class = self._get_box_class()
                        current[token] = box_class(**_public_config(self._box_config))
                    else:
                        raise BoxKeyError(token)
                current = current[token]
        return current

    def __getitem__(self, item):
        if isinstance(item, tuple):
            result = self
            for token in item:
                result = result[token]
            return result
        if self._box_config["box_dots"] and _is_dotted(item):
            tokens = _parse_dots(item)
            try:
                return self._traverse(tokens)
            except (KeyError, IndexError) as err:
                raise BoxKeyError(f"{item}: {err}") from _exception_cause(err)
        try:
            value = list.__getitem__(self, item)
        except IndexError as err:
            raise BoxKeyError(str(err)) from _exception_cause(err)
        if isinstance(item, slice):
            return self.__class__(value, **_public_config(self._box_config))
        return value

    def __setitem__(self, key, value):
        self._check_frozen()
        if self._box_config["box_dots"] and _is_dotted(key):
            tokens = _parse_dots(key)
            if not tokens:
                raise BoxKeyError(f"Invalid dotted path: {key}")
            parent = self._traverse(tokens[:-1], create=True)
            parent[tokens[-1]] = value
            return
        if not isinstance(key, (int, slice)):
            raise BoxTypeError("BoxList indices must be integers, slices or dotted strings")
        list.__setitem__(self, key, self._convert(value))

    def __delitem__(self, key):
        self._check_frozen()
        if self._box_config["box_dots"] and _is_dotted(key):
            tokens = _parse_dots(key)
            parent = self._traverse(tokens[:-1])
            del parent[tokens[-1]]
            return
        list.__delitem__(self, key)

    def append(self, p_object):
        self._check_frozen()
        list.append(self, self._convert(p_object))

    def extend(self, iterable):
        self._check_frozen()
        for item in iterable:
            list.append(self, self._convert(item))

    def insert(self, index, p_object):
        self._check_frozen()
        list.insert(self, index, self._convert(p_object))

    def __add__(self, other):
        if not isinstance(other, (list, tuple)):
            raise BoxTypeError("BoxList can only be added to list-like objects")
        new = self.copy()
        new.extend(other)
        return new

    def __iadd__(self, other):
        self.extend(other)
        return self

    def pop(self, index=-1):
        self._check_frozen()
        return list.pop(self, index)

    def remove(self, value):
        self._check_frozen()
        list.remove(self, value)

    def clear(self):
        self._check_frozen()
        list.clear(self)

    def sort(self, **kwargs):
        self._check_frozen()
        list.sort(self, **kwargs)

    def reverse(self):
        self._check_frozen()
        list.reverse(self)

    def copy(self):
        return self.__class__(list(self), **_public_config(self._box_config))

    def __copy__(self):
        return self.copy()

    def __deepcopy__(self, memo=None):
        import copy as _copy

        out = self.__class__(**_public_config(self._box_config))
        for item in self:
            list.append(out, _copy.deepcopy(item, memo))
        return out

    def __hash__(self):
        if self._box_config["frozen_box"]:
            return self._box_config["__hash"]
        raise BoxTypeError("unhashable type: 'BoxList'")

    def __repr__(self):
        return f"{self.__class__.__name__}({self.to_list()})"

    def __str__(self):
        return str(self.to_list())

    def to_list(self):
        """Recursively convert back to native python lists and dicts."""
        out = []
        for item in self:
            if isinstance(item, BoxList):
                out.append(item.to_list())
            elif hasattr(item, "to_dict"):
                out.append(item.to_dict())
            elif isinstance(item, dict):
                out.append({k: _plain(v) for k, v in item.items()})
            elif isinstance(item, list):
                out.append(BoxList(item).to_list())
            elif isinstance(item, tuple):
                out.append(tuple(_plain(v) for v in item))
            else:
                out.append(item)
        return out

    def _dotted_helper(self):
        """All accessible dotted paths within this BoxList."""
        from box.box import _get_dot_paths

        return list(_get_dot_paths(self))

    def to_json(self, filename=None, encoding="utf-8", errors="strict", multiline=False, **json_kwargs):
        """Save as JSON string (optionally one item per line) or to a file."""
        from box.converters import _to_json

        return _to_json(
            self, filename=filename, encoding=encoding, errors=errors, multiline=multiline, **json_kwargs
        )

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        from box.converters import _from_json

        data = _from_json(json_string, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_yaml(self, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
        from box.converters import _to_yaml

        return _to_yaml(
            self,
            filename=filename,
            default_flow_style=default_flow_style,
            encoding=encoding,
            errors=errors,
            **yaml_kwargs,
        )

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        from box.converters import _from_yaml

        data = _from_yaml(yaml_string, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_toml(self, filename=None, key_name="toml", encoding="utf-8", errors="strict"):
        """TOML has no top-level lists, so the list is stored under key_name."""
        from box.converters import _to_toml

        return _to_toml({key_name: self.to_list()}, filename=filename, encoding=encoding, errors=errors)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, key_name="toml", encoding="utf-8", errors="strict", **kwargs):
        from box.converters import _from_toml

        data = _from_toml(toml_string, filename=filename, key_name=key_name, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_msgpack(self, filename=None, **msgpack_kwargs):
        from box.converters import _to_msgpack

        return _to_msgpack(self, filename=filename, **msgpack_kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, **kwargs):
        from box.converters import _from_msgpack

        data = _from_msgpack(msgpack_bytes, filename=filename)
        return cls(data, **kwargs)

    def to_csv(self, filename=None, encoding="utf-8", errors="strict", **csv_kwargs):
        from box.converters import _to_csv

        return _to_csv(self, filename=filename, encoding=encoding, errors=errors, **csv_kwargs)

    @classmethod
    def from_csv(cls, filename=None, csv_string=None, encoding="utf-8", errors="strict", **kwargs):
        from box.converters import _from_csv

        data = _from_csv(filename=filename, csv_string=csv_string, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def __reduce__(self):
        return (
            _reconstruct_box_list,
            (self.__class__, list(self), _public_config(self._box_config)),
        )


def _plain(value):
    if isinstance(value, BoxList):
        return value.to_list()
    elif hasattr(value, "to_dict"):
        return value.to_dict()
    elif isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [_plain(v) for v in value]
    elif isinstance(value, tuple):
        return tuple(_plain(v) for v in value)
    return value


def _reconstruct_box_list(cls, items, config):
    return cls(items, **config)
