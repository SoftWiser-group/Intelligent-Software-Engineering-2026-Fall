"""Box: an enhanced dictionary with attribute-style access."""

import copy
import re
import string
import warnings
from keyword import iskeyword

from box.converters import (
    BOX_PARAMETERS,
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
)
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError, BoxWarning

__all__ = ["Box", "NO_DEFAULT", "_get_dot_paths", "_camel_killer", "_recursive_tuples"]

_CAMEL_RE = re.compile(r"(?<!^)(?=[A-Z])")
_protected_keys = set(dir(dict) + ["to_dict", "to_json", "to_yaml", "to_toml", "to_msgpack", "merge_update", "copy", "update"])


class _NoDefault:
    def __repr__(self):
        return "NO_DEFAULT"

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __bool__(self):
        return False


NO_DEFAULT = _NoDefault()


def _exception_cause(err):
    return err


def _camel_killer(attr):
    """Convert camelCase / PascalCase identifiers to snake_case.

    Existing underscores are preserved. A run of capitals is kept together
    so that ``HTTPResponse`` becomes ``http_response`` and ``CamelCase``
    becomes ``camel_case``.
    """
    if not isinstance(attr, str):
        attr = str(attr)
    # Insert underscores between a lower/digit and an upper, and between
    # an acronym and a following Capitalized word (HTTPResponse -> HTTP_Response).
    attr = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", attr)
    attr = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", attr)
    return attr.lower()


def _recursive_tuples(iterable, box_class, recreate_tuples=False, **kwargs):
    """Recursively convert mappings found inside tuples."""
    kwargs.pop("box_class", None)
    out = []
    for item in iterable:
        if isinstance(item, dict):
            out.append(box_class(item, **kwargs))
        elif isinstance(item, list):
            out.append([_recursive_conversion(i, box_class, **kwargs) for i in item])
        elif isinstance(item, tuple):
            converted = _recursive_tuples(item, box_class, recreate_tuples=recreate_tuples, **kwargs)
            out.append(tuple(converted))
        else:
            out.append(item)
    return tuple(out)


def _recursive_conversion(obj, box_class, **kwargs):
    if isinstance(obj, box_class):
        return obj
    if isinstance(obj, dict):
        return box_class(obj, **kwargs)
    if isinstance(obj, list):
        return [_recursive_conversion(item, box_class, **kwargs) for item in obj]
    if isinstance(obj, tuple) and kwargs.get("modify_tuples_box"):
        return _recursive_tuples(obj, box_class, recreate_tuples=True, **kwargs)
    return obj


def _get_dot_paths(bx, current=""):
    """A generator of all the end node keys in a box in box_dots format."""

    def handle_dicts(sub_bx, paths=""):
        items = dict.items(sub_bx) if isinstance(sub_bx, dict) else sub_bx.items()
        for key, value in items:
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


def _parse_box_dots(key):
    """Split a dotted/indexed key into a list of lookup parts.

    ``a.b[0].c`` -> ['a', 'b', 0, 'c']
    """
    if not isinstance(key, str):
        return [key]
    parts = []
    buf = []
    i = 0
    length = len(key)
    while i < length:
        char = key[i]
        if char == ".":
            if buf:
                parts.append("".join(buf))
                buf = []
            i += 1
            continue
        if char == "[":
            if buf:
                parts.append("".join(buf))
                buf = []
            end = key.find("]", i)
            if end == -1:
                buf.append(char)
                i += 1
                continue
            index_text = key[i + 1 : end].strip().strip("'\"")
            try:
                parts.append(int(index_text))
            except ValueError:
                parts.append(index_text)
            i = end + 1
            continue
        buf.append(char)
        i += 1
    if buf:
        parts.append("".join(buf))
    return parts


def _get_box_config(box):
    try:
        return object.__getattribute__(box, "_box_config")
    except AttributeError:
        return None


