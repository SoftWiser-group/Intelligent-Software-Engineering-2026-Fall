#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Box: an enhanced python dictionary with dot-notation access, recursive
conversion of nested structures, default values, frozen (read only) mode,
camelCase killing, dotted-path access, deep merging and multi format
serialization.
"""

import copy as _copy
import re
import warnings
from keyword import iskeyword

from box import box_list, converters
from box.converters import BOX_PARAMETERS
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning, _exception_cause

NO_DEFAULT = object()

_first_cap_re = re.compile("(.)([A-Z][a-z]+)")
_all_cap_re = re.compile("([a-z0-9])([A-Z])")


def _camel_killer(attr):
    """Convert a camelCase (or PascalCase) name into snake_case."""
    attr = str(attr)
    s1 = _first_cap_re.sub(r"\1_\2", attr)
    s2 = _all_cap_re.sub(r"\1_\2", s1)
    return re.sub(" *_+", "_", s2).lower()


def _recursive_tuples(iterable, box_class, recreate_tuples=False, **kwargs):
    """Convert dictionaries inside lists/tuples into boxes, return a tuple."""
    out_list = []
    for item in iterable:
        if isinstance(item, dict):
            out_list.append(box_class(item, **kwargs))
        elif isinstance(item, list) or (recreate_tuples and isinstance(item, tuple)):
            out_list.append(_recursive_tuples(item, box_class, recreate_tuples, **kwargs))
        else:
            out_list.append(item)
    return tuple(out_list)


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

    yield from handle_dicts(bx, current)


def _parse_dot_path(path):
    """Split ``a.b[0].c`` into ``['a', 'b', 0, 'c']``."""
    tokens = []
    for match in re.finditer(r"\[(-?\d+)\]|([^.\[\]]+)", path):
        if match.group(1) is not None:
            tokens.append(int(match.group(1)))
        else:
            tokens.append(match.group(2))
    return tokens


class Box(dict):
    """
    Improved dictionaries, with dot notation access and much more.

    :param default_box: return a default value instead of raising on missing keys
    :param default_box_attr: the default value/factory used by ``default_box``
    :param default_box_none_transform: treat stored ``None`` values as missing
    :param default_box_create_on_get: store defaults when they are accessed
    :param frozen_box: make the Box (and children) read only and hashable
    :param camel_killer_box: convert camelCase keys to snake_case
    :param conversion_box: allow attribute access with safe converted key names
    :param modify_tuples_box: convert dictionaries inside tuples as well
    :param box_safe_prefix: prefix for attributes that are not valid identifiers
    :param box_duplicates: 'ignore', 'warn' or 'error' on duplicate safe keys
    :param box_intact_types: types that must never be converted
    :param box_recast: mapping of key -> callable to coerce values on storage
    :param box_dots: enable ``box["a.b[0].c"]`` style dotted path access
    :param box_class: class used to convert sub dictionaries (default: this class)
    :param box_namespace: tuple of keys to nest the incoming data under
    """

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
        obj = super().__new__(cls)
        obj._box_config = {
            "default_box": default_box,
            "default_box_attr": default_box_attr,
            "default_box_none_transform": default_box_none_transform,
            "default_box_create_on_get": default_box_create_on_get,
            "frozen_box": frozen_box,
            "camel_killer_box": camel_killer_box,
            "conversion_box": conversion_box,
            "modify_tuples_box": modify_tuples_box,
            "box_safe_prefix": box_safe_prefix,
            "box_duplicates": box_duplicates,
            "box_intact_types": tuple(box_intact_types) if box_intact_types else (),
            "box_recast": box_recast,
            "box_dots": box_dots,
            "box_class": box_class,
            "box_namespace": tuple(box_namespace) if box_namespace else (),
            "__created": False,
            "__safe_keys": {},
            "__box_heritage": None,
        }
        return obj

    def __init__(
        self,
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
        config = self._box_config
        if config["box_duplicates"] not in ("ignore", "warn", "error"):
            raise BoxError('box_duplicates must be "ignore", "warn" or "error"')
        if not isinstance(config["box_namespace"], tuple):
            raise BoxError("box_namespace must be a tuple of keys")
        if len(args) > 1:
            raise BoxError(f"Box can only take one positional argument, but got {len(args)}")
        super().__init__()
        data = args[0] if args else None
        if config["box_namespace"]:
            merged = dict(data) if data is not None else {}
            merged.update(kwargs)
            kwargs = {}
            for namespace in reversed(config["box_namespace"]):
                merged = {namespace: merged}
            data = merged
        if data is not None:
            if isinstance(data, dict):
                for key, value in data.items():
                    self.__setitem__(key, value)
            else:
                try:
                    pairs = list(data)
                except TypeError as err:
                    raise BoxTypeError(f"Cannot convert {type(data)} into a Box") from _exception_cause(err)
                try:
                    for key, value in pairs:
                        self.__setitem__(key, value)
                except (TypeError, ValueError) as err:
                    raise BoxValueError(f"Cannot convert {type(data)} into a Box") from _exception_cause(err)
        for key, value in kwargs.items():
            self.__setitem__(key, value)
        config["__created"] = True

    # -- internal helpers ------------------------------------------------------

    def __box_config(self):
        return self._box_config

    def __filtered_config(self):
        return {key: value for key, value in self._box_config.items() if key in BOX_PARAMETERS}

    def __child_config(self):
        """Config handed to child boxes: never re-apply the top level namespace."""
        kwargs = self.__filtered_config()
        kwargs["box_namespace"] = ()
        return kwargs

    def __box_class(self):
        return self._box_config["box_class"] or self.__class__

    def __recast(self, item, value):
        recast = self._box_config["box_recast"]
        if recast and item in recast:
            try:
                return recast[item](value)
            except ValueError as err:
                raise BoxValueError(f"Cannot convert {value!r} to {recast[item]}") from _exception_cause(err)
            except TypeError as err:
                raise BoxTypeError(f"Cannot convert {value!r} to {recast[item]}") from _exception_cause(err)
        return value

    def __convert(self, value, item=None):
        config = self._box_config
        value = self.__recast(item, value)
        if config["box_intact_types"] and isinstance(value, config["box_intact_types"]):
            return value
        box_class = self.__box_class()
        kwargs = self.__child_config()
        kwargs_nc = {k: v for k, v in kwargs.items() if k != "box_class"}
        if isinstance(value, Box):
            if not isinstance(value, box_class) or any(
                value._box_config.get(key) != kwargs.get(key) for key in BOX_PARAMETERS if key != "box_class"
            ):
                value = box_class(value.to_dict(), **kwargs)
            value._box_config["__box_heritage"] = (self, item)
            return value
        if isinstance(value, box_list.BoxList):
            if value._box_config["box_options"] != {k: v for k, v in kwargs.items() if k != "box_class"} or (
                value._box_config["box_class"] not in (None, box_class)
            ):
                value = box_list.BoxList(value.to_list(), box_class=box_class, **kwargs_nc)
            value._box_config["__box_heritage"] = (self, item)
            return value
        if isinstance(value, dict):
            value = box_class(value, **kwargs)
            value._box_config["__box_heritage"] = (self, item)
            return value
        if isinstance(value, list):
            if config["frozen_box"]:
                return _recursive_tuples(value, box_class, recreate_tuples=config["modify_tuples_box"], **kwargs_nc)
            value = box_list.BoxList(value, box_class=box_class, **kwargs_nc)
            value._box_config["__box_heritage"] = (self, item)
            return value
        if isinstance(value, tuple) and (config["modify_tuples_box"] or config["frozen_box"]):
            return _recursive_tuples(value, box_class, recreate_tuples=config["modify_tuples_box"], **kwargs_nc)
        return value

    def __convert_and_store(self, item, value):
        config = self._box_config
        if config["conversion_box"]:
            safe_key = self._safe_attr(item)
            if safe_key in config["__safe_keys"] and config["__safe_keys"][safe_key] != item:
                if config["box_duplicates"] == "warn":
                    warnings.warn(f"Duplicate conversion attribute created: {item}", BoxWarning)
                elif config["box_duplicates"] == "error":
                    raise BoxError(f"Duplicate conversion attribute created: {item}")
            config["__safe_keys"][safe_key] = item
        super().__setitem__(item, self.__convert(value, item))

    def __get_default(self, item, attr=False):
        config = self._box_config
        default_value = config["default_box_attr"]
        box_class = self.__box_class()
        kwargs = self.__child_config()
        kwargs_nc = {k: v for k, v in kwargs.items() if k != "box_class"}
        if default_value is NO_DEFAULT or default_value is box_class or default_value is self.__class__:
            value = box_class(**kwargs)
        elif isinstance(default_value, type) and issubclass(default_value, (Box, box_list.BoxList)):
            value = default_value(**kwargs)
        elif isinstance(default_value, dict):
            value = box_class(default_value, **kwargs)
        elif isinstance(default_value, list):
            value = box_list.BoxList(default_value, box_class=box_class, **kwargs_nc)
        elif callable(default_value):
            value = default_value()
        elif hasattr(default_value, "copy"):
            value = default_value.copy()
        else:
            value = default_value
        if isinstance(value, (Box, box_list.BoxList)):
            value._box_config["__box_heritage"] = (self, item)
        if config["default_box_create_on_get"] and not config["frozen_box"]:
            super().__setitem__(item, value)
            if config["conversion_box"]:
                config["__safe_keys"][self._safe_attr(item)] = item
        return value

    def _propagate_heritage(self):
        heritage = self._box_config.get("__box_heritage")
        if heritage:
            parent, key = heritage
            try:
                if not dict.__contains__(parent, key):
                    parent[key] = self
            except (BoxError, KeyError, TypeError):
                pass

    def __check_frozen(self):
        if self._box_config["frozen_box"] and self._box_config["__created"]:
            raise BoxError("Box is frozen, cannot modify")

    def __clean_safe_keys(self, item):
        safe_keys = self._box_config["__safe_keys"]
        for safe_key, key in list(safe_keys.items()):
            if key == item:
                del safe_keys[safe_key]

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

    # -- dotted path helpers ------------------------------------------------------

    def __dotted_get(self, item):
        tokens = _parse_dot_path(item)
        value = self
        for token in tokens:
            if isinstance(token, int):
                if isinstance(value, (list, tuple)):
                    value = value[token]
                elif isinstance(value, dict):
                    value = dict.__getitem__(value, token) if isinstance(value, Box) else value[token]
                else:
                    raise BoxKeyError(f"Cannot index {type(value)} with {token}")
            elif isinstance(value, dict):
                value = value[token]
            else:
                raise BoxKeyError(f"Cannot access {token!r} on {type(value)}")
        return value

    def __dotted_set(self, item, value):
        tokens = _parse_dot_path(item)
        current = self
        for token in tokens[:-1]:
            if isinstance(token, int) and isinstance(current, (list, box_list.BoxList)):
                current = current[token]
            elif isinstance(current, dict):
                if isinstance(current, Box):
                    if not dict.__contains__(current, token):
                        if current._box_config["default_box"]:
                            current[token] = current.__box_class()(**current.__child_config())
                        else:
                            raise BoxKeyError(f"Key {token!r} does not exist in path {item!r}")
                    current = dict.__getitem__(current, token) if not current._box_config["default_box"] else current[token]
                else:
                    if token not in current:
                        raise BoxKeyError(f"Key {token!r} does not exist in path {item!r}")
                    current = current[token]
            else:
                raise BoxKeyError(f"Cannot traverse {type(current)} in path {item!r}")
        current[tokens[-1]] = value

    def __dotted_del(self, item):
        tokens = _parse_dot_path(item)
        parent = self
        for token in tokens[:-1]:
            parent = parent[token]
        del parent[tokens[-1]]

    def __has_dots(self, item):
        return self._box_config["box_dots"] and isinstance(item, str) and ("." in item or "[" in item)

    # -- attribute access ------------------------------------------------------------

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
            return
        self.__check_frozen()
        if key.startswith("_") and key.endswith("_") and key not in self:
            object.__setattr__(self, key, value)
            return
        self.__setitem__(key, value)

    def __delattr__(self, item):
        self.__check_frozen()
        if item == "_box_config":
            raise BoxError("_box_config cannot be deleted")
        try:
            self.__delitem__(item)
        except KeyError as err:
            raise BoxKeyError(f"{item}: does not exist") from _exception_cause(err)

    # -- item access -------------------------------------------------------------------

    def __getitem__(self, item, _ignore_default=False):
        config = self._box_config
        try:
            value = super().__getitem__(item)
        except KeyError as err:
            if self.__has_dots(item):
                try:
                    return self.__dotted_get(item)
                except (KeyError, IndexError, TypeError):
                    pass
            if config["camel_killer_box"] and isinstance(item, str):
                try:
                    return super().__getitem__(_camel_killer(item))
                except KeyError:
                    pass
            if config["default_box"] and not _ignore_default:
                if isinstance(item, str) and item.startswith("_") and item.endswith("_"):
                    raise BoxKeyError(f"{item}: Does not exist and internal methods are never defaulted") from _exception_cause(err)
                return self.__get_default(item)
            raise BoxKeyError(item) from _exception_cause(err)
        except TypeError as err:
            if isinstance(item, slice):
                raise BoxTypeError("Box does not support slicing") from _exception_cause(err)
            raise
        if value is None and config["default_box"] and config["default_box_none_transform"]:
            return self.__get_default(item)
        return value

    def __setitem__(self, key, value):
        self.__check_frozen()
        config = self._box_config
        if config["camel_killer_box"] and isinstance(key, str):
            key = _camel_killer(key)
        if self.__has_dots(key):
            self.__dotted_set(key, value)
            self._propagate_heritage()
            return
        self.__convert_and_store(key, value)
        self._propagate_heritage()

    def __delitem__(self, key):
        self.__check_frozen()
        if self.__has_dots(key):
            self.__dotted_del(key)
            return
        try:
            super().__delitem__(key)
        except KeyError as err:
            if self._box_config["camel_killer_box"] and isinstance(key, str):
                try:
                    key = _camel_killer(key)
                    super().__delitem__(key)
                except KeyError:
                    raise BoxKeyError(key) from _exception_cause(err)
            else:
                raise BoxKeyError(key) from _exception_cause(err)
        self.__clean_safe_keys(key)

    def __contains__(self, item):
        if self.__has_dots(item):
            try:
                self.__dotted_get(item)
                return True
            except (KeyError, IndexError, TypeError):
                return False
        if super().__contains__(item):
            return True
        if self._box_config["camel_killer_box"] and isinstance(item, str):
            return super().__contains__(_camel_killer(item))
        return False

    def get(self, key, default=None):
        try:
            return self.__getitem__(key)
        except (KeyError, BoxKeyError):
            return default

    def setdefault(self, key, default=None):
        if key in self:
            return self.__getitem__(key)
        self.__check_frozen()
        self.__setitem__(key, default)
        return self.__getitem__(key)

    def pop(self, key, *args):
        self.__check_frozen()
        if args:
            if len(args) > 1:
                raise BoxTypeError("pop expected at most 2 arguments")
            default = args[0]
        else:
            default = NO_DEFAULT
        try:
            if self.__has_dots(key):
                value = self.__dotted_get(key)
                self.__dotted_del(key)
                return value
            value = super().pop(key)
            self.__clean_safe_keys(key)
            return value
        except (KeyError, IndexError, TypeError) as err:
            if default is not NO_DEFAULT:
                return default
            raise BoxKeyError(key) from _exception_cause(err)

    def popitem(self):
        self.__check_frozen()
        try:
            key, value = super().popitem()
        except KeyError as err:
            raise BoxKeyError("popitem(): Box is empty") from _exception_cause(err)
        self.__clean_safe_keys(key)
        return key, value

    def clear(self):
        self.__check_frozen()
        super().clear()
        self._box_config["__safe_keys"].clear()

    def update(self, *args, **kwargs):
        self.__check_frozen()
        if len(args) > 1:
            raise BoxTypeError(f"update expected at most 1 argument, got {len(args)}")
        if args:
            other = args[0]
            items = other.items() if isinstance(other, dict) else other
            for key, value in items:
                self.__setitem__(key, value)
        for key, value in kwargs.items():
            self.__setitem__(key, value)

    def merge_update(self, *args, box_merge_lists=None, **kwargs):
        """
        Deep merge dictionaries (and optionally lists) into this Box.

        :param box_merge_lists: None (replace), 'extend' or 'unique'
        """
        self.__check_frozen()
        if box_merge_lists not in (None, "extend", "unique"):
            raise BoxError('box_merge_lists must be None, "extend" or "unique"')
        others = list(args)
        if kwargs:
            others.append(kwargs)
        for other in others:
            if not isinstance(other, dict):
                raise BoxTypeError(f"Cannot merge {type(other)} into a Box")
            for key, value in other.items():
                existing = dict.get(self, key, NO_DEFAULT)
                if isinstance(value, dict) and isinstance(existing, dict):
                    if isinstance(existing, Box):
                        existing.merge_update(value, box_merge_lists=box_merge_lists)
                    else:
                        merged = self.__box_class()(existing, **self.__child_config())
                        merged.merge_update(value, box_merge_lists=box_merge_lists)
                        self.__setitem__(key, merged)
                elif isinstance(value, list) and isinstance(existing, list) and box_merge_lists:
                    combined = list(existing) + list(value)
                    if box_merge_lists == "unique":
                        seen = []
                        for item in combined:
                            if item not in seen:
                                seen.append(item)
                        combined = seen
                    self.__setitem__(key, combined)
                else:
                    self.__setitem__(key, value)

    # -- conversion / copying ---------------------------------------------------------

    def to_dict(self):
        """Recursively turn the Box and sub Boxes back into native dictionaries."""
        out_dict = dict(self)
        for key, value in out_dict.items():
            if isinstance(value, Box):
                out_dict[key] = value.to_dict()
            elif isinstance(value, box_list.BoxList):
                out_dict[key] = value.to_list()
        return out_dict

    def copy(self):
        return _copy.copy(self)

    def __copy__(self):
        return self.__class__(dict(self), **self.__child_config())

    def __deepcopy__(self, memo=None):
        if memo is None:
            memo = {}
        out = self.__class__(**self.__child_config())
        memo[id(self)] = out
        for key, value in self.items():
            dict.__setitem__(out, _copy.deepcopy(key, memo), _copy.deepcopy(value, memo))
        out._box_config["__safe_keys"] = dict(self._box_config["__safe_keys"])
        return out

    def __reduce__(self):
        return self.__class__, (), self.__getstate__()

    def __getstate__(self):
        config = dict(self._box_config)
        config["__box_heritage"] = None
        return {"config": config, "items": dict(self)}

    def __setstate__(self, state):
        object.__setattr__(self, "_box_config", state["config"])
        for key, value in state["items"].items():
            dict.__setitem__(self, key, value)

    # -- operators ---------------------------------------------------------------------

    def __add__(self, other):
        if not isinstance(other, (Box, dict)):
            raise BoxTypeError("Box can only merge with a dict or Box")
        new_box = self.copy()
        new_box.merge_update(other)
        return new_box

    def __radd__(self, other):
        if not isinstance(other, (Box, dict)):
            raise BoxTypeError("Box can only merge with a dict or Box")
        new_box = self.__class__(other, **self.__child_config())
        new_box.merge_update(self)
        return new_box

    def __iadd__(self, other):
        if not isinstance(other, (Box, dict)):
            raise BoxTypeError("Box can only merge with a dict or Box")
        self.merge_update(other)
        return self

    def __sub__(self, other):
        if not isinstance(other, (Box, dict)):
            raise BoxTypeError("Box can only subtract a dict or Box")
        new_box = self.copy()
        for key in other:
            if key in new_box:
                del new_box[key]
        return new_box

    def __or__(self, other):
        if not isinstance(other, (Box, dict)):
            raise BoxTypeError("Box can only be OR'ed with a dict or Box")
        new_box = self.copy()
        new_box.update(other)
        return new_box

    def __ror__(self, other):
        if not isinstance(other, (Box, dict)):
            raise BoxTypeError("Box can only be OR'ed with a dict or Box")
        new_box = self.__class__(other, **self.__child_config())
        new_box.update(self)
        return new_box

    def __ior__(self, other):
        self.update(other)
        return self

    def __hash__(self):
        if self._box_config["frozen_box"]:
            hashing = 98765
            hashing ^= hash(tuple(self.items()))
            return hashing
        raise BoxTypeError("unhashable type: 'Box'")

    def __dir__(self):
        items = set(super().__dir__())
        items.update(str(key) for key in self.keys() if isinstance(key, str))
        if self._box_config["conversion_box"]:
            items.update(self._box_config["__safe_keys"].keys())
        if self._box_config["box_dots"]:
            items.update(str(path) for path in _get_dot_paths(self))
        return sorted(items)

    def __repr__(self):
        return f"{self.__class__.__name__}({dict.__repr__(self)})"

    def __str__(self):
        return dict.__repr__(self)

    # -- serialization -----------------------------------------------------------------

    def to_json(self, filename=None, encoding="utf-8", errors="strict", **json_kwargs):
        """Return a JSON string, or save to *filename* (returns None)."""
        return converters._to_json(self, filename, encoding, errors, **json_kwargs)

    @classmethod
    def from_json(cls, json_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        """Create a Box from a JSON string or file; kwargs configure the Box."""
        data = converters._from_json(json_string, filename, encoding, errors)
        return cls(data, **kwargs)

    def to_yaml(self, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
        return converters._to_yaml(self, filename, default_flow_style, encoding, errors, **yaml_kwargs)

    @classmethod
    def from_yaml(cls, yaml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        data = converters._from_yaml(yaml_string, filename, encoding, errors)
        return cls(data, **kwargs)

    def to_toml(self, filename=None, encoding="utf-8", errors="strict", **kwargs):
        return converters._to_toml(self, filename, encoding, errors, **kwargs)

    @classmethod
    def from_toml(cls, toml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        data = converters._from_toml(toml_string, filename, encoding, errors)
        return cls(data, **kwargs)

    def to_msgpack(self, filename=None, encoding="utf-8", errors="strict", **msgpack_kwargs):
        return converters._to_msgpack(self, filename, encoding, errors, **msgpack_kwargs)

    @classmethod
    def from_msgpack(cls, msgpack_bytes=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
        data = converters._from_msgpack(msgpack_bytes, filename, encoding, errors)
        return cls(data, **kwargs)