"""ConfigBox: a Box specialized for configuration data and type coercion."""

import os
import re

from box.box import Box, NO_DEFAULT
from box.exceptions import BoxError, BoxKeyError, BoxTypeError, BoxValueError

_TRUE = {"1", "true", "yes", "on", "y", "t"}
_FALSE = {"0", "false", "no", "off", "n", "f", ""}


def _as_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in _TRUE:
            return True
        if text in _FALSE:
            return False
    raise BoxTypeError(f"Cannot convert {value!r} to bool")


def _as_int(value):
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        try:
            return int(text, 0) if text.lower().startswith(("0x", "0o", "0b")) else int(text)
        except ValueError:
            return int(float(text))
    raise BoxTypeError(f"Cannot convert {value!r} to int")


def _as_float(value):
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return float(value.strip())
    raise BoxTypeError(f"Cannot convert {value!r} to float")


def _as_list(value, separator=","):
    if isinstance(value, (list, tuple)):
        return list(value)
    if isinstance(value, str):
        if value.strip() == "":
            return []
        parts = [part.strip() for part in value.split(separator)]
        converted = []
        for part in parts:
            if part == "":
                continue
            try:
                if "." in part:
                    converted.append(float(part))
                else:
                    converted.append(int(part))
            except ValueError:
                lowered = part.lower()
                if lowered in _TRUE:
                    converted.append(True)
                elif lowered in _FALSE and lowered != "":
                    converted.append(False)
                else:
                    converted.append(part)
        return converted
    raise BoxTypeError(f"Cannot convert {value!r} to list")


class ConfigBox(Box):
    """Dictionary dedicated to configuration management.

    In addition to Box behaviour this class exposes ``bool``, ``int``,
    ``float`` and ``list`` coercions plus ``getint`` / ``getfloat`` /
    ``getboolean`` helpers that return a default when a key is missing.

    When ``env_prefix`` is provided, missing keys are filled from the
    process environment (``PREFIX_KEY``).
    """

    def __init__(self, *args, env_prefix=None, env_nested_separator="__", **kwargs):
        self._env_prefix = env_prefix
        self._env_nested_separator = env_nested_separator
        super().__init__(*args, **kwargs)
        if env_prefix:
            self._load_env(env_prefix, env_nested_separator)

    def _load_env(self, prefix, separator):
        prefix_up = prefix.upper()
        needle = prefix_up + "_"
        for name, value in os.environ.items():
            upper = name.upper()
            if not upper.startswith(needle) and upper != prefix_up:
                continue
            if upper == prefix_up:
                continue
            path = name[len(needle) :]
            parts = path.split(separator) if separator else [path]
            node = self
            for part in parts[:-1]:
                key = part.lower()
                if key not in node or not isinstance(node[key], dict):
                    node[key] = {}
                node = node[key]
            node[parts[-1].lower()] = value

    def bool(self, key, default=NO_DEFAULT):
        return self._coerce(key, _as_bool, default)

    def int(self, key, default=NO_DEFAULT):
        return self._coerce(key, _as_int, default)

    def float(self, key, default=NO_DEFAULT):
        return self._coerce(key, _as_float, default)

    def list(self, key, default=NO_DEFAULT, separator=","):
        if default is NO_DEFAULT:
            return _as_list(self[key], separator=separator)
        try:
            return _as_list(self.__getitem__(key, _ignore_default=True), separator=separator)
        except KeyError:
            return default

    def _coerce(self, key, caster, default):
        try:
            value = self.__getitem__(key, _ignore_default=True)
        except KeyError:
            if default is NO_DEFAULT:
                raise
            return default
        return caster(value)

    def getint(self, key, default=None):
        try:
            return _as_int(self.__getitem__(key, _ignore_default=True))
        except KeyError:
            return default

    def getfloat(self, key, default=None):
        try:
            return _as_float(self.__getitem__(key, _ignore_default=True))
        except KeyError:
            return default

    def getboolean(self, key, default=None):
        try:
            return _as_bool(self.__getitem__(key, _ignore_default=True))
        except KeyError:
            return default

    def getlist(self, key, default=None, separator=","):
        try:
            return _as_list(self.__getitem__(key, _ignore_default=True), separator=separator)
        except KeyError:
            return default

    def __getattr__(self, item):
        # Allow calling conversion helpers that shadow nothing. The names
        # bool/int/float/list are methods, so attribute lookup finds them
        # via the class before __getattr__.
        return super().__getattr__(item)

    def update_from_env(self, prefix=None, separator=None):
        """Refresh values from environment variables."""
        prefix = prefix if prefix is not None else self._env_prefix
        if not prefix:
            raise BoxError("env_prefix is required to update from the environment")
        separator = separator if separator is not None else self._env_nested_separator
        self._load_env(prefix, separator)
        return self

    def to_dict(self):
        return super().to_dict()
