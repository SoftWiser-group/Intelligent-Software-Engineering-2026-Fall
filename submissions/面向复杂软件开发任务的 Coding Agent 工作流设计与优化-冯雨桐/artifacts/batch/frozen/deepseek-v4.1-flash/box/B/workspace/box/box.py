"""Core dictionary enhancements.

The module contains :class:`Box` and the helpers used for dotted access and
key conversion.  The implementation is pure Python and has no required
third-party dependency.
"""

from __future__ import annotations

import copy
import re
import warnings
from collections.abc import Mapping
from keyword import iskeyword
from typing import Any, Iterator

from .converters import (
    BOX_PARAMETERS,
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
    _to_json,
    _to_msgpack,
    _to_toml,
    _to_yaml,
    _to_plain,
)
from .exceptions import (
    BoxError,
    BoxKeyError,
    BoxTypeError,
    BoxValueError,
    BoxWarning,
)


class _NoDefault:
    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "NO_DEFAULT"


NO_DEFAULT = _NoDefault()


def _exception_cause(error: BaseException) -> BaseException:
    """Compatibility helper used when constructing exceptions."""
    return error


def _camel_killer(attr: Any) -> str:
    """Convert ``CamelCase`` text into ``snake_case``."""
    attr = str(attr)
    out = re.sub("([A-Z]+)", r"_\1", attr)
    out = out.lower()
    return out[1:] if out.startswith("_") else out


def _recursive_tuples(iterable: Any, box_class: type, recreate_tuples: bool = False, **kwargs: Any) -> tuple:
    """Recursively box dictionaries contained in a tuple.

    Tuples remain tuples unless ``recreate_tuples`` is set; this mirrors the
    historical Box helper while ensuring nested dictionaries are enhanced.
    """
    out = []
    for item in iterable:
        if isinstance(item, Mapping):
            out.append(box_class(item, **kwargs))
        elif isinstance(item, list):
            out.append(_recursive_tuples(item, box_class, recreate_tuples, **kwargs))
        elif isinstance(item, tuple):
            out.append(_recursive_tuples(item, box_class, recreate_tuples, **kwargs))
        else:
            out.append(item)
    return tuple(out)


def _get_dot_paths(bx: Any, current: str = "") -> Iterator[str]:
    """A generator of all the end node keys in a box in box_dots format."""

    def handle_dicts(sub_bx: Any, paths: str = "") -> Iterator[str]:
        for key, value in sub_bx.items():
            yield f"{paths}.{key}" if paths else key
            if isinstance(value, dict):
                yield from handle_dicts(value, f"{paths}.{key}" if paths else key)
            elif isinstance(value, list):
                yield from handle_lists(value, f"{paths}.{key}" if paths else key)

    def handle_lists(bx_list: Any, paths: str = "") -> Iterator[str]:
        for i, value in enumerate(bx_list):
            yield f"{paths}[{i}]"
            if isinstance(value, list):
                yield from handle_lists(value, f"{paths}[{i}]")
            if isinstance(value, dict):
                yield from handle_dicts(value, f"{paths}[{i}]")

    yield from handle_dicts(bx, current)


def _parse_dot_path(path: str) -> list[Any]:
    """Parse ``a.b[0].c`` into ``['a', 'b', 0, 'c']``."""
    if not isinstance(path, str):
        raise BoxTypeError("Dotted paths must be strings")
    tokens: list[Any] = []
    buffer: list[str] = []
    index = 0

    def flush() -> None:
        if buffer:
            tokens.append("".join(buffer))
            buffer.clear()

    while index < len(path):
        character = path[index]
        if character == ".":
            flush()
            index += 1
            continue
        if character == "[":
            flush()
            closing = path.find("]", index + 1)
            if closing == -1:
                raise BoxKeyError(f"Unclosed index bracket in dotted path: {path}")
            raw_index = path[index + 1 : closing].strip()
            try:
                tokens.append(int(raw_index))
            except ValueError as error:
                raise BoxKeyError(f"Invalid list index {raw_index!r} in {path!r}") from error
            index = closing + 1
            if index < len(path) and path[index] == ".":
                index += 1
            continue
        buffer.append(character)
        index += 1
    flush()
    if not tokens:
        raise BoxKeyError("Empty dotted path")
    return tokens