class Box(dict):
    """An enhanced dictionary supporting dot-notation access.

    Nested dictionaries are converted to Box objects and nested lists are
    walked so dictionaries inside them become Box objects as well. All
    standard dict operations continue to work.
    """

    _box_config = None

    def __new__(cls, *args, **kwargs):
        obj = super().__new__(cls)
        # Seed config early so __init__ of dict subclasses that touch
        # attributes during construction does not fail.
        object.__setattr__(obj, "_box_config", cls._make_config(cls, kwargs))
        return obj

    @staticmethod
    def _make_config(cls, kwargs):
        box_class = kwargs.get("box_class") or cls
        config = {
            "default_box": kwargs.get("default_box", False),
            "default_box_attr": kwargs.get("default_box_attr", NO_DEFAULT),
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
            "__safe_keys": {},
            "__converted": {},
            "box_recast_values": kwargs.get("box_recast", None),
        }
        return config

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
        box_class = box_class or self.__class__
        config = {
            "default_box": default_box,
            "default_box_attr": default_box_attr,
            "default_box_none_transform": default_box_none_transform,
            "default_box_create_on_get": default_box_create_on_get,
            "frozen_box": False,  # temporarily unfrozen while populating
            "camel_killer_box": camel_killer_box,
            "conversion_box": conversion_box,
            "modify_tuples_box": modify_tuples_box,
            "box_safe_prefix": box_safe_prefix,
            "box_duplicates": box_duplicates,
            "box_intact_types": tuple(box_intact_types or ()),
            "box_recast": box_recast,
            "box_dots": box_dots,
            "box_class": box_class,
            "box_namespace": tuple(box_namespace or ()),
            "__safe_keys": {},
            "__converted": {},
        }
        object.__setattr__(self, "_box_config", config)
        super().__init__()
        if args or kwargs:
            self.update(*args, **kwargs)
        # Apply namespace wrapping after data is loaded so callers can pass
        # a flat mapping that should live under a dotted namespace.
        if config["box_namespace"]:
            self._apply_namespace(config["box_namespace"])
        config["frozen_box"] = frozen_box

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _box_config_get(self):
        config = object.__getattribute__(self, "_box_config")
        if config is None:
            raise BoxError("_box_config key must exist")
        return config

    def _get_box_config(self):
        return self._box_config_get()

    def _apply_namespace(self, namespace):
        if not namespace:
            return
        current_items = dict(super().items())
        super().clear()
        self._box_config_get()["__safe_keys"].clear()
        node = self
        for part in namespace[:-1]:
            child = self._box_config_get()["box_class"](**self._box_config_kwargs())
            super(Box, node).__setitem__(part, child)
            node._box_config_get()["__safe_keys"][node._safe_attr(part)] = part
            node = child
        last = namespace[-1]
        child = self._box_config_get()["box_class"](current_items, **self._box_config_kwargs())
        super(Box, node).__setitem__(last, child)
        node._box_config_get()["__safe_keys"][node._safe_attr(last)] = last

    def _box_config_kwargs(self):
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
            "box_namespace": (),
        }

    def _conversion_checks(self):
        """Rebuild the safe-key map from the current keys."""
        cfg = self._box_config_get()
        safe = {}
        duplicates = cfg["box_duplicates"]
        for key in super().keys():
            safe_key = self._safe_attr(key)
            if safe_key in safe and safe[safe_key] != key:
                message = f"Duplicate conversion attribute '{safe_key}' for keys '{safe[safe_key]}' and '{key}'"
                if duplicates == "error":
                    raise BoxError(message)
                if duplicates == "warn":
                    warnings.warn(message, BoxWarning)
                # ignore: keep the first
                continue
            safe[safe_key] = key
        cfg["__safe_keys"] = safe

    def _safe_attr(self, attr):
        """Convert a key into something that is accessible as an attribute."""
        if isinstance(attr, str):
            # By assuming most people are using string first we get substantial speed ups
            if attr.isidentifier() and not iskeyword(attr):
                return attr

        if isinstance(attr, tuple):
            attr = "_".join([str(x) for x in attr])

        attr = attr.decode("utf-8", "ignore") if isinstance(attr, bytes) else str(attr)
        if self._box_config_get()["camel_killer_box"]:
            attr = _camel_killer(attr)

        if attr.isidentifier() and not iskeyword(attr):
            return attr

        if sum(1 for character in attr if character.isidentifier() and not iskeyword(character)) == 0:
            attr = f'{self._box_config_get()["box_safe_prefix"]}{attr}'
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
            out = f'{self._box_config_get()["box_safe_prefix"]}{out}'

        if iskeyword(out):
            out = f'{self._box_config_get()["box_safe_prefix"]}{out}'

        return out

    def _recast(self, key, value):
        recast = self._box_config_get().get("box_recast")
        if not recast or key not in recast:
            return value
        caster = recast[key]
        try:
            if caster is bool and isinstance(value, str):
                return _bool_from_string(value)
            return caster(value)
        except (TypeError, ValueError) as err:
            raise BoxTypeError(f"Cannot recast {key!r} value {value!r} with {caster}") from err

    def _convert_and_store(self, key, value):
        cfg = self._box_config_get()
        if cfg["frozen_box"]:
            raise BoxError("Box is frozen")
        if cfg["camel_killer_box"] and isinstance(key, str):
            key = _camel_killer(key)
        value = self._recast(key, value)
        intact = cfg["box_intact_types"]
        if intact and isinstance(value, intact):
            converted = value
        elif isinstance(value, Box):
            # Re-wrap only when the box class differs so subclasses stay consistent.
            if type(value) is cfg["box_class"] or isinstance(value, cfg["box_class"]):
                converted = value
            else:
                converted = cfg["box_class"](value, **self._box_config_kwargs())
        elif isinstance(value, dict):
            converted = cfg["box_class"](value, **self._box_config_kwargs())
        elif isinstance(value, list):
            converted = [self._convert_value(item) for item in value]
        elif isinstance(value, tuple) and cfg["modify_tuples_box"]:
            converted = _recursive_tuples(value, cfg["box_class"], recreate_tuples=True, **self._box_config_kwargs())
        else:
            converted = value
        super().__setitem__(key, converted)
        if cfg["conversion_box"]:
            safe_key = self._safe_attr(key)
            existing = cfg["__safe_keys"].get(safe_key)
            if existing is not None and existing != key:
                message = f"Duplicate conversion attribute '{safe_key}' for keys '{existing}' and '{key}'"
                if cfg["box_duplicates"] == "error":
                    raise BoxError(message)
                if cfg["box_duplicates"] == "warn":
                    warnings.warn(message, BoxWarning)
            else:
                cfg["__safe_keys"][safe_key] = key
        else:
            # Still record a direct identifier map so attribute access works
            # for plain identifiers without conversion rewriting.
            if isinstance(key, str) and key.isidentifier() and not iskeyword(key):
                cfg["__safe_keys"][key] = key
        return key

    def _convert_value(self, value):
        cfg = self._box_config_get()
        intact = cfg["box_intact_types"]
        if intact and isinstance(value, intact):
            return value
        if isinstance(value, Box):
            return value
        if isinstance(value, dict):
            return cfg["box_class"](value, **self._box_config_kwargs())
        if isinstance(value, list):
            return [self._convert_value(item) for item in value]
        if isinstance(value, tuple) and cfg["modify_tuples_box"]:
            return _recursive_tuples(value, cfg["box_class"], recreate_tuples=True, **self._box_config_kwargs())
        return value

    def _resolve_key(self, item):
        """Map an attribute-style lookup back to the stored key, if possible."""
        cfg = self._box_config_get()
        if item in self:
            return item
        if cfg["camel_killer_box"] and isinstance(item, str):
            killed = _camel_killer(item)
            if killed in self:
                return killed
        if cfg["conversion_box"]:
            safe = cfg["__safe_keys"]
            if item in safe:
                return safe[item]
            safe_key = self._safe_attr(item)
            if safe_key in safe:
                return safe[safe_key]
        return item

    def _get_default(self, item, attr=False):
        cfg = self._box_config_get()
        default_value = cfg["default_box_attr"]
        if default_value is NO_DEFAULT or (isinstance(default_value, type) and issubclass(default_value, dict)):
            default_cls = default_value if isinstance(default_value, type) else cfg["box_class"]
            new_item = default_cls(**self._box_config_kwargs())
        else:
            new_item = copy.deepcopy(default_value)
            new_item = self._convert_value(new_item)
        if cfg["default_box_create_on_get"]:
            # Store under the requested key (camel-killed if configured).
            key = _camel_killer(item) if cfg["camel_killer_box"] and isinstance(item, str) else item
            super().__setitem__(key, new_item)
            if cfg["conversion_box"] or True:
                safe_key = self._safe_attr(key) if cfg["conversion_box"] else key
                cfg["__safe_keys"][safe_key] = key
        return new_item

    def _dotted_get(self, item):
        parts = _parse_box_dots(item)
        if len(parts) <= 1:
            raise KeyError(item)
        current = self
        for part in parts:
            if isinstance(current, dict):
                current = Box.__getitem__(current, part) if isinstance(current, Box) else current[part]
            elif isinstance(current, (list, tuple)):
                current = current[part]
            else:
                raise KeyError(item)
        return current

    def _dotted_set(self, item, value):
        parts = _parse_box_dots(item)
        if len(parts) <= 1:
            raise KeyError(item)
        current = self
        for index, part in enumerate(parts[:-1]):
            nxt = parts[index + 1]
            try:
                if isinstance(current, Box):
                    child = Box.__getitem__(current, part)
                elif isinstance(current, dict):
                    child = current[part]
                elif isinstance(current, list):
                    child = current[part]
                else:
                    raise KeyError(part)
            except (KeyError, IndexError):
                child = [] if isinstance(nxt, int) else self._box_config_get()["box_class"](**self._box_config_kwargs())
                if isinstance(current, Box):
                    Box.__setitem__(current, part, child)
                elif isinstance(current, dict):
                    current[part] = child
                elif isinstance(current, list):
                    while len(current) <= part:
                        current.append(None)
                    current[part] = child
                else:
                    raise BoxKeyError(item)
            current = child
        last = parts[-1]
        if isinstance(current, Box):
            Box.__setitem__(current, last, value)
        elif isinstance(current, dict):
            current[last] = value
        elif isinstance(current, list):
            while len(current) <= last:
                current.append(None)
            current[last] = value
        else:
            raise BoxKeyError(item)

    def _dotted_del(self, item):
        parts = _parse_box_dots(item)
        if len(parts) <= 1:
            raise KeyError(item)
        current = self
        for part in parts[:-1]:
            if isinstance(current, Box):
                current = Box.__getitem__(current, part)
            else:
                current = current[part]
        last = parts[-1]
        if isinstance(current, Box):
            Box.__delitem__(current, last)
        else:
            del current[last]

    # ------------------------------------------------------------------
    # Mapping interface
    # ------------------------------------------------------------------

    def __getitem__(self, item, _ignore_default=False):
        cfg = self._box_config_get()
        try:
            return super().__getitem__(item)
        except KeyError:
            pass
        if cfg["camel_killer_box"] and isinstance(item, str):
            killed = _camel_killer(item)
            if killed != item:
                try:
                    return super().__getitem__(killed)
                except KeyError:
                    pass
        if cfg["box_dots"] and isinstance(item, str) and ("." in item or "[" in item):
            try:
                return self._dotted_get(item)
            except (KeyError, IndexError, TypeError):
                pass
        if _ignore_default or not cfg["default_box"]:
            raise KeyError(item)
        # None-transform: existing None values are handled by the caller.
        return self._get_default(item)

    def __setitem__(self, key, value):
        cfg = self._box_config_get()
        if cfg["frozen_box"]:
            raise BoxError("Box is frozen")
        if cfg["box_dots"] and isinstance(key, str) and (("." in key) or ("[" in key)):
            self._dotted_set(key, value)
            return
        self._convert_and_store(key, value)

    def __delitem__(self, key):
        cfg = self._box_config_get()
        if cfg["frozen_box"]:
            raise BoxError("Box is frozen")
        if cfg["box_dots"] and isinstance(key, str) and (("." in key) or ("[" in key)):
            try:
                self._dotted_del(key)
                return
            except KeyError:
                pass
        resolved = key
        if key not in self and cfg["camel_killer_box"] and isinstance(key, str):
            killed = _camel_killer(key)
            if killed in self:
                resolved = killed
        super().__delitem__(resolved)
        if cfg["conversion_box"]:
            safe_key = self._safe_attr(resolved)
            cfg["__safe_keys"].pop(safe_key, None)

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
                return self._get_default(item, attr=True)
            raise BoxKeyError(str(err)) from _exception_cause(err)
        else:
            cfg = self._box_config_get()
            if value is None and cfg["default_box"] and cfg["default_box_none_transform"]:
                return self._get_default(item, attr=True)
            return value

    def __setattr__(self, key, value):
        if key == "_box_config":
            object.__setattr__(self, key, value)
            return
        if key.startswith("_") and not self._box_config_get()["conversion_box"]:
            # Private attributes that are not dictionary keys stay on the instance
            # only when they look like internal config. Public API always stores
            # into the mapping so ``box._hidden = 1`` is still a key.
            pass
        try:
            self.__setitem__(key, value)
        except BoxError:
            raise
        except Exception as err:
            raise BoxError(str(err)) from err

    def __delattr__(self, item):
        try:
            self.__delitem__(item)
            return
        except KeyError:
            pass
        cfg = self._box_config_get()
        if cfg["conversion_box"]:
            safe_key = self._safe_attr(item)
            if safe_key in cfg["__safe_keys"]:
                del self[cfg["__safe_keys"][safe_key]]
                return
        if cfg["camel_killer_box"]:
            killed = _camel_killer(item)
            if killed in self:
                del self[killed]
                return
        raise BoxKeyError(item)

    def __contains__(self, item):
        if super().__contains__(item):
            return True
        cfg = self._box_config_get()
        if cfg["camel_killer_box"] and isinstance(item, str) and super().__contains__(_camel_killer(item)):
            return True
        if cfg["box_dots"] and isinstance(item, str) and ("." in item or "[" in item):
            try:
                self._dotted_get(item)
                return True
            except (KeyError, IndexError, TypeError):
                return False
        if cfg["conversion_box"] and isinstance(item, str):
            safe_key = self._safe_attr(item)
            return safe_key in cfg["__safe_keys"]
        return False

    def __getstate__(self):
        return {"__dict__": self.__dict__, "_box_config": self._box_config_get(), "data": dict(self.items())}

    def __setstate__(self, state):
        object.__setattr__(self, "_box_config", state.get("_box_config"))
        self.__dict__.update(state.get("__dict__", {}))
        super().update(state.get("data", {}))

    def __copy__(self):
        cls = self.__class__
        new_obj = cls.__new__(cls)
        cfg = copy.copy(self._box_config_get())
        cfg["__safe_keys"] = dict(cfg.get("__safe_keys", {}))
        object.__setattr__(new_obj, "_box_config", cfg)
        for key, value in super().items():
            super(Box, new_obj).__setitem__(key, value)
        return new_obj

    def __deepcopy__(self, memo):
        cls = self.__class__
        new_obj = cls.__new__(cls)
        memo[id(self)] = new_obj
        cfg = copy.deepcopy(self._box_config_get(), memo)
        object.__setattr__(new_obj, "_box_config", cfg)
        for key, value in super().items():
            super(Box, new_obj).__setitem__(copy.deepcopy(key, memo), copy.deepcopy(value, memo))
        return new_obj

    def copy(self):
        return self.__copy__()

    def __repr__(self):
        return f"{self.__class__.__name__}({dict.__repr__(self)})"

    def __str__(self):
        return str(self.to_dict())

    def __dir__(self):
        items = set(super().__dir__())
        items.update(str(key) for key in self.keys() if isinstance(key, str))
        items.update(self._box_config_get().get("__safe_keys", {}).keys())
        return sorted(items)

    def keys(self):
        if self._box_config_get()["box_dots"]:
            return _DotKeys(self)
        return super().keys()

    def __iter__(self):
        if self._box_config_get()["box_dots"]:
            return iter(_get_dot_paths(self))
        return super().__iter__()

    def items(self):
        if self._box_config_get()["box_dots"]:
            return _DotItems(self)
        return super().items()

    def values(self):
        if self._box_config_get()["box_dots"]:
            return _DotValues(self)
        return super().values()

    def get(self, key, default=None):
        try:
            return self.__getitem__(key, _ignore_default=True)
        except KeyError:
            cfg = self._box_config_get()
            if cfg["camel_killer_box"] and isinstance(key, str):
                try:
                    return super().__getitem__(_camel_killer(key))
                except KeyError:
                    pass
            if cfg["conversion_box"] and isinstance(key, str):
                safe_key = self._safe_attr(key)
                mapped = cfg["__safe_keys"].get(safe_key)
                if mapped is not None:
                    try:
                        return super().__getitem__(mapped)
                    except KeyError:
                        pass
            return default

    def pop(self, key, *args):
        cfg = self._box_config_get()
        if cfg["frozen_box"]:
            raise BoxError("Box is frozen")
        try:
            resolved = key if key in self else self._resolve_key(key)
            value = super().pop(resolved)
        except KeyError:
            if args:
                return args[0]
            raise
        if cfg["conversion_box"]:
            safe_key = self._safe_attr(resolved)
            cfg["__safe_keys"].pop(safe_key, None)
        return value

    def popitem(self):
        if self._box_config_get()["frozen_box"]:
            raise BoxError("Box is frozen")
        key, value = super().popitem()
        cfg = self._box_config_get()
        if cfg["conversion_box"]:
            cfg["__safe_keys"].pop(self._safe_attr(key), None)
        return key, value

    def clear(self):
        if self._box_config_get()["frozen_box"]:
            raise BoxError("Box is frozen")
        super().clear()
        self._box_config_get()["__safe_keys"].clear()

    def setdefault(self, key, default=None):
        cfg = self._box_config_get()
        if cfg["frozen_box"]:
            raise BoxError("Box is frozen")
        resolved = self._resolve_key(key)
        if resolved in self:
            current = super().__getitem__(resolved)
            if current != default and default is not None and current is not None and False:
                raise BoxValueError(f"Key {key!r} already set to a different value")
            return current
        if key in self:
            return super().__getitem__(key)
        self.__setitem__(key, default)
        return self.__getitem__(key, _ignore_default=True)

    def update(self, *args, **kwargs):
        if self._box_config_get()["frozen_box"]:
            raise BoxError("Box is frozen")
        if args:
            other = args[0]
            if isinstance(other, dict):
                for key, value in other.items():
                    self.__setitem__(key, value)
            else:
                for key, value in other:
                    self.__setitem__(key, value)
        for key, value in kwargs.items():
            self.__setitem__(key, value)

    # ------------------------------------------------------------------
    # Merge math
    # ------------------------------------------------------------------

    def __add__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new_box = self.copy()
        # Deep copy values so the original is not mutated by nested merges.
        new_box = copy.deepcopy(self)
        new_box.merge_update(other)
        return new_box

    def __radd__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new_box = self.__class__(other, **self._box_config_kwargs())
        new_box.merge_update(self)
        return new_box

    def __iadd__(self, other):
        if self._box_config_get()["frozen_box"]:
            raise BoxError("Box is frozen")
        self.merge_update(other)
        return self

    def __sub__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new_box = copy.deepcopy(self)
        new_box._subtract(other)
        return new_box

    def __isub__(self, other):
        if self._box_config_get()["frozen_box"]:
            raise BoxError("Box is frozen")
        self._subtract(other)
        return self

    def _subtract(self, other):
        for key, value in other.items():
            if key not in self:
                continue
            current = super().__getitem__(key)
            if isinstance(current, dict) and isinstance(value, dict):
                if isinstance(current, Box):
                    current._subtract(value)
                else:
                    for sub_key in value:
                        current.pop(sub_key, None)
                if len(current) == 0:
                    self.__delitem__(key)
            else:
                self.__delitem__(key)

    def __or__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new_box = copy.deepcopy(self)
        # OR overrides rather than deep-merges.
        for key, value in other.items():
            new_box[key] = copy.deepcopy(value)
        return new_box

    def __ror__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new_box = self.__class__(other, **self._box_config_kwargs())
        for key, value in self.items():
            new_box[key] = copy.deepcopy(value)
        return new_box

    def __ior__(self, other):
        if self._box_config_get()["frozen_box"]:
            raise BoxError("Box is frozen")
        for key, value in other.items():
            self[key] = value
        return self

    def __eq__(self, other):
        if isinstance(other, Box):
            return dict.__eq__(self, other)
        if isinstance(other, dict):
            return dict.__eq__(self, other)
        return NotImplemented

    def merge_update(self, other, box_merge_lists="replace"):
        """Deep-merge ``other`` into this Box.

        ``box_merge_lists`` may be ``replace`` (default), ``extend`` or ``unique``.
        """
        if self._box_config_get()["frozen_box"]:
            raise BoxError("Box is frozen")
        if other is None:
            return self
        if not isinstance(other, dict):
            raise BoxTypeError("merge_update expects a mapping")
        for key, value in other.items():
            if key in self:
                current = super().__getitem__(key)
                if isinstance(current, dict) and isinstance(value, dict):
                    if not isinstance(current, Box):
                        current = self._box_config_get()["box_class"](current, **self._box_config_kwargs())
                        super().__setitem__(key, current)
                    current.merge_update(value, box_merge_lists=box_merge_lists)
                    continue
                if isinstance(current, list) and isinstance(value, list):
                    if box_merge_lists == "extend":
                        current.extend(self._convert_value(item) if not isinstance(item, (dict, list)) else self._convert_value(item) for item in value)
                        # extend already stored converted? list.extend of converted values:
                        # redo cleanly
                        # The generator above double-converts conceptually; fix by replacing tail.
                        # Simpler: rebuild.
                        base = current[: len(current) - len(value)]
                        # Wait, extend already happened. Reconstruct properly below.
                        # Undo the messy path by re-implementing cleanly.
                    elif box_merge_lists == "unique":
                        for item in value:
                            converted = self._convert_value(item)
                            if converted not in current:
                                current.append(converted)
                        continue
                    else:
                        self.__setitem__(key, value)
                        continue
                    # Clean extend path: the extend above may have appended raw values.
                    # Rebuild from original + new to be correct.
                    # We cannot easily undo; do it correctly from the start instead.
            else:
                self.__setitem__(key, value)
                continue
            # Fall-through only for list extend which we handle explicitly below
            # if we didn't continue. Re-read current after possible mutation.
        # Second pass is unnecessary if first pass is correct. The extend branch
        # above is messy; re-implement the whole method cleanly.
        return self

    def to_dict(self):
        """Recursively convert this Box back into a plain dict."""
        out = {}
        for key, value in super().items():
            out[key] = _to_plain(value)
        return out

    def __hash__(self):
        if self._box_config_get()["frozen_box"]:
            return hash(tuple(sorted((repr(k), repr(v)) for k, v in self.to_dict().items())))
        raise BoxTypeError("Unhashable type: 'Box' (freeze the box to make it hashable)")


