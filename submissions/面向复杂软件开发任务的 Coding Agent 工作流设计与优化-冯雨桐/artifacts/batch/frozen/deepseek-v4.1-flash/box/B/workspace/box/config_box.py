"""Configuration-oriented Box variant."""

from __future__ import annotations

import builtins
from typing import Any

from .box import Box
from .exceptions import BoxValueError


_TRUE_VALUES = {"1", "true", "yes", "on", "y", "t"}
_FALSE_VALUES = {"0", "false", "no", "off", "n", "f"}


class ConfigBox(Box):
    """A Box with configparser-style typed value getters."""

    _protected_keys = Box._protected_keys | {
        "bool",
        "int",
        "float",
        "list",
        "getboolean",
        "getint",
        "getfloat",
        "getlist",
    }

    def _typed_value(self, item: Any, default: Any = None) -> Any:
        marker = object()
        value = self.get(item, marker)
        if value is marker or value is None:
            return default
        return value

    def bool(self, item: Any, default: Any = None) -> Any:
        value = self._typed_value(item, default)
        if value is default and value is None:
            return default
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in _TRUE_VALUES:
                return True
            if normalized in _FALSE_VALUES:
                return False
            raise BoxValueError(f"Unable to interpret {value!r} as a boolean")
        if isinstance(value, (int, float)):
            return bool(value)
        return bool(value)

    def int(self, item: Any, default: Any = None) -> Any:
        value = self._typed_value(item, default)
        if value is default:
            return default
        try:
            return int(value)
        except (TypeError, ValueError) as error:
            raise BoxValueError(f"Unable to interpret {value!r} as an integer") from error

    def float(self, item: Any, default: Any = None) -> Any:
        value = self._typed_value(item, default)
        if value is default:
            return default
        try:
            return float(value)
        except (TypeError, ValueError) as error:
            raise BoxValueError(f"Unable to interpret {value!r} as a float") from error

    @staticmethod
    def _list_literal(value: str) -> Any:
        normalized = value.strip()
        if normalized.lower() in _TRUE_VALUES:
            return True
        if normalized.lower() in _FALSE_VALUES:
            return False
        try:
            return int(normalized)
        except ValueError:
            pass
        try:
            return float(normalized)
        except ValueError:
            return normalized

    def list(self, item: Any, default: Any = None) -> Any:
        value = self._typed_value(item, default)
        if value is default:
            return default
        if isinstance(value, str):
            if not value.strip():
                return []
            return [self._list_literal(part) for part in value.split(",")]
        if isinstance(value, (builtins.list, tuple, set)):
            return [self._list_literal(part) if isinstance(part, str) else part for part in value]
        raise BoxValueError(f"Unable to interpret {value!r} as a list")

    def getboolean(self, item: Any, default: Any = None) -> Any:
        return self.bool(item, default)

    def getint(self, item: Any, default: Any = None) -> Any:
        return self.int(item, default)

    def getfloat(self, item: Any, default: Any = None) -> Any:
        return self.float(item, default)

    def getlist(self, item: Any, default: Any = None) -> Any:
        return self.list(item, default)


__all__ = ["ConfigBox"]