def _has_dot_path(path: Any) -> bool:
    return isinstance(path, str) and ("." in path or "[" in path)


def _build_box_config(box_type: type, values: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize Box configuration values."""
    duplicates = values.get("box_duplicates", "ignore")
    if duplicates not in ("ignore", "warn", "error"):
        raise BoxValueError("box_duplicates must be one of 'ignore', 'warn', or 'error'")

    box_class = values.get("box_class") or box_type
    default_attr = values.get("default_box_attr", NO_DEFAULT)
    if default_attr is NO_DEFAULT:
        default_attr = box_class

    intact_types = values.get("box_intact_types", ())
    if intact_types is None:
        intact_types = ()
    elif isinstance(intact_types, type):
        intact_types = (intact_types,)
    else:
        intact_types = tuple(intact_types)

    recast = values.get("box_recast")
    if recast is None:
        recast = {}
    elif not isinstance(recast, Mapping):
        raise BoxTypeError("box_recast must be a mapping of key names to callables")
    else:
        recast = dict(recast)

    namespace = values.get("box_namespace", ())
    if isinstance(namespace, str):
        namespace = (namespace,)
    else:
        namespace = tuple(namespace or ())

    return {
        "default_box": bool(values.get("default_box", False)),
        "default_box_attr": default_attr,
        "default_box_none_transform": bool(values.get("default_box_none_transform", True)),
        "default_box_create_on_get": bool(values.get("default_box_create_on_get", True)),
        "frozen_box": bool(values.get("frozen_box", False)),
        "camel_killer_box": bool(values.get("camel_killer_box", False)),
        "conversion_box": bool(values.get("conversion_box", True)),
        "modify_tuples_box": bool(values.get("modify_tuples_box", False)),
        "box_safe_prefix": str(values.get("box_safe_prefix", "x")),
        "box_duplicates": duplicates,
        "box_intact_types": intact_types,
        "box_recast": recast,
        "box_dots": bool(values.get("box_dots", False)),
        "box_class": box_class,
        "box_namespace": namespace,
        "box_merge_lists": values.get("box_merge_lists", False),
        "__safe_keys": {},
        "__initializing": True,
    }


def _config_kwargs(config: Mapping[str, Any]) -> dict[str, Any]:
    """Return the public config options suitable for a nested Box."""
    return {key: config[key] for key in BOX_PARAMETERS if key in config}


def _new_container(next_token: Any, config: Mapping[str, Any]) -> Any:
    """Create an empty container appropriate for the next path token."""
    from .box_list import BoxList

    options = _config_kwargs(config)
    if isinstance(next_token, int):
        return BoxList([], **options)
    box_class = config.get("box_class") or Box
    return box_class(**options)


def _lookup_child(current: Any, token: Any, next_token: Any, path: str, ignore_default: bool) -> Any:
    """Resolve one dotted-path token without mutating unless defaults allow it."""
    from .box_list import BoxList

    if isinstance(current, Box):
        config = current._Box__box_config()
        try:
            value = current.__getitem__(token, _ignore_default=True)
        except KeyError:
            if ignore_default or not config["default_box"]:
                raise BoxKeyError(path) from None
            create = config["default_box_create_on_get"]
            if next_token is not None and isinstance(next_token, int):
                value = _new_container(next_token, config)
                if create and not config["frozen_box"]:
                    current.__setitem__(token, value)
                return value
            if next_token is not None:
                value = _new_container(next_token, config)
                if create and not config["frozen_box"]:
                    current.__setitem__(token, value)
                return value
            return current._Box__get_default(token, attr=False)
        if value is None and config["default_box"] and config["default_box_none_transform"]:
            if ignore_default:
                return None
            return current._Box__get_default(token, attr=False)
        return value

    if isinstance(current, Mapping):
        if token not in current:
            raise BoxKeyError(path)
        return current[token]

    if isinstance(current, BoxList):
        return current._get_index(token, next_token=next_token, path=path, ignore_default=ignore_default)

    if isinstance(current, list):
        if not isinstance(token, int):
            raise BoxKeyError(path)
        index = token if token >= 0 else len(current) + token
        if index < 0 or index >= len(current):
            raise BoxKeyError(path)
        return current[index]

    raise BoxKeyError(f"{path}: cannot traverse into {type(current).__name__}")


def _get_dot_value(root: Any, path: str, ignore_default: bool = False) -> Any:
    tokens = _parse_dot_path(path)
    current = root
    for position, token in enumerate(tokens):
        next_token = tokens[position + 1] if position + 1 < len(tokens) else None
        current = _lookup_child(current, token, next_token, path, ignore_default)
    return current


def _set_dot_value(root: Any, path: str, value: Any) -> None:
    from .box_list import BoxList

    tokens = _parse_dot_path(path)
    current = root
    for position, token in enumerate(tokens):
        last = position == len(tokens) - 1
        next_token = tokens[position + 1] if not last else None

        if isinstance(current, Mapping):
            if last:
                current[token] = value
                return
            try:
                child = current.__getitem__(token, _ignore_default=True) if isinstance(current, Box) else current[token]
            except (KeyError, IndexError):
                config = current._Box__box_config() if isinstance(current, Box) else {}
                child = _new_container(next_token, config)
                current[token] = child
            container_ok = isinstance(child, list) if isinstance(next_token, int) else isinstance(child, Mapping)
            if not container_ok:
                config = current._Box__box_config() if isinstance(current, Box) else {}
                child = _new_container(next_token, config)
                current[token] = child
            current = child
            continue

        if isinstance(current, list):
            if not isinstance(token, int):
                raise BoxKeyError(f"{path}: list indexes must be integers")
            index = token if token >= 0 else len(current) + token
            if index < 0:
                raise BoxKeyError(f"{path}: list index out of range")
            if last:
                if index >= len(current):
                    if not isinstance(current, BoxList) or not current._BoxList__box_config()["default_box"]:
                        raise BoxKeyError(f"{path}: list index out of range")
                    current._ensure_index(index)
                current[index] = value
                return
            if index >= len(current):
                if not isinstance(current, BoxList) or not current._BoxList__box_config()["default_box"]:
                    raise BoxKeyError(f"{path}: list index out of range")
                current._ensure_index(index)
            child = current[index]
            container_ok = isinstance(child, list) if isinstance(next_token, int) else isinstance(child, Mapping)
            if not container_ok:
                config = current._BoxList__box_config() if isinstance(current, BoxList) else {}
                child = _new_container(next_token, config)
                current[index] = child
            current = child
            continue

        raise BoxKeyError(f"{path}: cannot traverse into {type(current).__name__}")


def _delete_dot_value(root: Any, path: str) -> None:
    tokens = _parse_dot_path(path)
    current = root
    for token in tokens[:-1]:
        current = _lookup_child(current, token, None, path, ignore_default=True)
    final = tokens[-1]
    try:
        del current[final]
    except (KeyError, IndexError, TypeError) as error:
        raise BoxKeyError(path) from error


def _rebuild_box(cls: type, data: dict, config: dict) -> Any:
    return cls(data, **config)


class Box(dict):
    """A dictionary with recursive conversion and attribute-style access."""

    _protected_keys = set(dir(dict))

    def __new__(cls, *args: Any, **kwargs: Any) -> "Box":
        return super().__new__(cls)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        config_values = {key: kwargs.pop(key) for key in BOX_PARAMETERS if key in kwargs}
        config = _build_box_config(type(self), config_values)
        object.__setattr__(self, "_box_config", config)

        if len(args) > 1:
            raise BoxTypeError("Box accepts at most one positional argument")
        try:
            if args:
                source = args[0]
                if hasattr(source, "keys"):
                    items = source.items()
                else:
                    items = iter(source)
                for key, value in items:
                    self[key] = value
            for key, value in kwargs.items():
                self[key] = value
        finally:
            config["__initializing"] = False

    # ------------------------------------------------------------------
    # configuration and key conversion
    # ------------------------------------------------------------------
    def __box_config(self) -> dict[str, Any]:
        try:
            return object.__getattribute__(self, "_box_config")
        except AttributeError as error:  # pragma: no cover - defensive
            raise BoxError("_box_config key must exist") from error

    def _convert_key(self, key: Any) -> Any:
        config = self._Box__box_config()
        if config["camel_killer_box"] and isinstance(key, str):
            return _camel_killer(key)
        return key

    def _safe_attr(self, attr: Any) -> str:
        """Convert a key into something that is accessible as an attribute."""
        if isinstance(attr, str):
            if attr.isidentifier() and not iskeyword(attr):
                return attr
        if isinstance(attr, tuple):
            attr = "_".join([str(item) for item in attr])
        attr = attr.decode("utf-8", "ignore") if isinstance(attr, bytes) else str(attr)
        config = self._Box__box_config()
        if config["camel_killer_box"]:
            attr = _camel_killer(attr)
        if attr.isidentifier() and not iskeyword(attr):
            return attr
        if sum(1 for character in attr if character.isidentifier() and not iskeyword(character)) == 0:
            attr = f'{config["box_safe_prefix"]}{attr}'
            if attr.isidentifier() and not iskeyword(attr):
                return attr
        out: list[str] = []
        last_safe = 0
        for index, character in enumerate(attr):
            if f"x{character}".isidentifier():
                last_safe = index
                out.append(character)
            elif not out:
                continue
            else:
                if last_safe == index - 1:
                    out.append("_")
        result = "".join(out)[: last_safe + 1]
        try:
            int(result[0])
        except (ValueError, IndexError):
            pass
        else:
            result = f'{config["box_safe_prefix"]}{result}'
        if iskeyword(result):
            result = f'{config["box_safe_prefix"]}{result}'
        return result

    def _register_safe_key(self, key: Any) -> None:
        config = self._Box__box_config()
        if not config["conversion_box"] or not isinstance(key, str):
            return
        safe_key = self._safe_attr(key)
        existing = config["__safe_keys"].get(safe_key)
        if existing is not None and existing != key:
            message = (
                f"Key {key!r} will be converted to {safe_key!r} but that key already "
                f"belongs to {existing!r}"
            )
            if config["box_duplicates"] == "error":
                raise BoxError(message)
            if config["box_duplicates"] == "warn":
                warnings.warn(message, BoxWarning, stacklevel=3)
            return
        config["__safe_keys"][safe_key] = key

    # ------------------------------------------------------------------
    # conversion
    # ------------------------------------------------------------------
    def _convert(self, value: Any) -> Any:
        config = self._Box__box_config()
        if config["box_intact_types"] and isinstance(value, config["box_intact_types"]):
            return value
        if isinstance(value, Box):
            return value
        if isinstance(value, Mapping):
            box_class = config["box_class"] or Box
            return box_class(value, **_config_kwargs(config))
        if isinstance(value, list):
            from .box_list import BoxList

            return BoxList(value, **_config_kwargs(config))
        if isinstance(value, tuple):
            if config["modify_tuples_box"]:
                return tuple(self._convert(item) for item in value)
            return value
        return value

    # ------------------------------------------------------------------
    # item and attribute access
    # ------------------------------------------------------------------
    def __getitem__(self, key: Any, _ignore_default: bool = False) -> Any:
        config = self._Box__box_config()
        if config["box_dots"] and _has_dot_path(key):
            try:
                if dict.__contains__(self, key):
                    value = dict.__getitem__(self, key)
                    if value is None and config["default_box"] and config["default_box_none_transform"] and not _ignore_default:
                        return self.__get_default(key, attr=False)
                    return value
            except TypeError:
                pass
            return _get_dot_value(self, key, ignore_default=_ignore_default)

        try:
            value = dict.__getitem__(self, key)
        except KeyError:
            if config["conversion_box"] and isinstance(key, str):
                safe_key = self._safe_attr(key)
                raw_key = config["__safe_keys"].get(safe_key)
                if raw_key is not None:
                    try:
                        value = dict.__getitem__(self, raw_key)
                    except KeyError:
                        pass
                    else:
                        if value is None and config["default_box"] and config["default_box_none_transform"] and not _ignore_default:
                            return self.__get_default(raw_key, attr=False)
                        return value
            if config["default_box"] and not _ignore_default:
                return self.__get_default(key, attr=False)
            raise BoxKeyError(key) from None
        if value is None and config["default_box"] and config["default_box_none_transform"] and not _ignore_default:
            return self.__get_default(key, attr=False)
        return value

    def __setitem__(self, key: Any, value: Any) -> None:
        config = self._Box__box_config()
        if config["frozen_box"] and not config.get("__initializing", False):
            raise BoxError("Box is frozen")
        if config["box_dots"] and _has_dot_path(key):
            _set_dot_value(self, key, value)
            return
        key = self._convert_key(key)
        if key in config["box_recast"]:
            try:
                value = config["box_recast"][key](value)
            except (TypeError, ValueError) as error:
                raise BoxTypeError(f"Could not recast key {key!r} with {config['box_recast'][key]!r}") from error
        value = self._convert(value)
        self._register_safe_key(key)
        dict.__setitem__(self, key, value)

    def __delitem__(self, key: Any) -> None:
        config = self._Box__box_config()
        if config["frozen_box"]:
            raise BoxError("Box is frozen")
        if config["box_dots"] and _has_dot_path(key) and not dict.__contains__(self, key):
            _delete_dot_value(self, key)
            return
        key = self._convert_key(key)
        try:
            dict.__delitem__(self, key)
        except KeyError:
            safe_key = self._safe_attr(key) if config["conversion_box"] and isinstance(key, str) else None
            raw_key = config["__safe_keys"].get(safe_key) if safe_key else None
            if raw_key is None:
                raise BoxKeyError(key) from None
            dict.__delitem__(self, raw_key)
            key = raw_key
        if config["__safe_keys"].get(self._safe_attr(key)) == key:
            config["__safe_keys"].pop(self._safe_attr(key), None)

    def __getattr__(self, item: str) -> Any:
        try:
            config = object.__getattribute__(self, "_box_config")
        except AttributeError as error:
            if item == "_box_config":
                raise BoxError("_box_config key must exist") from error
            raise BoxKeyError(item) from error

        try:
            try:
                value = self.__getitem__(item, _ignore_default=True)
            except KeyError:
                value = object.__getattribute__(self, item)
        except AttributeError as error:
            if item == "__getstate__":
                raise BoxKeyError(item) from _exception_cause(error)
            if item == "_box_config":
                raise BoxError("_box_config key must exist") from _exception_cause(error)
            if config["conversion_box"]:
                safe_key = self._safe_attr(item)
                if safe_key in config["__safe_keys"]:
                    return self.__getitem__(config["__safe_keys"][safe_key])
            if config["default_box"]:
                if item.startswith("_") and item.endswith("_"):
                    raise BoxKeyError(f"{item}: Does not exist and internal methods are never defaulted")
                return self.__get_default(item, attr=True)
            raise BoxKeyError(str(error)) from _exception_cause(error)
        if value is None and config["default_box"] and config["default_box_none_transform"]:
            return self.__get_default(item, attr=True)
        return value

    def __setattr__(self, item: str, value: Any) -> None:
        if item.startswith("_box_config"):
            raise BoxError("_box_config is an internal Box attribute")
        self[self._convert_key(item)] = value

    def __delattr__(self, item: str) -> None:
        if item.startswith("_box_config"):
            raise BoxError("_box_config is an internal Box attribute")
        self.__delitem__(self._convert_key(item))

    def __contains__(self, item: Any) -> bool:
        config = self._Box__box_config()
        if config["box_dots"] and _has_dot_path(item):
            try:
                if dict.__contains__(self, item):
                    return True
            except TypeError:
                return False
            try:
                _get_dot_value(self, item, ignore_default=True)
                return True
            except (KeyError, BoxError):
                return False
        try:
            if dict.__contains__(self, item):
                return True
        except TypeError:
            return False
        if config["conversion_box"] and isinstance(item, str):
            return self._safe_attr(item) in config["__safe_keys"]
        return False

    def __get_default(self, item: Any, attr: bool = False) -> Any:
        config = self._Box__box_config()
        default_attr = config["default_box_attr"]
        if default_attr is NO_DEFAULT:
            default_attr = config["box_class"] or Box
        if isinstance(default_attr, type):
            try:
                if issubclass(default_attr, Box):
                    value = default_attr(**_config_kwargs(config))
                else:
                    value = default_attr()
            except TypeError:
                value = copy.deepcopy(default_attr)
        else:
            value = copy.deepcopy(default_attr)
        value = self._convert(value)
        if config["default_box_create_on_get"] and not config["frozen_box"]:
            self[item] = value
        return value

    def __dir__(self) -> list[str]:
        config = self._Box__box_config()
        return sorted(set(super().__dir__()) | set(config["__safe_keys"]))

    # ------------------------------------------------------------------
    # conventional mapping helpers
    # ------------------------------------------------------------------
    def get(self, key: Any, default: Any = None) -> Any:
        """Return a value like ``dict.get`` while honouring dotted paths.

        Missing keys must not be created as a side effect of ``get``, and
        existing ``None`` values must remain ``None`` even when a default box
        would transform them during normal item access.
        """
        try:
            return self.__getitem__(key, _ignore_default=True)
        except (KeyError, BoxError):
            return default

    def setdefault(self, key: Any, default: Any = None) -> Any:
        config = self._Box__box_config()
        if config["frozen_box"]:
            raise BoxError("Box is frozen")
        if key in self:
            return self[key]
        self[key] = default
        return self[key]

    def pop(self, key: Any, *args: Any) -> Any:
        config = self._Box__box_config()
        if config["frozen_box"]:
            raise BoxError("Box is frozen")
        try:
            value = dict.__getitem__(self, key)
        except KeyError:
            raw_key = None
            if config["conversion_box"] and isinstance(key, str):
                raw_key = config["__safe_keys"].get(self._safe_attr(key))
            if raw_key is None:
                if args:
                    return args[0]
                raise BoxKeyError(key) from None
            key = raw_key
            value = dict.__getitem__(self, key)
        self.__delitem__(key)
        return value

    def popitem(self) -> tuple[Any, Any]:
        if self._Box__box_config()["frozen_box"]:
            raise BoxError("Box is frozen")
        return dict.popitem(self)

    def clear(self) -> None:
        config = self._Box__box_config()
        if config["frozen_box"]:
            raise BoxError("Box is frozen")
        dict.clear(self)
        config["__safe_keys"].clear()

    def update(self, *args: Any, **kwargs: Any) -> None:
        config = self._Box__box_config()
        if config["frozen_box"]:
            raise BoxError("Box is frozen")
        for source in args:
            items = source.items() if hasattr(source, "items") else source
            for key, value in items:
                self[key] = value
        for key, value in kwargs.items():
            self[key] = value

    def merge_update(self, *args: Any, **kwargs: Any) -> "Box":
        """Deep-merge dictionaries and optionally extend existing lists.

        ``box_merge_lists`` accepts ``False`` (replace), ``True``/``extend``
        (append), or ``unique`` (append only values not already present).
        """
        config = self._Box__box_config()
        if config["frozen_box"]:
            raise BoxError("Box is frozen")
        merge_lists = kwargs.pop("box_merge_lists", config.get("box_merge_lists", False))
        sources = list(args) + ([kwargs] if kwargs else [])
        for source in sources:
            if not isinstance(source, Mapping):
                raise BoxTypeError("merge_update only accepts mappings")
            for key, incoming in source.items():
                key = self._convert_key(key)
                exists = key in self
                if exists and isinstance(dict.__getitem__(self, key), Mapping) and isinstance(incoming, Mapping):
                    current = dict.__getitem__(self, key)
                    if isinstance(current, Box):
                        current.merge_update(incoming, box_merge_lists=merge_lists)
                    else:
                        merged = self._convert(current)
                        merged.merge_update(incoming, box_merge_lists=merge_lists)
                        self[key] = merged
                elif exists and isinstance(dict.__getitem__(self, key), list) and isinstance(incoming, (list, tuple)):
                    current = dict.__getitem__(self, key)
                    if merge_lists in (True, "extend", "unique"):
                        for item in incoming:
                            converted = self._convert(item)
                            if merge_lists == "unique" and converted in current:
                                continue
                            current.append(converted)
                    else:
                        self[key] = incoming
                else:
                    self[key] = incoming
        return self

    # ------------------------------------------------------------------
    # merge algebra
    # ------------------------------------------------------------------
    def __add__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            raise BoxTypeError("Box can only be added to another mapping")
        result = copy.deepcopy(self)
        result.merge_update(other, box_merge_lists="extend")
        return result

    def __radd__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            raise BoxTypeError("Box can only be added to another mapping")
        result = type(self)(other, **_config_kwargs(self._Box__box_config()))
        result.merge_update(self, box_merge_lists="extend")
        return result

    def __iadd__(self, other: Any) -> "Box":
        self.merge_update(other, box_merge_lists="extend")
        return self

    def __sub__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            raise BoxTypeError("Box can only subtract another mapping")
        result = copy.deepcopy(self)
        for key in other:
            if key in result:
                result.__delitem__(key)
        return result

    def __isub__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            raise BoxTypeError("Box can only subtract another mapping")
        for key in other:
            if key in self:
                self.__delitem__(key)
        return self

    def __or__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            raise BoxTypeError("Box can only be combined with another mapping")
        result = copy.deepcopy(self)
        result.update(other)
        return result

    def __ror__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            raise BoxTypeError("Box can only be combined with another mapping")
        result = type(self)(other, **_config_kwargs(self._Box__box_config()))
        result.update(self)
        return result

    def __ior__(self, other: Any) -> "Box":
        self.update(other)
        return self

    # ------------------------------------------------------------------
    # copying / pickling
    # ------------------------------------------------------------------
    def copy(self) -> "Box":
        return copy.deepcopy(self)

    def __copy__(self) -> "Box":
        return type(self)(self.to_dict(), **_config_kwargs(self._Box__box_config()))

    def __deepcopy__(self, memo: dict[int, Any]) -> "Box":
        result = type(self)(
            copy.deepcopy(self.to_dict(), memo),
            **copy.deepcopy(_config_kwargs(self._Box__box_config()), memo),
        )
        memo[id(self)] = result
        return result

    def __reduce__(self) -> tuple:
        config = {
            key: value
            for key, value in self._Box__box_config().items()
            if not key.startswith("__")
        }
        return (_rebuild_box, (type(self), dict(self), config))

    # ------------------------------------------------------------------
    # representations and conversion
    # ------------------------------------------------------------------
    def __repr__(self) -> str:
        return f"<Box: {self.to_dict()!r}>"

    def __str__(self) -> str:
        return str(self.to_dict())

    def to_dict(self) -> dict:
        return _to_plain(self)

    def _dotted_helper(self) -> list[str]:
        return list(_get_dot_paths(self))

    # ------------------------------------------------------------------
    # serialization
    # ------------------------------------------------------------------
    def to_json(self, filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return _to_json(self, filename=filename, encoding=encoding, errors=errors, **kwargs)

    @classmethod
    def _from_loaded(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            return cls(data)
        if isinstance(data, list):
            from .box_list import BoxList

            return BoxList(data, box_class=cls)
        raise BoxTypeError(f"Cannot create a Box from {type(data).__name__}")

    @classmethod
    def from_json(cls, obj: Any = "", filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return cls._from_loaded(_from_json(obj, filename=filename, encoding=encoding, errors=errors, **kwargs))

    def to_yaml(self, filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return _to_yaml(self, filename=filename, encoding=encoding, errors=errors, **kwargs)

    @classmethod
    def from_yaml(cls, obj: Any = "", filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return cls._from_loaded(_from_yaml(obj, filename=filename, encoding=encoding, errors=errors, **kwargs))

    def to_toml(self, filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return _to_toml(self, filename=filename, encoding=encoding, errors=errors, **kwargs)

    @classmethod
    def from_toml(cls, obj: Any = "", filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return cls._from_loaded(_from_toml(obj, filename=filename, encoding=encoding, errors=errors, **kwargs))

    def to_msgpack(self, filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return _to_msgpack(self, filename=filename, encoding=encoding, errors=errors, **kwargs)

    @classmethod
    def from_msgpack(cls, obj: Any = b"", filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return cls._from_loaded(_from_msgpack(obj, filename=filename, encoding=encoding, errors=errors, **kwargs))


__all__ = [
    "Box",
    "NO_DEFAULT",
    "_camel_killer",
    "_recursive_tuples",
    "_get_dot_paths",
]
