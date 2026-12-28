"""The core enhanced dictionary implementation."""

from __future__ import annotations

import copy
import hashlib
import re
import warnings
from collections.abc import Iterable, Mapping
from keyword import iskeyword
from typing import Any, Iterator, List, Optional, Sequence, Tuple, Union

from box.box_list import (
    NO_DEFAULT,
    BoxList,
    _native_del,
    _native_get,
    _native_set,
    _parse_dot_path,
    _plain_mapping,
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
from box.exceptions import (
    BoxError,
    BoxKeyError,
    BoxTypeError,
    BoxValueError,
    _exception_cause,
)

_first_cap_re = re.compile("(.)([A-Z][a-z]+)")
_all_cap_re = re.compile("([a-z0-9])([A-Z])")


def _camel_killer(attr: Any) -> str:
    """Convert CamelCase text to snake_case, preserving existing underscores."""

    attr = str(attr)
    first = _first_cap_re.sub(r"\1_\2", attr)
    return _all_cap_re.sub(r"\1_\2", first).lower()


def _get_dot_paths(bx: Any, current: str = "") -> Iterator[str]:
    """Yield all end-node paths in a Box in ``box_dots`` format."""

    def handle_dicts(sub_bx: Mapping[Any, Any], paths: str = "") -> Iterator[str]:
        for key, value in sub_bx.items():
            path = f"{paths}.{key}" if paths else str(key)
            yield path
            if isinstance(value, dict):
                yield from handle_dicts(value, path)
            elif isinstance(value, list):
                yield from handle_lists(value, path)

    def handle_lists(bx_list: Sequence[Any], paths: str = "") -> Iterator[str]:
        for index, value in enumerate(bx_list):
            path = f"{paths}[{index}]"
            yield path
            if isinstance(value, list):
                yield from handle_lists(value, path)
            if isinstance(value, dict):
                yield from handle_dicts(value, path)

    yield from handle_dicts(bx, current)


def _recursive_tuples(
    iterable: Iterable[Any],
    box_class: type,
    recreate_tuples: bool = False,
    **kwargs: Any,
) -> tuple:
    """Convert dicts/lists nested in a tuple while keeping tuple semantics."""

    output: List[Any] = []
    for item in iterable:
        if isinstance(item, dict):
            output.append(box_class(item, **kwargs))
        elif isinstance(item, list) or (recreate_tuples and isinstance(item, tuple)):
            output.append(_recursive_tuples(item, box_class, recreate_tuples, **kwargs))
        else:
            output.append(item)
    return tuple(output)


class Box(dict):
    """A dict subclass with recursive conversion and attribute-style access."""

    _box_config: dict = {}
    _protected_keys = [
        "to_dict",
        "to_json",
        "from_json",
        "to_yaml",
        "from_yaml",
        "to_toml",
        "from_toml",
        "to_msgpack",
        "from_msgpack",
        "from_dict",
        "keys",
        "values",
        "items",
        "get",
        "copy",
        "update",
        "merge_update",
        "pop",
        "popitem",
        "setdefault",
        "clear",
        "fromkeys",
        "_safe_attr",
        "_box_config",
        "__getattr__",
        "__setattr__",
        "__getitem__",
        "__setitem__",
        "__delitem__",
        "__contains__",
        "__iter__",
        "__len__",
        "__repr__",
        "__str__",
        "__hash__",
        "__dir__",
        "__getstate__",
        "__setstate__",
    ]

    def __new__(cls, *args: Any, **kwargs: Any) -> "Box":
        # ``box_class`` is unique among constructor arguments: it changes the
        # actual type of the object returned by Box(...).  The remaining config
        # and data are applied by __init__.
        if cls.__name__ != "Box" or kwargs.get("box_class") is None:
            return super().__new__(cls)
        box_class = kwargs.pop("box_class")
        if not isinstance(box_class, type) or not issubclass(box_class, dict):
            raise BoxTypeError("box_class must be a subclass of dict")
        return super().__new__(box_class)

    def __init__(
        self,
        *args: Any,
        default_box: bool = False,
        default_box_attr: Any = NO_DEFAULT,
        default_box_none_transform: bool = True,
        default_box_create_on_get: bool = True,
        frozen_box: bool = False,
        camel_killer_box: bool = False,
        conversion_box: bool = True,
        modify_tuples_box: bool = False,
        box_safe_prefix: str = "x",
        box_duplicates: str = "ignore",
        box_intact_types: Tuple[type, ...] = (),
        box_recast: Optional[dict] = None,
        box_dots: bool = False,
        box_class: Optional[type] = None,
        box_namespace: Tuple[str, ...] = (),
        **kwargs: Any,
    ) -> None:
        dict.__init__(self)
        if box_duplicates not in ("ignore", "warn", "error"):
            raise BoxValueError("box_duplicates must be one of 'ignore', 'warn' or 'error'")

        actual_box_class = box_class or self.__class__
        # When a subclass (SBox, ConfigBox, etc.) is created, its own type is a
        # better default than the generic Box class.
        if actual_box_class is Box and self.__class__ is not Box:
            actual_box_class = self.__class__

        self._box_config = {
            "default_box": default_box,
            "default_box_attr": default_box_attr,
            "default_box_none_transform": default_box_none_transform,
            "default_box_create_on_get": default_box_create_on_get,
            "conversion_box": conversion_box,
            "frozen_box": frozen_box,
            "camel_killer_box": camel_killer_box,
            "box_safe_prefix": box_safe_prefix,
            "box_duplicates": box_duplicates,
            "box_intact_types": (
                (box_intact_types,) if isinstance(box_intact_types, type) else tuple(box_intact_types)
            ) if box_intact_types else (),
            "box_recast": box_recast,
            "box_dots": box_dots,
            "box_class": actual_box_class,
            "box_namespace": (
                (box_namespace,) if isinstance(box_namespace, str) else tuple(box_namespace)
            ) if box_namespace else (),
            "modify_tuples_box": modify_tuples_box,
            "__safe_keys": {},
            "__created": False,
            "__hash": None,
        }

        if len(args) > 1:
            raise BoxTypeError(f"Box expected at most 1 argument, got {len(args)}")
        if args:
            if args[0] is None:
                raise BoxTypeError("Box cannot be created from None")
            self.update(args[0])
        if kwargs:
            self.update(kwargs)
        self._box_config["__created"] = True

    # ------------------------------------------------------------------
    # Configuration helpers
    # ------------------------------------------------------------------
    def __box_config(self) -> dict:
        return {key: value for key, value in self._box_config.items() if not key.startswith("__")}

    def _public_config(self) -> dict:
        return self.__box_config()

    def _assert_mutable(self) -> None:
        if self._box_config.get("frozen_box") and self._box_config.get("__created"):
            raise BoxError("Box is frozen")

    def _convert(self, value: Any) -> Any:
        """Recursively convert mappings and lists into Box-like objects."""

        intact_types = self._box_config.get("box_intact_types") or ()
        if intact_types and isinstance(value, intact_types):
            return value
        if value is self:
            return value

        if isinstance(value, dict):
            box_class = self._box_config["box_class"]
            if (
                isinstance(value, box_class)
                and hasattr(value, "_public_config")
                and value._public_config() == self.__box_config()
            ):
                return value
            if hasattr(box_class, "_box_config"):
                return box_class(value, **self.__box_config())
            # A non-Box dict subclass does not understand Box configuration.
            return box_class(value)

        if isinstance(value, list):
            if (
                isinstance(value, BoxList)
                and hasattr(value, "_public_config")
                and value._public_config() == self.__box_config()
            ):
                return value
            return BoxList(value, **self.__box_config())

        if isinstance(value, tuple) and self._box_config.get("modify_tuples_box"):
            tuple_config = self.__box_config()
            tuple_config.pop("box_class", None)
            return _recursive_tuples(
                value,
                self._box_config["box_class"],
                recreate_tuples=True,
                **tuple_config,
            )
        return value

    def _recast(self, key: Any, value: Any) -> Any:
        recast = self._box_config.get("box_recast")
        if not recast or key not in recast:
            return value
        target = recast[key]
        if not callable(target):
            return value
        if isinstance(value, target) and not (target is bool and isinstance(value, str)):
            return value
        try:
            if target is bool and isinstance(value, str):
                lowered = value.strip().lower()
                if lowered in ("y", "yes", "true", "t", "on", "1"):
                    return True
                if lowered in ("n", "no", "false", "f", "off", "0", ""):
                    return False
                raise ValueError(f"{value!r} is not a boolean value")
            return target(value)
        except (TypeError, ValueError) as err:
            raise BoxTypeError(
                f"Unable to convert key {key!r} value {value!r} using {target!r}: {err}"
            ) from err

    def _safe_attr(self, attr: Any) -> str:
        """Convert a key into something that is accessible as an attribute."""

        if isinstance(attr, str):
            # By assuming most people are using string first we get substantial speed ups
            if attr.isidentifier() and not iskeyword(attr):
                return attr

        if isinstance(attr, tuple):
            attr = "_".join([str(x) for x in attr])

        attr = attr.decode("utf-8", "ignore") if isinstance(attr, bytes) else str(attr)
        if self._box_config["camel_killer_box"]:
            attr = _camel_killer(attr)

        if attr.isidentifier() and not iskeyword(attr):
            return attr

        if sum(
            1
            for character in attr
            if character.isidentifier() and not iskeyword(character)
        ) == 0:
            attr = f'{self._box_config["box_safe_prefix"]}{attr}'
            if attr.isidentifier() and not iskeyword(attr):
                return attr

        out: List[str] = []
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

        out_string = "".join(out)[: last_safe + 1]

        try:
            int(out_string[0])
        except (ValueError, IndexError):
            pass
        else:
            out_string = f'{self._box_config["box_safe_prefix"]}{out_string}'

        if iskeyword(out_string):
            out_string = f'{self._box_config["box_safe_prefix"]}{out_string}'

        return out_string

    def _normalize_key(self, key: Any) -> Any:
        if self._box_config.get("camel_killer_box") and isinstance(key, str):
            return _camel_killer(key)
        return key

    def _resolve_safe_key(self, key: Any) -> Any:
        if (
            isinstance(key, str)
            and self._box_config.get("conversion_box")
            and not dict.__contains__(self, key)
        ):
            original = self._box_config.get("__safe_keys", {}).get(key)
            if original is not None and dict.__contains__(self, original):
                return original
        return key

    def _register_safe_key(self, key: Any, safe_key: str) -> None:
        if not isinstance(key, str) or not self._box_config.get("conversion_box"):
            return
        safe_keys = self._box_config["__safe_keys"]
        previous = safe_keys.get(safe_key)
        collision = previous is not None and previous != key
        # A direct identifier can also collide with an existing mapped safe key.
        if safe_key == key and safe_key in safe_keys and safe_keys[safe_key] != key:
            collision = True
        # The opposite insertion order is equally ambiguous: an unsafe key's
        # safe name may already exist as a literal key.
        if safe_key != key and dict.__contains__(self, safe_key):
            collision = True
            previous = safe_key

        if collision and self._box_config["box_duplicates"] != "ignore":
            message = (
                f"Duplicate conversion key: {safe_key!r} maps to both "
                f"{previous!r} and {key!r}"
            )
            if self._box_config["box_duplicates"] == "error":
                raise BoxError(message)
            warnings.warn(message, UserWarning, stacklevel=3)

        if collision:
            # The direct key wins for attribute access.  Keeping the stale
            # mapping would make the safe-name lookup surprising.
            if safe_key == key:
                safe_keys.pop(safe_key, None)
                return
        if safe_key != key:
            safe_keys[safe_key] = key

    # ------------------------------------------------------------------
    # Attribute access
    # ------------------------------------------------------------------
    def __getattr__(self, item: str) -> Any:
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
                    raise BoxKeyError(
                        f"{item}: Does not exist and internal methods are never defaulted"
                    )
                return self.__get_default(item, attr=True)
            raise BoxKeyError(str(err)) from _exception_cause(err)
        return value

    def __setattr__(self, key: str, value: Any) -> None:
        if key == "_box_config":
            object.__setattr__(self, key, value)
            return
        self._assert_mutable()
        if key in self._protected_keys:
            raise BoxKeyError(f'Key name "{key}" is protected')
        # A few Python protocols (pickle, copy) set private attributes before
        # __init__ has had a chance to run.  Those must remain real attributes.
        if key.startswith("__") and key.endswith("__"):
            object.__setattr__(self, key, value)
            return
        self.__setitem__(key, value)

    def __delattr__(self, item: str) -> None:
        if item == "_box_config":
            raise BoxError("_box_config cannot be deleted")
        try:
            self.__delitem__(item)
        except KeyError as err:
            raise BoxKeyError(str(err)) from _exception_cause(err)

    def __dir__(self) -> List[str]:
        names = set(super().__dir__())
        names.update(
            key for key in self.keys() if isinstance(key, str) and key.isidentifier()
        )
        names.update(self._box_config.get("__safe_keys", {}).keys())
        return sorted(names)

    # ------------------------------------------------------------------
    # Item access
    # ------------------------------------------------------------------
    def __getitem__(self, item: Any, _ignore_default: bool = False) -> Any:
        if self._box_config.get("box_dots") and isinstance(item, str) and (
            "." in item or "[" in item
        ):
            return self._get_dotted(item, _ignore_default=_ignore_default)

        try:
            value = dict.__getitem__(self, item)
        except KeyError as err:
            if item == "_box_config":
                raise BoxKeyError("_box_config key must exist", key=item) from _exception_cause(err)
            # A safe-name lookup allows box["some_safe_name"] to find a key
            # stored under a non-identifier original.
            if self._box_config.get("conversion_box") and isinstance(item, str):
                safe_keys = self._box_config["__safe_keys"]
                if item in safe_keys and safe_keys[item] != item:
                    try:
                        return dict.__getitem__(self, safe_keys[item])
                    except KeyError:
                        pass
            if self._box_config.get("default_box") and not _ignore_default:
                return self.__get_default(item)
            raise BoxKeyError(str(err), key=item) from _exception_cause(err)
        except TypeError as err:
            raise BoxKeyError(str(err), key=item) from _exception_cause(err)

        if (
            value is None
            and self._box_config.get("default_box")
            and self._box_config.get("default_box_none_transform")
        ):
            return self.__get_default(item)
        return value

    def __setitem__(self, key: Any, value: Any) -> None:
        # Pickle/dict restoration can call __setitem__ before __setstate__ has
        # installed _box_config.  In that phase behave like a plain dict.
        if "_box_config" not in self.__dict__:
            dict.__setitem__(self, key, value)
            return
        self._assert_mutable()
        key = self._normalize_key(key)

        if self._box_config.get("box_dots") and isinstance(key, str) and (
            "." in key or "[" in key
        ):
            self._set_dotted(key, value)
            return

        if (
            isinstance(key, str)
            and self._box_config.get("conversion_box")
            and key != "_box_config"
        ):
            safe_key = self._safe_attr(key)
            self._register_safe_key(key, safe_key)

        value = self._recast(key, value)
        value = self._convert(value)
        dict.__setitem__(self, key, value)
        self._box_config["__hash"] = None

    def __delitem__(self, key: Any) -> None:
        self._assert_mutable()
        key = self._normalize_key(key)
        if self._box_config.get("box_dots") and isinstance(key, str) and (
            "." in key or "[" in key
        ):
            try:
                self._del_dotted(key)
            except (KeyError, IndexError, TypeError) as err:
                raise BoxKeyError(str(err), key=key) from _exception_cause(err)
            return
        key = self._resolve_safe_key(key)
        try:
            dict.__delitem__(self, key)
        except KeyError as err:
            raise BoxKeyError(str(err), key=key) from _exception_cause(err)
        self._box_config["__hash"] = None

    def __contains__(self, item: Any) -> bool:
        if self._box_config.get("box_dots") and isinstance(item, str) and (
            "." in item or "[" in item
        ):
            try:
                self._get_dotted(item, _ignore_default=True)
                return True
            except (BoxKeyError, KeyError, IndexError, TypeError):
                return False
        return dict.__contains__(self, self._resolve_safe_key(item))

    # ------------------------------------------------------------------
    # Dotted helpers
    # ------------------------------------------------------------------
    def _get_dotted(self, path: str, _ignore_default: bool = False) -> Any:
        tokens = _parse_dot_path(path)
        current: Any = self

        for position, token in enumerate(tokens):
            try:
                if isinstance(current, Box):
                    parent = current
                    try:
                        current = dict.__getitem__(parent, token) if isinstance(token, str) else parent[token]
                        if (
                            current is None
                            and parent._box_config.get("default_box")
                            and parent._box_config.get("default_box_none_transform")
                        ):
                            current = parent.__get_default(token)
                    except (KeyError, IndexError, TypeError):
                        if _ignore_default:
                            raise
                        safe_keys = parent._box_config.get("__safe_keys", {})
                        safe_source = safe_keys.get(token) if isinstance(token, str) else None
                        if safe_source is not None and dict.__contains__(parent, safe_source):
                            current = dict.__getitem__(parent, safe_source)
                        elif parent._box_config.get("default_box"):
                            # Use the public default machinery so nested
                            # default boxes honor default_box_attr.
                            current = parent.__get_default(token)
                        else:
                            raise
                elif isinstance(current, BoxList):
                    current = _native_get(current, token)
                else:
                    current = _native_get(current, token)
            except (KeyError, IndexError, TypeError) as err:
                # A numeric first segment is also accepted for BoxList-style
                # paths used against a mapping with numeric keys.
                raise BoxKeyError(
                    f"Key {token!r} not found in dotted path {path!r}", key=token
                ) from err
        return current

    def _make_path_child(self, next_token: Union[str, int]) -> Any:
        if isinstance(next_token, int):
            return BoxList([], **self.__box_config())
        return self._box_config["box_class"](**self.__box_config())

    def _set_dotted(self, path: str, value: Any) -> None:
        tokens = _parse_dot_path(path)
        current: Any = self
        for position, token in enumerate(tokens[:-1]):
            next_token = tokens[position + 1]
            child: Any = None
            missing = False
            if isinstance(current, Box):
                try:
                    child = dict.__getitem__(current, token) if isinstance(token, str) else current[token]
                except (KeyError, IndexError, TypeError):
                    missing = True
            elif isinstance(current, BoxList):
                try:
                    child = _native_get(current, token)
                except (KeyError, IndexError, TypeError):
                    missing = True
            elif isinstance(current, dict):
                try:
                    child = _native_get(current, token)
                except (KeyError, IndexError, TypeError):
                    missing = True
            elif isinstance(current, list):
                try:
                    child = current[token]  # type: ignore[index]
                except (KeyError, IndexError, TypeError):
                    missing = True
            else:
                raise BoxKeyError(
                    f"Unable to traverse {token!r} in dotted path {path!r}"
                )

            if missing:
                if isinstance(current, BoxList) and isinstance(token, int):
                    current._extend_to_index(token)
                    child = None
                elif isinstance(current, list) and isinstance(token, int):
                    if not self._box_config.get("default_box"):
                        raise IndexError("list assignment index out of range")
                    while len(current) <= token:
                        current.append(self._make_path_child(next_token))
                    child = None
                elif isinstance(current, dict):
                    child = None
                else:
                    raise BoxKeyError(
                        f"Key {token!r} not found in dotted path {path!r}"
                    )

            if child is None:
                child = self._make_path_child(next_token)
                if isinstance(current, BoxList) and isinstance(token, int):
                    current._extend_to_index(token)
                    list.__setitem__(current, token, child)
                elif isinstance(current, list) and isinstance(token, int):
                    if token < len(current):
                        current[token] = child
                    else:
                        current.append(child)
                elif isinstance(current, Box):
                    current.__setitem__(token, child)
                else:
                    _native_set(current, token, child)
            current = child

        final = tokens[-1]
        if isinstance(current, Box):
            current.__setitem__(final, value)
        elif isinstance(current, BoxList):
            if isinstance(final, str):
                try:
                    final = int(final)
                except ValueError:
                    raise BoxTypeError("BoxList dotted assignment requires an integer index")
            current._assert_mutable()
            current._extend_to_index(final)
            list.__setitem__(current, final, current._convert(value))
        elif isinstance(current, list):
            if not isinstance(final, int):
                raise BoxTypeError("List dotted assignment requires an integer index")
            if final >= len(current):
                if not self._box_config.get("default_box"):
                    raise IndexError("list assignment index out of range")
                while len(current) <= final:
                    current.append(self._make_path_child(final))
            current[final] = self._convert(value)
        else:
            _native_set(current, final, self._convert(value))
        self._box_config["__hash"] = None

    def _del_dotted(self, path: str) -> None:
        tokens = _parse_dot_path(path)
        current: Any = self
        for token in tokens[:-1]:
            if isinstance(current, Box):
                current = dict.__getitem__(current, token) if isinstance(token, str) else current[token]
            else:
                current = _native_get(current, token)
        final = tokens[-1]
        if isinstance(current, Box):
            current.__delitem__(final)
        else:
            _native_del(current, final)
        self._box_config["__hash"] = None

    # ------------------------------------------------------------------
    # Default box support
    # ------------------------------------------------------------------
    def __get_default(self, item: Any, attr: bool = False) -> Any:
        default_value = self._box_config.get("default_box_attr", NO_DEFAULT)

        if default_value is NO_DEFAULT:
            if attr and isinstance(item, str) and item.endswith("_list"):
                # A useful convenience used by the upstream library: missing
                # attributes ending in ``_list`` start life as a BoxList.
                return BoxList([], **self.__box_config())
            default_value = self._box_config["box_class"](**self.__box_config())

        elif isinstance(default_value, dict):
            default_value = self._box_config["box_class"](
                copy.deepcopy(default_value), **self.__box_config()
            )
        elif isinstance(default_value, list):
            default_value = BoxList(copy.deepcopy(default_value), **self.__box_config())
        elif isinstance(default_value, type):
            # Box subclasses should inherit the current box configuration so
            # that default_box=True remains recursive all the way down.
            if issubclass(default_value, Box):
                default_value = default_value(**self.__box_config())
            elif issubclass(default_value, BoxList):
                default_value = default_value([], **self.__box_config())
            else:
                try:
                    default_value = default_value()
                except TypeError:
                    default_value = copy.deepcopy(default_value)
        elif callable(default_value):
            try:
                default_value = default_value()
            except TypeError:
                default_value = copy.deepcopy(default_value)
        else:
            default_value = copy.deepcopy(default_value)

        if self._box_config.get("default_box_create_on_get", True):
            if not self._box_config.get("frozen_box"):
                if (
                    isinstance(item, str)
                    and self._box_config.get("conversion_box")
                    and item != "_box_config"
                ):
                    self._register_safe_key(item, self._safe_attr(item))
                dict.__setitem__(self, item, default_value)
                self._box_config["__hash"] = None
        return default_value

    # ------------------------------------------------------------------
    # Dictionary methods
    # ------------------------------------------------------------------
    def get(self, key: Any, default: Any = None) -> Any:
        # Honor an explicit non-None default without creating a default-box
        # entry.  With no explicit default, ordinary Box access semantics apply
        # (including default_box and box_dots).
        if default is not None:
            try:
                if self._box_config.get("box_dots") and isinstance(key, str) and (
                    "." in key or "[" in key
                ):
                    return self._get_dotted(key, _ignore_default=True)
                if isinstance(key, str) and self._box_config.get("conversion_box"):
                    safe_keys = self._box_config.get("__safe_keys", {})
                    if not dict.__contains__(self, key) and key in safe_keys:
                        key = safe_keys[key]
                if dict.__contains__(self, key):
                    return dict.__getitem__(self, key)
            except (KeyError, IndexError, TypeError, BoxKeyError):
                pass
            return default
        try:
            return self.__getitem__(key)
        except (KeyError, BoxKeyError):
            return default

    def setdefault(self, key: Any, default: Any = None) -> Any:
        self._assert_mutable()
        normalized = self._normalize_key(key)
        if self._box_config.get("box_dots") and isinstance(normalized, str) and (
            "." in normalized or "[" in normalized
        ):
            try:
                return self._get_dotted(normalized, _ignore_default=True)
            except (KeyError, BoxKeyError):
                self._set_dotted(normalized, default)
                return self._get_dotted(normalized, _ignore_default=True)
        normalized = self._resolve_safe_key(normalized)
        if dict.__contains__(self, normalized):
            return dict.__getitem__(self, normalized)
        self.__setitem__(normalized, default)
        return dict.__getitem__(self, normalized)

    def pop(self, key: Any, *args: Any) -> Any:
        self._assert_mutable()
        if len(args) > 1:
            raise BoxTypeError("pop expected at most 2 arguments")
        normalized = self._normalize_key(key)
        if self._box_config.get("box_dots") and isinstance(normalized, str) and (
            "." in normalized or "[" in normalized
        ):
            try:
                value = self._get_dotted(normalized, _ignore_default=True)
            except (KeyError, BoxKeyError):
                if args:
                    return args[0]
                raise BoxKeyError(f"Key {key!r} not found", key=key)
            self._del_dotted(normalized)
            return value
        normalized = self._resolve_safe_key(normalized)
        try:
            return dict.pop(self, normalized)
        except KeyError:
            if args:
                return args[0]
            raise BoxKeyError(f"Key {key!r} not found", key=key)

    def popitem(self) -> Tuple[Any, Any]:
        self._assert_mutable()
        try:
            return dict.popitem(self)
        except KeyError as err:
            raise BoxKeyError(str(err)) from _exception_cause(err)

    def clear(self) -> None:
        self._assert_mutable()
        dict.clear(self)
        self._box_config["__safe_keys"].clear()
        self._box_config["__hash"] = None

    def update(self, __m: Any = None, **kwargs: Any) -> None:
        self._assert_mutable()
        if __m is not None:
            if hasattr(__m, "keys"):
                for key in __m.keys():
                    self.__setitem__(key, __m[key])
            else:
                try:
                    iterator = iter(__m)
                except TypeError as err:
                    raise BoxTypeError(
                        f"Box update expected a mapping or iterable, got {type(__m).__name__}"
                    ) from err
                for key, value in iterator:
                    self.__setitem__(key, value)
        for key, value in kwargs.items():
            self.__setitem__(key, value)

    def merge_update(self, __m: Any = None, **kwargs: Any) -> None:
        """Recursively merge mappings and optionally lists into this Box."""

        self._assert_mutable()
        merge_lists = kwargs.pop("box_merge_lists", False)
        if merge_lists is True:
            merge_lists = "extend"
        if __m is not None:
            if hasattr(__m, "keys"):
                items = ((key, __m[key]) for key in __m.keys())
            else:
                items = iter(__m)
            for key, value in items:
                self._merge_one(key, value, merge_lists)
        for key, value in kwargs.items():
            self._merge_one(key, value, merge_lists)

    def _merge_one(self, key: Any, value: Any, merge_lists: Any) -> None:
        normalized = self._resolve_safe_key(self._normalize_key(key))
        exists = dict.__contains__(self, normalized)
        existing = dict.__getitem__(self, normalized) if exists else None
        if exists and isinstance(existing, dict) and isinstance(value, Mapping):
            if isinstance(existing, Box):
                existing.merge_update(value, box_merge_lists=merge_lists)
            else:
                existing.update(value)
        elif exists and isinstance(existing, list) and isinstance(value, (list, tuple)):
            if merge_lists == "extend":
                if isinstance(existing, BoxList):
                    existing.extend(value)
                else:
                    existing.extend(value)
            elif merge_lists == "unique":
                for item in value:
                    if item not in existing:
                        if isinstance(existing, BoxList):
                            existing.append(item)
                        else:
                            existing.append(self._convert(item))
            else:
                self.__setitem__(normalized, value)
        else:
            self.__setitem__(normalized, value)

    # ------------------------------------------------------------------
    # Copying, comparison and hashing
    # ------------------------------------------------------------------
    def copy(self) -> "Box":
        new_box = self._box_config["box_class"](**self.__box_config())
        # Copying a frozen box must work even though normal assignment is
        # forbidden.  Values are already converted, so a direct dict write is
        # both safe and equivalent to a shallow copy.
        for key, value in self.items():
            dict.__setitem__(new_box, key, value)
        new_box._box_config["__safe_keys"] = dict(
            self._box_config.get("__safe_keys", {})
        )
        new_box._box_config["__hash"] = self._box_config.get("__hash")
        return new_box

    def __copy__(self) -> "Box":
        return self.copy()

    def __deepcopy__(self, memo: Optional[dict] = None) -> "Box":
        memo = {} if memo is None else memo
        if id(self) in memo:
            return memo[id(self)]
        new_box = self._box_config["box_class"](**self.__box_config())
        memo[id(self)] = new_box
        for key, value in self.items():
            dict.__setitem__(new_box, key, copy.deepcopy(value, memo))
        new_box._box_config["__safe_keys"] = copy.deepcopy(
            self._box_config.get("__safe_keys", {}), memo
        )
        return new_box

    def __hash__(self) -> int:
        if not self._box_config.get("frozen_box"):
            raise BoxError("Box is not frozen")
        cached = self._box_config.get("__hash")
        if cached is not None:
            return cached

        def make_hashable(value: Any) -> Any:
            if isinstance(value, dict):
                return tuple(
                    sorted(
                        ((make_hashable(key), make_hashable(child)) for key, child in value.items()),
                        key=repr,
                    )
                )
            if isinstance(value, list):
                return tuple(make_hashable(child) for child in value)
            if isinstance(value, tuple):
                return tuple(make_hashable(child) for child in value)
            if isinstance(value, set):
                return frozenset(make_hashable(child) for child in value)
            try:
                hash(value)
            except TypeError:
                return repr(value)
            return value

        digest = hashlib.sha256(repr(make_hashable(self)).encode("utf-8")).hexdigest()
        result = int(digest[:16], 16)
        self._box_config["__hash"] = result
        return result

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({dict.__repr__(self)})"

    # ------------------------------------------------------------------
    # Operators
    # ------------------------------------------------------------------
    def __add__(self, other: Any) -> "Box":
        if isinstance(other, Mapping):
            if self._box_config.get("frozen_box"):
                return self._frozen_operator_copy(other, operation="merge")
            new_box = self.copy()
            new_box.merge_update(other)
            return new_box
        if isinstance(other, (list, tuple, set)):
            if self._box_config.get("frozen_box"):
                return self._frozen_operator_copy(other, operation="add_keys")
            new_box = self.copy()
            for key in other:
                new_box.__setitem__(key, None)
            return new_box
        raise BoxTypeError("Box can only be added to a mapping or iterable of keys")

    def _frozen_operator_copy(self, other: Any, operation: str) -> "Box":
        config = self.__box_config()
        mutable_config = dict(config)
        mutable_config["frozen_box"] = False
        working = self._box_config["box_class"](self.to_dict(), **mutable_config)
        if operation == "merge":
            working.merge_update(other)
        elif operation == "add_keys":
            for key in other:
                working[key] = None
        return self._box_config["box_class"](working.to_dict(), **config)

    def __iadd__(self, other: Any) -> "Box":
        if isinstance(other, Mapping):
            self.merge_update(other)
            return self
        if isinstance(other, (list, tuple, set)):
            for key in other:
                self.__setitem__(key, None)
            return self
        raise BoxTypeError("Box can only be added to a mapping or iterable of keys")

    def __sub__(self, other: Any) -> "Box":
        if self._box_config.get("frozen_box"):
            config = self.__box_config()
            mutable_config = dict(config)
            mutable_config["frozen_box"] = False
            working = self._box_config["box_class"](self.to_dict(), **mutable_config)
            if isinstance(other, Mapping):
                for key in other:
                    if key in working:
                        del working[key]
            elif isinstance(other, (list, tuple, set)):
                for key in other:
                    if key in working:
                        del working[key]
            else:
                raise BoxTypeError("Box can only subtract a mapping or iterable of keys")
            return self._box_config["box_class"](working.to_dict(), **config)
        new_box = self.copy()
        if isinstance(other, Mapping):
            for key, value in other.items():
                normalized = new_box._normalize_key(key)
                if not dict.__contains__(new_box, normalized):
                    continue
                existing = dict.__getitem__(new_box, normalized)
                if isinstance(existing, dict) and isinstance(value, Mapping):
                    existing_result = Box(existing, **new_box.__box_config()) - value
                    if existing_result:
                        new_box.__setitem__(normalized, existing_result)
                    else:
                        new_box.__delitem__(normalized)
                else:
                    new_box.__delitem__(normalized)
        elif isinstance(other, (list, tuple, set)):
            for key in other:
                normalized = new_box._normalize_key(key)
                if dict.__contains__(new_box, normalized):
                    new_box.__delitem__(normalized)
        else:
            raise BoxTypeError("Box can only subtract a mapping or iterable of keys")
        return new_box

    def __or__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            return NotImplemented
        if self._box_config.get("frozen_box"):
            combined = dict(self.to_dict())
            combined.update(other)
            return self._box_config["box_class"](combined, **self.__box_config())
        new_box = self.copy()
        for key, value in other.items():
            new_box[key] = value
        return new_box

    def __ror__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            return NotImplemented
        combined = dict(other)
        combined.update(self.to_dict())
        return self._box_config["box_class"](combined, **self.__box_config())

    def __ior__(self, other: Any) -> "Box":
        if not isinstance(other, Mapping):
            return NotImplemented
        self.update(other)
        return self

    # ------------------------------------------------------------------
    # Conversion and serialization
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Recursively convert this Box and nested values to plain Python."""

        return _plain_mapping(self)

    @classmethod
    def from_dict(cls, data: Mapping[Any, Any], **kwargs: Any) -> "Box":
        return cls(data, **kwargs)

    @classmethod
    def from_json(
        cls,
        json_string: Optional[Union[str, bytes]] = None,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "Box":
        data = _from_json(json_string, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_json(
        self,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **json_kwargs: Any,
    ) -> Optional[str]:
        return _to_json(self.to_dict(), filename, encoding, errors, **json_kwargs)

    @classmethod
    def from_yaml(
        cls,
        yaml_string: Optional[Union[str, bytes]] = None,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "Box":
        data = _from_yaml(yaml_string, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_yaml(
        self,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **yaml_kwargs: Any,
    ) -> Optional[str]:
        return _to_yaml(self.to_dict(), filename, encoding, errors, **yaml_kwargs)

    @classmethod
    def from_toml(
        cls,
        toml_string: Optional[Union[str, bytes]] = None,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "Box":
        data = _from_toml(toml_string, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_toml(
        self,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **toml_kwargs: Any,
    ) -> Optional[str]:
        return _to_toml(self.to_dict(), filename, encoding, errors, **toml_kwargs)

    @classmethod
    def from_msgpack(
        cls,
        msgpack_bytes: Optional[bytes] = None,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "Box":
        data = _from_msgpack(msgpack_bytes, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_msgpack(
        self,
        filename: Optional[Any] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **msgpack_kwargs: Any,
    ) -> Optional[bytes]:
        return _to_msgpack(self.to_dict(), filename, encoding, errors, **msgpack_kwargs)

    # ------------------------------------------------------------------
    # Pickling
    # ------------------------------------------------------------------
    def __getstate__(self) -> Tuple[dict, dict]:
        return self.to_dict(), self._box_config

    def __setstate__(self, state: Tuple[dict, dict]) -> None:
        values, config = state
        object.__setattr__(self, "_box_config", config)
        dict.clear(self)
        for key, value in values.items():
            dict.__setitem__(self, key, self._convert(value))
        self._box_config["__created"] = True


__all__ = [
    "Box",
    "NO_DEFAULT",
    "_camel_killer",
    "_get_dot_paths",
    "_recursive_tuples",
]