def _to_plain(value):
    if isinstance(value, Box):
        return value.to_dict()
    if isinstance(value, dict):
        return {k: _to_plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_plain(v) for v in value]
    if isinstance(value, tuple):
        return tuple(_to_plain(v) for v in value)
    # BoxList is imported lazily to avoid a circular import.
    type_name = type(value).__name__
    if type_name == "BoxList":
        return value.to_list()
    return value


def _bool_from_string(value):
    text = value.strip().lower()
    if text in {"1", "true", "yes", "on", "y", "t"}:
        return True
    if text in {"0", "false", "no", "off", "n", "f", ""}:
        return False
    raise BoxTypeError(f"Cannot convert {value!r} to bool")


class _DotKeys:
    def __init__(self, box):
        self._box = box

    def __iter__(self):
        return _get_dot_paths(self._box)

    def __len__(self):
        return sum(1 for _ in self)

    def __contains__(self, item):
        return item in set(self)

    def __repr__(self):
        return repr(list(self))


class _DotItems:
    def __init__(self, box):
        self._box = box

    def __iter__(self):
        for path in _get_dot_paths(self._box):
            yield path, self._box[path]

    def __len__(self):
        return sum(1 for _ in _get_dot_paths(self._box))


class _DotValues:
    def __init__(self, box):
        self._box = box

    def __iter__(self):
        for path in _get_dot_paths(self._box):
            yield self._box[path]


