"""Enhanced list implementation used by :mod:`box`."""

from __future__ import annotations

import copy
import csv
import io
from pathlib import Path
from typing import Any, BinaryIO, Iterable, Iterator, List, Mapping, Optional, Sequence, TextIO, Tuple, Union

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
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError

# The sentinel is shared with Box.  Box imports it from this module in order to
# avoid a module import cycle.  A tiny singleton class (rather than bare
# object()) keeps identity stable through pickle/copy operations.
class _NoDefaultType:
    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return "NO_DEFAULT"

    def __reduce__(self) -> tuple:
        return (_restore_no_default, ())


def _restore_no_default() -> "_NoDefaultType":
    return NO_DEFAULT


NO_DEFAULT = _NoDefaultType()


def _parse_dot_path(path: str) -> List[Union[str, int]]:
    """Turn ``a.b[0].c`` into ``['a', 'b', 0, 'c']``."""

    tokens: List[Union[str, int]] = []
    index = 0
    length = len(path)
    while index < length:
        char = path[index]
        if char == ".":
            index += 1
            continue
        if char == "[":
            end = path.find("]", index + 1)
            if end == -1:
                raise BoxKeyError(f"Malformed box dot path: {path!r}")
            raw = path[index + 1 : end].strip()
            if (raw.startswith("'") and raw.endswith("'")) or (
                raw.startswith('"') and raw.endswith('"')
            ):
                tokens.append(raw[1:-1])
            else:
                try:
                    tokens.append(int(raw))
                except ValueError:
                    tokens.append(raw)
            index = end + 1
            continue
        end = index
        while end < length and path[end] not in ".[":
            end += 1
        token = path[index:end]
        if token:
            tokens.append(token)
        index = end
    if not tokens:
        raise BoxKeyError(f"Empty box dot path: {path!r}")
    return tokens


def _native_get(container: Any, token: Union[str, int]) -> Any:
    if isinstance(token, int):
        return container[token]
    if isinstance(container, Mapping):
        return dict.__getitem__(container, token) if isinstance(container, dict) else container[token]
    return container[token]


def _native_set(container: Any, token: Union[str, int], value: Any) -> None:
    if isinstance(token, int):
        container[token] = value
    elif isinstance(container, dict):
        dict.__setitem__(container, token, value)
    else:
        container[token] = value


def _native_del(container: Any, token: Union[str, int]) -> None:
    if isinstance(token, int):
        del container[token]
    elif isinstance(container, dict):
        dict.__delitem__(container, token)
    else:
        del container[token]


