"""Enhanced list implementation used by :class:`box.Box`."""

from __future__ import annotations

import copy
import csv
import io
import json
import os
from collections.abc import Mapping
from typing import Any, Iterable, Iterator

from .box import (
    NO_DEFAULT,
    Box,
    _build_box_config,
    _config_kwargs,
    _get_dot_paths,
    _get_dot_value,
    _has_dot_path,
    _set_dot_value,
)
from .converters import (
    BOX_PARAMETERS,
    _from_json,
    _from_msgpack,
    _from_toml,
    _from_yaml,
    _read_text,
    _save,
    _to_json,
    _to_msgpack,
    _to_plain,
    _to_toml,
    _to_yaml,
)
from .exceptions import BoxError, BoxKeyError, BoxTypeError


def _rebuild_box_list(cls: type, data: list, config: dict) -> Any:
    return cls(data, **config)


class BoxList(list):
    """A list which recursively boxes dictionaries and supports dot paths."""

    def __new__(cls, *args: Any, **kwargs: Any) -> "BoxList":
        return super().__new__(cls)

    def __init__(self, iterable: Iterable[Any] = (), **kwargs: Any) -> None:
        config_values = {key: kwargs.pop(key) for key in BOX_PARAMETERS if key in kwargs}
        if kwargs:
            unknown = ", ".join(sorted(kwargs))
            raise BoxTypeError(f"Unexpected BoxList arguments: {unknown}")
        config_values.setdefault("box_class", Box)
        config = _build_box_config(config_values["box_class"], config_values)
        object.__setattr__(self, "_box_config", config)
        try:
            for item in iterable:
                self.append(item)
        finally:
            config["__initializing"] = False

    # ------------------------------------------------------------------
    # configuration and conversion
    # ------------------------------------------------------------------
    def __box_config(self) -> dict[str, Any]:
        try:
            return object.__getattribute__(self, "_box_config")
        except AttributeError as error:  # pragma: no cover - defensive
            raise BoxError("_box_config key must exist") from error

    def _convert(self, value: Any) -> Any:
        config = self.__box_config()
        if config["box_intact_types"] and isinstance(value, config["box_intact_types"]):
            return value
        if isinstance(value, Box):
            return value
        if isinstance(value, Mapping):
            box_class = config["box_class"] or Box
            return box_class(value, **_config_kwargs(config))
        if isinstance(value, list):
            return BoxList(value, **_config_kwargs(config))
        if isinstance(value, tuple):
            if config["modify_tuples_box"]:
                return tuple(self._convert(item) for item in value)
            return value
        return value

    def _make_default_value(self) -> Any:
        config = self.__box_config()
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
        return self._convert(value)

    def _ensure_index(self, index: int) -> None:
        config = self.__box_config()
        if index < 0:
            raise BoxKeyError(f"Invalid negative list index: {index}")
        if not config["default_box"] and index >= len(self):
            raise BoxKeyError(f"List index out of range: {index}")
        while len(self) <= index:
            list.append(self, self._make_default_value())

    def _get_index(self, token: Any, next_token: Any, path: str, ignore_default: bool = False) -> Any:
        if not isinstance(token, int):
            raise BoxKeyError(f"{path}: list indexes must be integers")
        config = self.__box_config()
        index = token if token >= 0 else len(self) + token
        if index < 0:
            raise BoxKeyError(path)
        if index < len(self):
            value = list.__getitem__(self, index)
            if value is None and config["default_box"] and config["default_box_none_transform"]:
                if ignore_default:
                    raise BoxKeyError(path)
                value = self._make_default_value()
                list.__setitem__(self, index, value)
            if next_token is not None:
                wanted_list = isinstance(next_token, int)
                if (wanted_list and not isinstance(value, list)) or (not wanted_list and not isinstance(value, Mapping)):
                    value = self._make_container(next_token)
                    list.__setitem__(self, index, value)
            return value
        if ignore_default or not config["default_box"]:
            raise BoxKeyError(path)
        if not config["default_box_create_on_get"]:
            if next_token is None:
                return self._make_default_value()
            return self._make_container(next_token)
        self._ensure_index(index)
        if next_token is not None:
            value = self._make_container(next_token)
            list.__setitem__(self, index, value)
            return value
        return list.__getitem__(self, index)

    def _make_container(self, next_token: Any) -> Any:
        config = self.__box_config()
        if isinstance(next_token, int):
            return BoxList([], **_config_kwargs(config))
        box_class = config["box_class"] or Box
        return box_class(**_config_kwargs(config))

    # ------------------------------------------------------------------
    # list interface
    # ------------------------------------------------------------------
    def __getitem__(self, item: Any) -> Any:
        if isinstance(item, tuple):
            current: Any = self
            for token in item:
                current = current[token]
            return current
        if _has_dot_path(item):
            return _get_dot_value(self, item)
        if isinstance(item, slice):
            return list.__getitem__(self, item)
        return list.__getitem__(self, item)

    def __setitem__(self, item: Any, value: Any) -> None:
        config = self.__box_config()
        if config["frozen_box"] and not config.get("__initializing", False):
            raise BoxError("BoxList is frozen")
        if _has_dot_path(item):
            _set_dot_value(self, item, value)
            return
        if isinstance(item, slice):
            list.__setitem__(self, item, [self._convert(value_item) for value_item in value])
            return
        index = item if item >= 0 else len(self) + item
        if index >= len(self):
            if not config["default_box"]:
                raise IndexError("list assignment index out of range")
            self._ensure_index(index)
        list.__setitem__(self, index, self._convert(value))

    def __delitem__(self, item: Any) -> None:
        if self.__box_config()["frozen_box"]:
            raise BoxError("BoxList is frozen")
        list.__delitem__(self, item)

    def __contains__(self, item: Any) -> bool:
        if _has_dot_path(item):
            try:
                _get_dot_value(self, item, ignore_default=True)
                return True
            except (KeyError, BoxError):
                return False
        return list.__contains__(self, item)

    def append(self, item: Any) -> None:
        config = self.__box_config()
        if config["frozen_box"] and not config.get("__initializing", False):
            raise BoxError("BoxList is frozen")
        list.append(self, self._convert(item))

    def extend(self, iterable: Iterable[Any]) -> None:
        config = self.__box_config()
        if config["frozen_box"] and not config.get("__initializing", False):
            raise BoxError("BoxList is frozen")
        for item in iterable:
            list.append(self, self._convert(item))

    def insert(self, index: int, item: Any) -> None:
        config = self.__box_config()
        if config["frozen_box"] and not config.get("__initializing", False):
            raise BoxError("BoxList is frozen")
        list.insert(self, index, self._convert(item))

    def pop(self, index: int = -1) -> Any:
        if self.__box_config()["frozen_box"]:
            raise BoxError("BoxList is frozen")
        return list.pop(self, index)

    def remove(self, value: Any) -> None:
        if self.__box_config()["frozen_box"]:
            raise BoxError("BoxList is frozen")
        list.remove(self, value)

    def clear(self) -> None:
        if self.__box_config()["frozen_box"]:
            raise BoxError("BoxList is frozen")
        list.clear(self)

    def reverse(self) -> None:
        if self.__box_config()["frozen_box"]:
            raise BoxError("BoxList is frozen")
        list.reverse(self)

    def sort(self, *args: Any, **kwargs: Any) -> None:
        if self.__box_config()["frozen_box"]:
            raise BoxError("BoxList is frozen")
        list.sort(self, *args, **kwargs)

    def __add__(self, other: Iterable[Any]) -> "BoxList":
        result = copy.deepcopy(self)
        result.extend(other)
        return result

    def __radd__(self, other: Iterable[Any]) -> "BoxList":
        result = type(self)(other, **_config_kwargs(self.__box_config()))
        result.extend(self)
        return result

    def __iadd__(self, other: Iterable[Any]) -> "BoxList":
        self.extend(other)
        return self

    def copy(self) -> "BoxList":
        return copy.deepcopy(self)

    def __copy__(self) -> "BoxList":
        return type(self)(self.to_list(), **_config_kwargs(self.__box_config()))

    def __deepcopy__(self, memo: dict[int, Any]) -> "BoxList":
        result = type(self)(
            copy.deepcopy(self.to_list(), memo),
            **copy.deepcopy(_config_kwargs(self.__box_config()), memo),
        )
        memo[id(self)] = result
        return result

    def __reduce__(self) -> tuple:
        config = {
            key: value
            for key, value in self.__box_config().items()
            if not key.startswith("__")
        }
        return (_rebuild_box_list, (type(self), list(self), config))

    # ------------------------------------------------------------------
    # representations and conversion
    # ------------------------------------------------------------------
    def __repr__(self) -> str:
        return f"<BoxList: {self.to_list()!r}>"

    def __str__(self) -> str:
        return str(self.to_list())

    def to_list(self) -> list:
        return _to_plain(self)

    def to_dict(self) -> dict:
        return self.to_list()

    def _dotted_helper(self) -> list[str]:
        paths: list[str] = []
        for index, value in enumerate(self):
            root = f"[{index}]"
            paths.append(root)
            if isinstance(value, BoxList):
                paths.extend(f"{root}{suffix}" for suffix in value._dotted_helper())
            elif isinstance(value, Mapping):
                paths.extend(f"{root}.{suffix}" for suffix in _get_dot_paths(value))
        return paths

    # ------------------------------------------------------------------
    # serialization
    # ------------------------------------------------------------------
    def to_json(
        self,
        filename: Any = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        multiline: bool = False,
        **kwargs: Any,
    ) -> Any:
        if not multiline:
            return _to_json(self, filename=filename, encoding=encoding, errors=errors, **kwargs)
        kwargs.setdefault("ensure_ascii", False)
        lines = [json.dumps(_to_plain(item), **kwargs) for item in self]
        output = "\n".join(lines)
        if filename is not None:
            _save(filename, output, encoding=encoding, errors=errors)
            return None
        return output

    @classmethod
    def _from_loaded(cls, data: Any, key_name: Any = None) -> "BoxList":
        if isinstance(data, Mapping) and key_name is not None:
            try:
                data = data[key_name]
            except KeyError as error:
                raise BoxKeyError(key_name) from error
        if isinstance(data, Mapping) and key_name is None and len(data) == 1:
            only_value = next(iter(data.values()))
            if isinstance(only_value, list):
                data = only_value
        if not isinstance(data, list):
            raise BoxTypeError(f"Cannot create a BoxList from {type(data).__name__}")
        return cls(data)

    @classmethod
    def from_json(cls, obj: Any = "", filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> "BoxList":
        return cls._from_loaded(_from_json(obj, filename=filename, encoding=encoding, errors=errors, **kwargs))

    def to_yaml(self, filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return _to_yaml(self, filename=filename, encoding=encoding, errors=errors, **kwargs)

    @classmethod
    def from_yaml(cls, obj: Any = "", filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> "BoxList":
        return cls._from_loaded(_from_yaml(obj, filename=filename, encoding=encoding, errors=errors, **kwargs))

    def to_toml(
        self,
        filename: Any = None,
        key_name: str = "items",
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> Any:
        return _to_toml({key_name: self.to_list()}, filename=filename, encoding=encoding, errors=errors, **kwargs)

    @classmethod
    def from_toml(
        cls,
        obj: Any = "",
        filename: Any = None,
        key_name: str = "items",
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "BoxList":
        return cls._from_loaded(
            _from_toml(obj, filename=filename, encoding=encoding, errors=errors, **kwargs),
            key_name=key_name,
        )

    def to_csv(
        self,
        filename: Any = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> Any:
        """Write tabular rows as CSV, returning text when no path is given."""
        rows = [self._convert(row) for row in self]
        for row in rows:
            if not isinstance(row, Mapping):
                raise BoxTypeError("CSV output requires every BoxList item to be a mapping")
        fieldnames = kwargs.pop("fieldnames", None)
        if fieldnames is None:
            fieldnames = []
            seen = set()
            for row in rows:
                for key in row:
                    if key not in seen:
                        seen.add(key)
                        fieldnames.append(key)
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=fieldnames, **kwargs)
        if fieldnames:
            writer.writeheader()
            for row in rows:
                writer.writerow(_to_plain(row))
        output = stream.getvalue()
        if filename is not None:
            _save(filename, output, encoding=encoding, errors=errors)
            return None
        return output

    @classmethod
    def from_csv(
        cls,
        obj: Any = "",
        filename: Any = None,
        encoding: str = "utf-8",
        errors: str = "strict",
        **kwargs: Any,
    ) -> "BoxList":
        """Read CSV rows into a BoxList of Box objects."""
        if filename is not None:
            text = _read_text(filename, encoding=encoding, errors=errors)
        elif isinstance(obj, os.PathLike):
            text = _read_text(obj, encoding=encoding, errors=errors)
        elif isinstance(obj, bytes):
            text = obj.decode(encoding, errors)
        else:
            text = obj
        if not text:
            return cls()
        reader = csv.DictReader(io.StringIO(text), **kwargs)
        return cls(list(reader))

    def to_msgpack(self, filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> Any:
        return _to_msgpack(self, filename=filename, encoding=encoding, errors=errors, **kwargs)

    @classmethod
    def from_msgpack(cls, obj: Any = b"", filename: Any = None, encoding: str = "utf-8", errors: str = "strict", **kwargs: Any) -> "BoxList":
        return cls._from_loaded(_from_msgpack(obj, filename=filename, encoding=encoding, errors=errors, **kwargs))


__all__ = ["BoxList"]