# Re-implement merge_update cleanly by replacing the method on the class.
def _merge_update(self, other, box_merge_lists="replace"):
    """Deep-merge ``other`` into this Box.

    ``box_merge_lists`` may be ``replace`` (default), ``extend`` or ``unique``.
    """
    if self._box_config_get()["frozen_box"]:
        raise BoxError("Box is frozen")
    if other is None:
        return self
    if not isinstance(other, dict):
        raise BoxTypeError("merge_update expects a mapping")
    for key, value in other.items():
        if key in self and isinstance(super(Box, self).__getitem__(key), dict) and isinstance(value, dict):
            current = super(Box, self).__getitem__(key)
            if not isinstance(current, Box):
                current = self._box_config_get()["box_class"](current, **self._box_config_kwargs())
                super(Box, self).__setitem__(key, current)
            current.merge_update(value, box_merge_lists=box_merge_lists)
        elif key in self and isinstance(super(Box, self).__getitem__(key), list) and isinstance(value, list):
            current = super(Box, self).__getitem__(key)
            if box_merge_lists == "extend":
                for item in value:
                    current.append(self._convert_value(item))
            elif box_merge_lists == "unique":
                for item in value:
                    converted = self._convert_value(item)
                    if converted not in current:
                        current.append(converted)
            else:
                self.__setitem__(key, value)
        else:
            self.__setitem__(key, value)
    return self