class BoxList(list):
    """A list subclass that recursively converts mappings to Box objects.

    It behaves like a normal list while also offering the serialization helpers
    available on :class:`box.Box`.  When ``box_dots=True`` (or when a string is
    explicitly used) nested values can be reached with paths such as
    ``" [0].user.name "``.
    """

    _box_config: dict
    _protected_keys = [
        "to_list",
        "to_json",
        "to_yaml",
        "to_toml",
        "to_msgpack",
        "to_csv",
        "from_json",
        "from_yaml",
        "from_toml",
        "from_msgpack",
        "from_csv",
        "append",
        "extend",
        "insert",
        "remove",
        "pop",
        "clear",
        "sort",
        "reverse",
        "copy",
    ]

    def __init__(
        self,
        iterable: Optional[Iterable[Any]] = None,
        box_class: Any = None,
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
        box_namespace: Tuple[str, ...] = (),
        **kwargs: Any,
    ) -> None:
        # ``box_class`` and the other configuration arguments are consumed by
        # BoxList itself; remaining keywords are reserved for compatibility.
        list.__init__(self)
        if box_duplicates not in ("ignore", "warn", "error"):
            raise BoxValueError("box_duplicates must be one of 'ignore', 'warn' or 'error'")
        if box_class is None:
            from box.box import Box

            box_class = Box
        if not isinstance(box_class, type) or not issubclass(box_class, dict):
            raise BoxTypeError("box_class must be a subclass of dict")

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
            "box_class": box_class,
            "box_namespace": (
                (box_namespace,) if isinstance(box_namespace, str) else tuple(box_namespace)
            ) if box_namespace else (),
            "modify_tuples_box": modify_tuples_box,
            "__created": False,
            "__hash": None,
        }

        if iterable is not None:
            if isinstance(iterable, (str, bytes)):
                raise BoxTypeError("BoxList requires an iterable, not a string")
            for item in iterable:
                list.append(self, self._convert(item))

        # Remaining kwargs are accepted for forward compatibility but do not
        # become list values; a list has no mapping-style keyword data.
        self._box_config["__created"] = True

    # ------------------------------------------------------------------
    # Configuration and conversion helpers
    # ------------------------------------------------------------------
    def _public_config(self) -> dict:
        return {key: value for key, value in self._box_config.items() if not key.startswith("__")}

    def _convert(self, value: Any) -> Any:
        intact_types = self._box_config.get("box_intact_types") or ()
        if intact_types and isinstance(value, intact_types):
            return value

        if isinstance(value, dict):
            box_class = self._box_config["box_class"]
            # Avoid needless copies of an object already using exactly this
            # configuration/class while still boxing plain dictionaries.
            if (
                isinstance(value, box_class)
                and hasattr(value, "_public_config")
                and value._public_config() == self._public_config()
            ):
                return value
            if hasattr(box_class, "_box_config"):
                return box_class(value, **self._public_config())
            # A non-Box dict subclass does not understand Box configuration.
            return box_class(value)

        if isinstance(value, list):
            if (
                isinstance(value, BoxList)
                and hasattr(value, "_public_config")
                and value._public_config() == self._public_config()
            ):
                return value
            return BoxList(value, **self._public_config())

        if isinstance(value, tuple) and self._box_config.get("modify_tuples_box"):
            return tuple(self._convert(item) for item in value)
        return value

    def _assert_mutable(self) -> None:
        if self._box_config.get("frozen_box") and self._box_config.get("__created"):
            raise BoxError("BoxList is frozen")

    def _default_item(self) -> Any:
        from box.box import NO_DEFAULT as BOX_NO_DEFAULT
        from box.box import Box

        attr = self._box_config.get("default_box_attr", NO_DEFAULT)
        if attr is BOX_NO_DEFAULT or attr is NO_DEFAULT:
            return self._box_config["box_class"](**self._public_config())
        if isinstance(attr, type):
            if issubclass(attr, Box):
                return attr(**self._public_config())
            if issubclass(attr, BoxList):
                return attr([], **self._public_config())
            return attr()
        if callable(attr) and not isinstance(attr, dict):
            try:
                return attr()
            except TypeError:
                return copy.deepcopy(attr)
        if isinstance(attr, dict):
            return self._box_config["box_class"](attr, **self._public_config())
        if isinstance(attr, list):
            return BoxList(attr, **self._public_config())
        return copy.deepcopy(attr)

    def _extend_to_index(self, index: int) -> None:
        if index < 0:
            raise IndexError("list assignment index out of range")
        if not self._box_config.get("default_box"):
            raise IndexError("list assignment index out of range")
        while len(self) <= index:
            list.append(self, self._convert(self._default_item()))

    # ------------------------------------------------------------------
    # Item access
    # ------------------------------------------------------------------
    def __getitem__(self, item: Any) -> Any:
        if isinstance(item, str):
            # String paths are a convenience of BoxList, and remain available
            # even when box_dots is disabled for compatibility.
            if item.startswith("[") or "." in item:
                return self._get_dotted(item)
            # A plain numeric string is useful for CSV-like input.
            try:
                item = int(item)
            except ValueError:
                raise BoxKeyError(f"BoxList indices must be integers, slices or dotted paths, not {item!r}")

        if isinstance(item, tuple):
            # Support both numpy-style chained indexing (``bl[0, "key", 1]``)
            # and the classic multi-index convenience (``bl[0, 2]``).
            try:
                current: Any = self
                for index in item:
                    current = current[index]
                return current
            except (KeyError, IndexError, TypeError):
                return [self[index] for index in item]

        if isinstance(item, slice):
            return BoxList(list.__getitem__(self, item), **self._public_config())

        return list.__getitem__(self, item)

    def _get_dotted(self, path: str) -> Any:
        tokens = _parse_dot_path(path)
        if tokens and isinstance(tokens[0], str) and tokens[0].isdigit():
            tokens[0] = int(tokens[0])

        current: Any = self
        for position, token in enumerate(tokens):
            try:
                if isinstance(current, dict) and hasattr(current, "_box_config") and not isinstance(current, BoxList):
                    current = current[token]  # type: ignore[index]
                else:
                    current = _native_get(current, token)
            except (KeyError, IndexError, TypeError) as err:
                if (
                    position == 0
                    and isinstance(token, str)
                    and token.isdigit()
                    and int(token) < len(self)
                ):
                    current = list.__getitem__(self, int(token))
                    continue
                raise BoxKeyError(f"Key {token!r} not found in dotted path {path!r}") from err
        return current

    def __setitem__(self, item: Any, value: Any) -> None:
        if "_box_config" not in self.__dict__:
            list.__setitem__(self, item, value)
            return
        self._assert_mutable()
        if isinstance(item, str) and (item.startswith("[") or "." in item):
            self._set_dotted(item, value)
            return
        if isinstance(item, str):
            try:
                item = int(item)
            except ValueError:
                raise BoxTypeError("BoxList indices must be integers, slices or dotted paths")
        if isinstance(item, slice):
            list.__setitem__(self, item, [self._convert(value_item) for value_item in value])
            return
        list.__setitem__(self, item, self._convert(value))

    def _set_dotted(self, path: str, value: Any) -> None:
        tokens = _parse_dot_path(path)
        if not tokens:
            raise BoxKeyError(f"Empty box dot path: {path!r}")
        if isinstance(tokens[0], str) and tokens[0].isdigit():
            tokens[0] = int(tokens[0])
        if not isinstance(tokens[0], int):
            raise BoxTypeError("BoxList dotted paths must begin with a list index")

        current: Any = self
        for position, token in enumerate(tokens[:-1]):
            next_token = tokens[position + 1]
            try:
                child = _native_get(current, token)
            except (KeyError, IndexError, TypeError):
                if isinstance(current, BoxList):
                    if isinstance(token, int):
                        current._extend_to_index(token)
                        child = None
                    else:
                        raise BoxKeyError(f"Key {token!r} not found in dotted path {path!r}")
                elif isinstance(current, dict) and isinstance(current, self._box_config["box_class"]):
                    # A Box-like intermediate may create its own default.
                    try:
                        child = current[token]
                    except KeyError:
                        child = current._default_item() if hasattr(current, "_default_item") else {}
                        _native_set(current, token, child)
                elif isinstance(current, dict):
                    child = None
                else:
                    raise BoxKeyError(f"Key {token!r} not found in dotted path {path!r}")

            if child is None:
                if isinstance(next_token, int):
                    child = BoxList([], **self._public_config())
                    if isinstance(self._box_config["box_class"], type):
                        # Empty is the natural starting point for an indexed path.
                        pass
                else:
                    try:
                        from box.box import Box

                        child = self._box_config["box_class"](**self._public_config())
                    except Exception:
                        child = Box(**self._public_config())
                if isinstance(current, BoxList) and isinstance(token, int):
                    current._extend_to_index(token)
                    list.__setitem__(current, token, child)
                else:
                    _native_set(current, token, child)

            current = child

        final = tokens[-1]
        if isinstance(current, BoxList) and isinstance(final, int):
            current._extend_to_index(final)
            list.__setitem__(current, final, current._convert(value))
        elif isinstance(current, BoxList):
            try:
                final = int(final)
            except (TypeError, ValueError):
                raise BoxTypeError("BoxList dotted assignment requires an integer index")
            current._extend_to_index(final)
            list.__setitem__(current, final, current._convert(value))
        elif isinstance(current, dict) and hasattr(current, "_box_config"):
            current[final] = value  # type: ignore[index]
        else:
            _native_set(current, final, current._convert(value) if isinstance(current, BoxList) else value)

    def __delitem__(self, item: Any) -> None:
        self._assert_mutable()
        if isinstance(item, str) and (item.startswith("[") or "." in item):
            try:
                tokens = _parse_dot_path(item)
                if isinstance(tokens[0], str) and tokens[0].isdigit():
                    tokens[0] = int(tokens[0])
                current: Any = self
                for token in tokens[:-1]:
                    current = _native_get(current, token)
                _native_del(current, tokens[-1])
            except (KeyError, IndexError, TypeError) as err:
                raise BoxKeyError(str(err), key=item) from err
            return
        if isinstance(item, str):
            item = int(item)
        list.__delitem__(self, item)

    def __contains__(self, item: Any) -> bool:
        if isinstance(item, str) and (item.startswith("[") or "." in item):
            try:
                self._get_dotted(item)
                return True
            except BoxKeyError:
                return False
        return list.__contains__(self, item)

    # ------------------------------------------------------------------
    # Mutating list methods
    # ------------------------------------------------------------------
    def append(self, value: Any) -> None:
        self._assert_mutable()
        list.append(self, self._convert(value))

    def extend(self, iterable: Iterable[Any]) -> None:
        self._assert_mutable()
        # Materialize first so ``box_list.extend(box_list)`` follows normal
        # list semantics instead of growing forever.
        for value in list(iterable):
            list.append(self, self._convert(value))

    def insert(self, index: int, value: Any) -> None:
        self._assert_mutable()
        list.insert(self, index, self._convert(value))

    def clear(self) -> None:
        self._assert_mutable()
        list.clear(self)

    def pop(self, index: int = -1) -> Any:
        self._assert_mutable()
        return list.pop(self, index)

    def remove(self, value: Any) -> None:
        self._assert_mutable()
        list.remove(self, value)

    def reverse(self) -> None:
        self._assert_mutable()
        list.reverse(self)

    def sort(self, *args: Any, **kwargs: Any) -> None:
        self._assert_mutable()
        list.sort(self, *args, **kwargs)

    def __iadd__(self, other: Iterable[Any]) -> "BoxList":
        self._assert_mutable()
        self.extend(other)
        return self

    def __imul__(self, other: int) -> "BoxList":
        self._assert_mutable()
        list.__imul__(self, other)
        return self

    def __add__(self, other: Iterable[Any]) -> "BoxList":
        return BoxList(list(self) + list(other), **self._public_config())

    def __radd__(self, other: Iterable[Any]) -> "BoxList":
        return BoxList(list(other) + list(self), **self._public_config())

    def __mul__(self, other: int) -> "BoxList":
        return BoxList(list.__mul__(self, other), **self._public_config())

    __rmul__ = __mul__

    # ------------------------------------------------------------------
    # Conversion and introspection
    # ------------------------------------------------------------------
    def to_list(self) -> List[Any]:
        """Return a plain, recursively converted list."""

        return [_plain_value(value) for value in self]

    def _dotted_helper(self) -> List[str]:
        """Return every accessible dotted path in this list."""

        paths: List[str] = []

        def walk(value: Any, prefix: str) -> None:
            if isinstance(value, Mapping):
                for key, child in value.items():
                    child_path = f"{prefix}.{key}" if prefix else str(key)
                    paths.append(child_path)
                    walk(child, child_path)
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    child_path = f"{prefix}[{index}]"
                    paths.append(child_path)
                    walk(child, child_path)

        walk(self, "")
        return paths

    def copy(self) -> "BoxList":
        return BoxList(self, **self._public_config())

    def __copy__(self) -> "BoxList":
        return self.copy()

    def __deepcopy__(self, memo: Optional[dict] = None) -> "BoxList":
        memo = {} if memo is None else memo
        if id(self) in memo:
            return memo[id(self)]
        new_list = BoxList([], **self._public_config())
        memo[id(self)] = new_list
        for value in self:
            list.append(new_list, copy.deepcopy(value, memo))
        return new_list

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({list.__repr__(self)})"

    def __getstate__(self) -> tuple:
        return self.to_list(), self._box_config

    def __reduce_ex__(self, protocol: int) -> tuple:
        # list subclasses are reconstructed by calling extend() before
        # __setstate__; giving pickle a complete constructor call avoids that
        # partially-initialized state and also preserves box configuration.
        return (self.__class__, (self.to_list(),), self.__getstate__())

    def __setstate__(self, state: tuple) -> None:
        values, config = state
        object.__setattr__(self, "_box_config", config)
        list.clear(self)
        for value in values:
            list.append(self, self._convert(value))

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------
    @classmethod
    def from_json(
        cls,
        json_string: Optional[Union[str, bytes]] = None,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "BoxList":
        data = _from_json(json_string, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_json(
        self,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        multiline: bool = False,
        **json_kwargs: Any,
    ) -> Optional[str]:
        if not multiline:
            return _to_json(self.to_list(), filename, encoding, errors, **json_kwargs)
        # A list of JSON objects is much easier to diff when each element gets
        # its own line.  The result is still a valid JSON document.
        import json as _json

        values = self.to_list()
        if not values:
            content = "[]"
        elif "indent" in json_kwargs:
            content = _json.dumps(values, **json_kwargs)
        else:
            content = "[\n" + ",\n".join(
                _json.dumps(value, **json_kwargs) for value in values
            ) + "\n]"
        if filename is None:
            return content
        if hasattr(filename, "write"):
            filename.write(content)  # type: ignore[union-attr]
            return None
        from box.converters import _atomic_write_text

        _atomic_write_text(filename, content, encoding=encoding, errors=errors)  # type: ignore[arg-type]
        return None

    @classmethod
    def from_yaml(
        cls,
        yaml_string: Optional[Union[str, bytes]] = None,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "BoxList":
        data = _from_yaml(yaml_string, filename=filename, encoding=encoding, errors=errors)
        if data is None:
            data = []
        return cls(data, **kwargs)

    def to_yaml(
        self,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **yaml_kwargs: Any,
    ) -> Optional[str]:
        yaml_kwargs.setdefault("default_flow_style", False)
        return _to_yaml(self.to_list(), filename, encoding, errors, **yaml_kwargs)

    @classmethod
    def from_toml(
        cls,
        toml_string: Optional[Union[str, bytes]] = None,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        key_name: str = "box_list",
        **kwargs: Any,
    ) -> "BoxList":
        data = _from_toml(toml_string, filename=filename, encoding=encoding, errors=errors)
        if key_name not in data:
            raise BoxKeyError(f"TOML data does not contain the key {key_name!r}")
        return cls(data[key_name], **kwargs)

    def to_toml(
        self,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        key_name: str = "box_list",
        **toml_kwargs: Any,
    ) -> Optional[str]:
        return _to_toml({key_name: self.to_list()}, filename, encoding, errors, **toml_kwargs)

    @classmethod
    def from_msgpack(
        cls,
        msgpack_bytes: Optional[bytes] = None,
        filename: Optional[Union[str, BinaryIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "BoxList":
        data = _from_msgpack(msgpack_bytes, filename=filename, encoding=encoding, errors=errors)
        return cls(data, **kwargs)

    def to_msgpack(
        self,
        filename: Optional[Union[str, BinaryIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **msgpack_kwargs: Any,
    ) -> Optional[bytes]:
        return _to_msgpack(self.to_list(), filename, encoding, errors, **msgpack_kwargs)

    # ------------------------------------------------------------------
    # CSV
    # ------------------------------------------------------------------
    def to_csv(
        self,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **csv_kwargs: Any,
    ) -> Optional[str]:
        """Serialize a list of mappings as CSV."""

        values = self.to_list()
        if values and not all(isinstance(item, Mapping) for item in values):
            raise BoxError("CSV serialization requires a list of dictionaries")
        fieldnames = csv_kwargs.pop("fieldnames", None)
        if fieldnames is None:
            fieldnames = []
            for item in values:
                for key in item:
                    if key not in fieldnames:
                        fieldnames.append(key)
        stream = io.StringIO(newline="")
        if fieldnames:
            writer = csv.DictWriter(stream, fieldnames=fieldnames, **csv_kwargs)
            writer.writeheader()
            writer.writerows(values)
        else:
            writer = csv.writer(stream, **csv_kwargs)
            writer.writerows(values)
        content = stream.getvalue()
        if filename is None:
            return content
        if hasattr(filename, "write"):
            filename.write(content)  # type: ignore[union-attr]
            return None
        from box.converters import _atomic_write_text

        _atomic_write_text(filename, content, encoding=encoding, errors=errors)  # type: ignore[arg-type]
        return None

    @classmethod
    def from_csv(
        cls,
        csv_string: Optional[str] = None,
        filename: Optional[Union[str, TextIO]] = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "BoxList":
        # Allow from_csv(path) as a convenience, matching the file-oriented
        # nature of the method while retaining from_csv("a,b\n1,2") support.
        if filename is None and (
            isinstance(csv_string, (Path,)) or hasattr(csv_string, "read")
            or (isinstance(csv_string, str) and "\n" not in csv_string and Path(csv_string).suffix.lower() == ".csv")
        ):
            filename, csv_string = csv_string, None
        if filename is not None:
            if hasattr(filename, "read"):
                content = filename.read()  # type: ignore[union-attr]
            else:
                with open(filename, "r", encoding=encoding, errors=errors, newline="") as handle:
                    content = handle.read()
        elif csv_string is not None:
            content = csv_string
        else:
            raise BoxError("CSV source must be provided as a string or filename")
        if isinstance(content, bytes):
            content = content.decode(encoding, errors=errors)
        return cls(list(csv.DictReader(io.StringIO(content), **kwargs)))


def _plain_value(value: Any) -> Any:
    if isinstance(value, BoxList):
        return value.to_list()
    if isinstance(value, dict):
        return _plain_mapping(value)
    if isinstance(value, tuple):
        return tuple(_plain_value(item) for item in value)
    if isinstance(value, list):
        return [_plain_value(item) for item in value]
    return value


def _plain_mapping(value: Mapping[Any, Any]) -> dict:
    return {key: _plain_value(child) for key, child in value.items()}



__all__ = ["BoxList", "NO_DEFAULT"]
