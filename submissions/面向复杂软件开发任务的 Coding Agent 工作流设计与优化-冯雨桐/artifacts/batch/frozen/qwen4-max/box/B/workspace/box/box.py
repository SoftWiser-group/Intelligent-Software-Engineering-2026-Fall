"""Box: an enhanced python dictionary with dot notation access."""

import re
import warnings
from keyword import iskeyword

from box.box_list import (
    BOX_PARAMETERS,
    NO_DEFAULT,
    BoxList,
    _default_box_config,
    _is_dotted,
    _make_hashable,
    _parse_dots,
    _plain,
    _public_config,
    _recursive_tuples,
    _validate_config,
)
from box.converters import (
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
)
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning, _exception_cause

__all__ = ["Box", "NO_DEFAULT", "_camel_killer", "_get_dot_paths", "_recursive_tuples"]

_first_cap_re = re.compile(r"(.)([A-Z][a-z]+)")
_all_cap_re = re.compile(r"([a-z0-9])([A-Z])")


def _camel_killer(attr):
    """Convert CamelCase to snake_case."""
    attr = str(attr)
    step_one = _first_cap_re.sub(r"\1_\2", attr)
    step_two = _all_cap_re.sub(r"\1_\2", step_one)
    return step_two.lower().replace(" ", "_")


def _get_dot_paths(bx, current=""):
    """A generator of all the end node keys in a box in box_dots format"""

    def handle_dicts(sub_bx, paths=""):
        for key, value in sub_bx.items():
            yield f"{paths}.{key}" if paths else key
            if isinstance(value, dict):
                yield from handle_dicts(value, f"{paths}.{key}" if paths else key)
            elif isinstance(value, list):
                yield from handle_lists(value, f"{paths}.{key}" if paths else key)

    def handle_lists(bx_list, paths=""):
        for i, value in enumerate(bx_list):
            yield f"{paths}[{i}]"
            if isinstance(value, list):
                yield from handle_lists(value, f"{paths}[{i}]")
            if isinstance(value, dict):
                yield from handle_dicts(value, f"{paths}[{i}]")

    if isinstance(bx, list):
        yield from handle_lists(bx, current)
    else:
        yield from handle_dicts(bx, current)