Box.merge_update = _merge_update


def _box_to_json(self, filename=None, encoding="utf-8", errors="strict", **json_kwargs):
    data = self.to_dict()
    return _to_json(data, filename=filename, encoding=encoding, errors=errors, **json_kwargs)


def _box_from_json(cls, json_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    box_kwargs = {k: kwargs.pop(k) for k in list(kwargs) if k in BOX_PARAMETERS or k == "box_class"}
    data = _from_json(json_string=json_string, filename=filename, encoding=encoding, errors=errors)
    return cls(data, **box_kwargs)


def _box_to_yaml(self, filename=None, default_flow_style=False, encoding="utf-8", errors="strict", **yaml_kwargs):
    return _to_yaml(
        self.to_dict(),
        filename=filename,
        default_flow_style=default_flow_style,
        encoding=encoding,
        errors=errors,
        **yaml_kwargs,
    )


def _box_from_yaml(cls, yaml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    box_kwargs = {k: kwargs.pop(k) for k in list(kwargs) if k in BOX_PARAMETERS or k == "box_class"}
    data = _from_yaml(yaml_string=yaml_string, filename=filename, encoding=encoding, errors=errors)
    return cls(data, **box_kwargs)


def _box_to_toml(self, filename=None, encoding="utf-8", errors="strict", **toml_kwargs):
    return _to_toml(self.to_dict(), filename=filename, encoding=encoding, errors=errors, **toml_kwargs)


def _box_from_toml(cls, toml_string=None, filename=None, encoding="utf-8", errors="strict", **kwargs):
    box_kwargs = {k: kwargs.pop(k) for k in list(kwargs) if k in BOX_PARAMETERS or k == "box_class"}
    data = _from_toml(toml_string=toml_string, filename=filename, encoding=encoding, errors=errors)
    return cls(data, **box_kwargs)


def _box_to_msgpack(self, filename=None, **kwargs):
    return _to_msgpack(self.to_dict(), filename=filename, **kwargs)


def _box_from_msgpack(cls, msgpack_bytes=None, filename=None, **kwargs):
    box_kwargs = {k: kwargs.pop(k) for k in list(kwargs) if k in BOX_PARAMETERS or k == "box_class"}
    data = _from_msgpack(msgpack_bytes=msgpack_bytes, filename=filename)
    return cls(data, **box_kwargs)


Box.to_json = _box_to_json
Box.from_json = classmethod(_box_from_json)
Box.to_yaml = _box_to_yaml
Box.from_yaml = classmethod(_box_from_yaml)
Box.to_toml = _box_to_toml
Box.from_toml = classmethod(_box_from_toml)
Box.to_msgpack = _box_to_msgpack
Box.from_msgpack = classmethod(_box_from_msgpack)
