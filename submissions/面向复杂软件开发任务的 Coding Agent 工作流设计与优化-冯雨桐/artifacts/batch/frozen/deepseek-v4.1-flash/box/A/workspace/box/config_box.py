"""Configuration-oriented Box variant with convenient type converters."""

from __future__ import annotations

import builtins
from typing import Any, Optional

from box.box import Box
from box.exceptions import BoxError, BoxKeyError, BoxValueError

_MISSING = object()


class ConfigBox(Box):
    """A Box intended for application/configuration data.

    In addition to ordinary Box behavior, ConfigBox provides helpers such as
    ``bool``, ``int``, ``float``, and ``list`` which convert string values
    commonly found in environment variables and ini-style configuration files.
    """

    _protected_keys = Box._protected_keys + [
        "bool",
        "int",
        "float",
        "list",
        "getboolean",
        "getfloat",
        "getint",
        "getlist",
    ]

    def __getattr__(self, item: str) -> Any:
        try:
            return super().__getattr__(item)
        except (BoxKeyError, KeyError):
            if isinstance(item, str):
                lowered = item.lower()
                if lowered != item:
                    try:
                        return super().__getattr__(lowered)
                    except (BoxKeyError, KeyError):
                        pass
                # Configuration files are inconsistent about case.  As a
                # final convenience, compare keys case-insensitively without
                # invoking default_box behavior.
                for key in self.keys():
                    if isinstance(key, str) and key.lower() == lowered:
                        return dict.__getitem__(self, key)
            raise

    def _value_for(self, item: str, default: Any = _MISSING) -> Any:
        """Look up a config value without triggering default-box creation."""

        candidates = [item]
        if isinstance(item, str) and item.lower() != item:
            candidates.append(item.lower())
        for candidate in candidates:
            if dict.__contains__(self, candidate):
                return dict.__getitem__(self, candidate)
            safe_keys = self._box_config.get("__safe_keys", {})
            if candidate in safe_keys:
                original = safe_keys[candidate]
                if dict.__contains__(self, original):
                    return dict.__getitem__(self, original)
        if isinstance(item, str):
            lowered = item.lower()
            for key in self.keys():
                if isinstance(key, str) and key.lower() == lowered:
                    return dict.__getitem__(self, key)
        if default is not _MISSING:
            return default
        raise BoxKeyError(f"Key {item!r} not found", key=item)

    def bool(self, item: str, default: Any = None) -> bool:
        """Return a key as a boolean."""

        value = self._value_for(item, _MISSING if default is None else default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in ("y", "yes", "true", "t", "on", "1"):
                return True
            if lowered in ("n", "no", "false", "f", "off", "0", ""):
                return False
            raise BoxValueError(f"Unable to determine boolean value from {value!r}")
        if isinstance(value, (int, float)):
            return bool(value)
        raise BoxValueError(f"Unable to determine boolean value from {value!r}")

    def int(self, item: str, default: Any = None) -> int:
        """Return a key as an integer (0 when missing and no default is given)."""

        try:
            value = self._value_for(item, _MISSING if default is None else default)
        except BoxKeyError:
            if default is None:
                return 0
            raise
        try:
            return int(value)
        except (TypeError, ValueError) as err:
            raise BoxValueError(f"Unable to convert {value!r} to int") from err

    def float(self, item: str, default: Any = None) -> float:
        """Return a key as a float (0.0 when missing and no default is given)."""

        try:
            value = self._value_for(item, _MISSING if default is None else default)
        except BoxKeyError:
            if default is None:
                return 0.0
            raise
        try:
            return float(value)
        except (TypeError, ValueError) as err:
            raise BoxValueError(f"Unable to convert {value!r} to float") from err

    @staticmethod
    def _list_element(value: str) -> Any:
        value = value.strip()
        if value == "":
            return value
        try:
            return int(value)
        except ValueError:
            pass
        try:
            return float(value)
        except ValueError:
            return value

    def list(self, item: str, default: Any = None, mod: Any = None) -> builtins.list:
        """Return a comma separated key as a list.

        Numeric strings are converted to int/float automatically.  Pass a
        ``mod`` callable (for example ``int``) to force a different conversion.
        """

        try:
            value = self._value_for(item, _MISSING if default is None else default)
        except BoxKeyError:
            if default is None:
                return []
            raise
        if isinstance(value, list):
            return value
        if isinstance(value, tuple):
            values = builtins.list(value)
        elif isinstance(value, str):
            if value.strip() == "":
                return []
            values = [part.strip() for part in value.split(",")]
        else:
            raise BoxValueError(f"Unable to convert {value!r} to list")
        if mod is not None:
            try:
                return [mod(part) for part in values]
            except (TypeError, ValueError) as err:
                raise BoxValueError(f"Unable to convert list value: {err}") from err
        return [self._list_element(part) for part in values]

    def getboolean(self, item: str, default: Any = None) -> bool:
        return self.bool(item, default)

    def getint(self, item: str, default: Any = None) -> int:
        return self.int(item, default)

    def getfloat(self, item: str, default: Any = None) -> float:
        return self.float(item, default)

    def getlist(self, item: str, default: Any = None, mod: Any = None) -> builtins.list:
        return self.list(item, default, mod)


__all__ = ["ConfigBox"]