class Box(dict):
    """Improved Python Dictionaries"""

    def __new__(
        cls,
        *args,
        default_box=False,
        default_box_attr=NO_DEFAULT,
        default_box_none_transform=True,
        default_box_create_on_get=True,
        frozen_box=False,
        camel_killer_box=False,
        conversion_box=True,
        modify_tuples_box=False,
        box_safe_prefix="x",
        box_duplicates="ignore",
        box_intact_types=(),
        box_recast=None,
        box_dots=False,
        box_class=None,
        box_namespace=(),
        **kwargs,
    ):
        obj = super().__new__(cls, *args, **kwargs)
        config = _default_box_config()
        config.update(
            default_box=default_box,
            default_box_attr=default_box_attr,
            default_box_none_transform=default_box_none_transform,
            default_box_create_on_get=default_box_create_on_get,
            frozen_box=frozen_box,
            camel_killer_box=camel_killer_box,
            conversion_box=conversion_box,
            modify_tuples_box=modify_tuples_box,
            box_safe_prefix=box_safe_prefix,
            box_duplicates=box_duplicates,
            box_intact_types=box_intact_types,
            box_recast=box_recast,
            box_dots=box_dots,
            box_class=box_class if box_class is not None else cls,
            box_namespace=box_namespace,
        )
        _validate_config(config)
        config["__created"] = False
        config["__safe_keys"] = {}
        object.__setattr__(obj, "_box_config", config)
        return obj

    def __init__(self, *args, **kwargs):
        config = self._box_config
        for key in BOX_PARAMETERS:
            if key in kwargs:
                config[key] = kwargs.pop(key)
        if config["box_class"] is None:
            config["box_class"] = self.__class__
        _validate_config(config)
        super().__init__(*args, **kwargs)
        for key in list(dict.keys(self)):
            value = dict.__getitem__(self, key)
            dict.__delitem__(self, key)
            self.__convert_and_store(key, value)
        config["__created"] = True
        if config["frozen_box"]:
            config["__hash"] = self.__calculate_hash()

    def __box_config(self):
        return self._box_config

    def __calculate_hash(self):
        return hash(frozenset((key, _make_hashable(value)) for key, value in dict.items(self)))

    def __recast(self, item, value):
        recast = self._box_config["box_recast"]
        if recast and item in recast:
            try:
                return recast[item](value)
            except (ValueError, TypeError) as err:
                raise BoxTypeError(f"Cannot convert {value!r} to {recast[item]} for key {item!r}") from _exception_cause(err)
        return value

    def __convert_and_store(self, item, value):
        config = self._box_config
        if config["camel_killer_box"] and isinstance(item, str):
            item = _camel_killer(item)
        value = self.__recast(item, value)
        box_class = config["box_class"] or self.__class__
        intact = config["box_intact_types"]
        if intact and isinstance(value, tuple(intact)):
            converted = value
        elif isinstance(value, dict) and not isinstance(value, box_class):
            converted = box_class(value, **_public_config(config))
        elif isinstance(value, BoxList):
            converted = value
        elif isinstance(value, list):
            converted = BoxList(value, **_public_config(config))
        elif isinstance(value, tuple):
            if config["modify_tuples_box"]:
                options = {k: v for k, v in _public_config(config).items() if k != "box_class"}
                converted = _recursive_tuples(value, box_class, recreate_tuples=True, **options)
            else:
                converted = value
        else:
            converted = value
        if config["conversion_box"]:
            self.__register_safe_key(item)
        dict.__setitem__(self, item, converted)

    def __register_safe_key(self, item):
        config = self._box_config
        safe_key = self._safe_attr(item)
        safe_keys = config["__safe_keys"]
        if safe_key in safe_keys and safe_keys[safe_key] != item:
            behavior = config["box_duplicates"]
            message = f"{item}: Duplicate conversion key {safe_key!r} (already used by {safe_keys[safe_key]!r})"
            if behavior == "error":
                raise BoxError(message)
            if behavior == "warn":
                warnings.warn(message, BoxWarning)
        safe_keys[safe_key] = item

    def _safe_attr(self, attr):
        """Convert a key into something that is accessible as an attribute"""
        if isinstance(attr, str):
            # By assuming most people are using string first we get substantial speed ups
            if attr.isidentifier() and not iskeyword(attr):
                return attr

        if isinstance(attr, tuple):
            attr = "_".join([str(x) for x in attr])

        attr = attr.decode("utf-8", "ignore") if isinstance(attr, bytes) else str(attr)
        if self.__box_config()["camel_killer_box"]:
            attr = _camel_killer(attr)

        if attr.isidentifier() and not iskeyword(attr):
            return attr

        if sum(1 for character in attr if character.isidentifier() and not iskeyword(character)) == 0:
            attr = f'{self.__box_config()["box_safe_prefix"]}{attr}'
            if attr.isidentifier() and not iskeyword(attr):
                return attr

        out = []
        last_safe = 0
        for i, character in enumerate(attr):
            if f"x{character}".isidentifier():
                last_safe = i
                out.append(character)
            elif not out:
                continue
            else:
                if last_safe == i - 1:
                    out.append("_")

        out = "".join(out)[: last_safe + 1]

        try:
            int(out[0])
        except (ValueError, IndexError):
            pass
        else:
            out = f'{self.__box_config()["box_safe_prefix"]}{out}'

        if iskeyword(out):
            out = f'{self.__box_config()["box_safe_prefix"]}{out}'

        return out

    def __getitem__(self, item, _ignore_default=False):
        config = object.__getattribute__(self, "_box_config")
        try:
            value = dict.__getitem__(self, item)
        except KeyError as err:
            if config["box_dots"] and _is_dotted(item):
                try:
                    return self.__get_dotted(item)
                except (KeyError, IndexError):
                    pass
            if config["default_box"] and not _ignore_default:
                return self.__get_default(item)
            raise BoxKeyError(str(item)) from _exception_cause(err)
        if value is None and config["default_box"] and config["default_box_none_transform"]:
            return self.__get_default(item)
        return value

    def __get_dotted(self, item):
        tokens = _parse_dots(item)
        current = self
        for token in tokens:
            if isinstance(token, int):
                if not isinstance(current, list):
                    raise BoxKeyError(f"Cannot index non-list with [{token}] in {item!r}")
                current = current[token]
            else:
                if not isinstance(current, dict):
                    raise BoxKeyError(f"Cannot access key {token!r} on non-dict in {item!r}")
                current = current[token]
        return current

    def __set_dotted(self, item, value):
        tokens = _parse_dots(item)
        if not tokens:
            raise BoxKeyError(f"Invalid dotted path: {item}")
        config = self._box_config
        box_class = config["box_class"] or self.__class__
        current = self
        for token in tokens[:-1]:
            if isinstance(token, int):
                if not isinstance(current, list):
                    raise BoxKeyError(f"Cannot index non-list with [{token}] in {item!r}")
                if token >= len(current):
                    if config["default_box"]:
                        while len(current) <= token:
                            current.append(box_class(**_public_config(config)))
                    else:
                        raise BoxKeyError(f"List index {token} out of range in {item!r}")
                current = current[token]
            else:
                if not isinstance(current, dict):
                    raise BoxKeyError(f"Cannot access key {token!r} on non-dict in {item!r}")
                if token not in current:
                    if config["default_box"]:
                        current[token] = box_class(**_public_config(config))
                    else:
                        raise BoxKeyError(f"{token}: Does not exist in {item!r}")
                current = current[token]
        current[tokens[-1]] = value

    def __get_default(self, item, attr=False):
        config = self._box_config
        if isinstance(item, str) and item.startswith("_") and item.endswith("_"):
            raise BoxKeyError(f"{item}: Does not exist and internal methods are never defaulted")
        default_value = config["default_box_attr"]
        box_class = config["box_class"] or self.__class__
        if default_value is NO_DEFAULT or default_value is box_class or default_value is self.__class__:
            value = box_class(**_public_config(config))
        elif isinstance(default_value, dict):
            value = box_class(default_value, **_public_config(config))
        elif isinstance(default_value, list):
            value = BoxList(default_value, **_public_config(config))
        elif isinstance(default_value, type) and issubclass(default_value, Box):
            value = default_value(**_public_config(config))
        elif callable(default_value):
            value = default_value()
        else:
            value = default_value
        if (
            config["default_box_create_on_get"]
            and isinstance(value, (Box, BoxList))
            and not config["frozen_box"]
        ):
            if config["conversion_box"]:
                self.__register_safe_key(item)
            dict.__setitem__(self, item, value)
        return value

    def __getattr__(self, item):
        try:
            try:
                value = self.__getitem__(item, _ignore_default=True)
            except KeyError:
                value = object.__getattribute__(self, item)
        except AttributeError as err:
            if item == "__getstate__":
                raise BoxKeyError(item) from _exception_cause(err)
            if item == "_box_config":
                raise BoxError("_box_config key must exist") from _exception_cause(err)
            if self._box_config["conversion_box"]:
                safe_key = self._safe_attr(item)
                if safe_key in self._box_config["__safe_keys"]:
                    return self.__getitem__(self._box_config["__safe_keys"][safe_key])
            if self._box_config["default_box"]:
                if item.startswith("_") and item.endswith("_"):
                    raise BoxKeyError(f"{item}: Does not exist and internal methods are never defaulted")
                return self.__get_default(item, attr=True)
            raise BoxKeyError(str(err)) from _exception_cause(err)
        return value

    def __setattr__(self, key, value):
        if key == "_box_config":
            object.__setattr__(self, key, value)
        elif key in self._box_config:
            raise BoxKeyError(f"{key}: Box configuration parameters cannot be modified as attributes")
        elif self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        else:
            self.__setitem__(key, value)

    def __setitem__(self, key, value):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        if self._box_config["camel_killer_box"] and isinstance(key, str):
            key = _camel_killer(key)
        if self._box_config["box_dots"] and _is_dotted(key):
            self.__set_dotted(key, value)
            return
        self.__convert_and_store(key, value)

    def __delitem__(self, key):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        if self._box_config["box_dots"] and _is_dotted(key):
            tokens = _parse_dots(key)
            current = self
            for token in tokens[:-1]:
                current = current[token]
            del current[tokens[-1]]
            return
        if self._box_config["camel_killer_box"] and isinstance(key, str):
            key = _camel_killer(key)
        dict.__delitem__(self, key)
        safe_keys = self._box_config["__safe_keys"]
        for safe_key, original in list(safe_keys.items()):
            if original == key:
                del safe_keys[safe_key]

    def __delattr__(self, item):
        try:
            del self[item]
        except KeyError as err:
            if self._box_config["conversion_box"]:
                safe_key = self._safe_attr(item)
                if safe_key in self._box_config["__safe_keys"]:
                    del self[self._box_config["__safe_keys"][safe_key]]
                    return
            raise BoxKeyError(str(err)) from _exception_cause(err)

    def __dir__(self):
        items = set(super().__dir__())
        items.update(str(key) for key in self.keys() if isinstance(key, str) and key.isidentifier())
        if self._box_config["conversion_box"]:
            items.update(self._box_config["__safe_keys"].keys())
        return sorted(items)

    def __hash__(self):
        if self._box_config["frozen_box"]:
            return self._box_config["__hash"]
        raise BoxTypeError("unhashable type: 'Box'")

    def __repr__(self):
        return f"{self.__class__.__name__}({self.to_dict()})"

    def __str__(self):
        return str(self.to_dict())

    def __iter__(self):
        return dict.__iter__(self)

    def get(self, key, default=NO_DEFAULT):
        try:
            return self[key]
        except KeyError:
            if default is not NO_DEFAULT:
                return default
            if self._box_config["default_box"]:
                return self.__get_default(key)
            return None

    def setdefault(self, key, default=None):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        if key not in self:
            self[key] = default
        return self[key]

    def update(self, *args, **kwargs):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        for other in args:
            if hasattr(other, "keys"):
                for key in other.keys():
                    self[key] = other[key]
            else:
                for key, value in other:
                    self[key] = value
        for key, value in kwargs.items():
            self[key] = value

    def pop(self, key, *args):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        if args:
            if len(args) != 1:
                raise BoxError('pop() takes only one optional argument "default"')
            try:
                return self.__pop(key)
            except KeyError:
                return args[0]
        try:
            return self.__pop(key)
        except KeyError as err:
            raise BoxKeyError(f"{key}: Does not exist") from _exception_cause(err)

    def __pop(self, key):
        if self._box_config["camel_killer_box"] and isinstance(key, str):
            key = _camel_killer(key)
        value = dict.pop(self, key)
        safe_keys = self._box_config["__safe_keys"]
        for safe_key, original in list(safe_keys.items()):
            if original == key:
                del safe_keys[safe_key]
        return value

    def popitem(self):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        try:
            key, value = dict.popitem(self)
        except KeyError as err:
            raise BoxKeyError("Box is empty") from _exception_cause(err)
        safe_keys = self._box_config["__safe_keys"]
        for safe_key, original in list(safe_keys.items()):
            if original == key:
                del safe_keys[safe_key]
        return key, value

    def clear(self):
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        dict.clear(self)
        self._box_config["__safe_keys"].clear()

    def copy(self):
        return self.__class__(dict(self), **_public_config(self._box_config))

    def __copy__(self):
        return self.copy()

    def __deepcopy__(self, memo=None):
        import copy as _copy

        out = self.__class__(**_public_config(self._box_config))
        for key, value in dict.items(self):
            dict.__setitem__(out, key, _copy.deepcopy(value, memo))
        out._box_config["__safe_keys"] = dict(self._box_config["__safe_keys"])
        return out

    def to_dict(self):
        """Recursively convert back to a native python dict."""
        return {key: _plain(value) for key, value in dict.items(self)}

    def merge_update(self, *args, box_merge_lists=None, **kwargs):
        """Deep merge other mappings into this Box.

        box_merge_lists: None (replace), 'extend' (concatenate) or 'unique'
        (concatenate only values not already present).
        """
        if self._box_config["frozen_box"]:
            raise BoxError("Box is frozen on creation, cannot be modified")
        if box_merge_lists not in (None, "extend", "unique"):
            raise BoxValueError("box_merge_lists must be None, 'extend' or 'unique'")
        others = list(args) + [kwargs]
        for other in others:
            if hasattr(other, "keys"):
                items = ((key, other[key]) for key in other.keys())
            else:
                items = other
            for key, value in items:
                if key in self and isinstance(self[key], dict) and isinstance(value, dict):
                    child = self[key]
                    if hasattr(child, "merge_update"):
                        child.merge_update(value, box_merge_lists=box_merge_lists)
                    else:
                        self[key] = {**child, **value}
                elif key in self and isinstance(self[key], list) and isinstance(value, list):
                    existing = self[key]
                    if box_merge_lists == "extend":
                        self[key] = list(existing) + list(value)
                    elif box_merge_lists == "unique":
                        merged = list(existing)
                        for item in value:
                            if item not in merged:
                                merged.append(item)
                        self[key] = merged
                    else:
                        self[key] = value
                else:
                    self[key] = value

    def __add__(self, other):
        if not isinstance(other, dict):
            raise BoxTypeError("Box can only be added to a dict or another Box")
        new_box = self.copy()
        new_box.merge_update(other)
        return new_box

    def __iadd__(self, other):
        if not isinstance(other, dict):
            raise BoxTypeError("Box can only be added to a dict or another Box")
        self.merge_update(other)
        return self

    def __sub__(self, other):
        if not isinstance(other, dict):
            raise BoxTypeError("Box can only be subtracted by a dict or another Box")
        new_box = self.copy()
        for key in other.keys():
            new_box.pop(key, None)
        return new_box

    def __isub__(self, other):
        if not isinstance(other, dict):
            raise BoxTypeError("Box can only be subtracted by a dict or another Box")
        for key in other.keys():
            self.pop(key, None)
        return self

    def __or__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new_box = self.copy()
        new_box.update(other)
        return new_box

    def __ior__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        self.update(other)
        return self

    def __eq__(self, other):
        return dict.__eq__(self, other)

    def __ne__(self, other):
        return dict.__ne__(self, other)

    def to_json(self, filename=None, encoding="utf-8", errors="strict", **json_kwargs):
        """Save as JSON string, or to a file atomically if filename given."""
        return _to_json(self, filename=filename, encoding=encoding, errors=errors, **json_kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        """Create a Box (or BoxList for top-level arrays) from JSON."""
        data = _from_json(json_string, filename=filename, encoding=encoding, errors=errors)
        if isinstance(data, list):
            return BoxList(data, box_class=cls, **kwargs)
        return cls(data, **kwargs)

    def to_yaml(self, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
        """Save as YAML string, or to a file atomically if filename given."""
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
        """Create a Box (or BoxList for top-level lists) from YAML."""
        data = _from_yaml(yaml_string, filename=filename, encoding=encoding, errors=errors)
        if isinstance(data, list):
            return BoxList(data, box_class=cls, **kwargs)
        return cls(data, **kwargs)

    def to_toml(self, filename=None, key_name="toml", encoding="utf-8", errors="strict"):
        """Save as TOML string, or to a file atomically if filename given."""
        return _to_toml(self, filename=filename, key_name=key_name, encoding=encoding, errors=errors)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        """Create a Box from TOML."""
        data = _from_toml(toml_string, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_msgpack(self, filename=None, **msgpack_kwargs):
        """Save as msgpack bytes, or to a file atomically if filename given."""
        return _to_msgpack(self, filename=filename, **msgpack_kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, **kwargs):
        """Create a Box (or BoxList for top-level arrays) from msgpack."""
        data = _from_msgpack(msgpack_bytes, filename=filename)
        if isinstance(data, list):
            return BoxList(data, box_class=cls, **kwargs)
        return cls(data, **kwargs)

    def __reduce__(self):
        return (
            _reconstruct_box,
            (self.__class__, dict(self), _public_config(self._box_config)),
        )


def _reconstruct_box(cls, items, config):
    return cls(items, **config)
