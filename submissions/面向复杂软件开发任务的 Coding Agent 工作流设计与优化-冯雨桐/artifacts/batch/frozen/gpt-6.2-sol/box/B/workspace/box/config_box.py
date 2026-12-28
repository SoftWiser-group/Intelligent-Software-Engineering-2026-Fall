"""Configuration dictionaries with typed reads, environment overrides and validation."""

import csv
import json
import os
from collections.abc import Mapping
from functools import partial

from .box import Box, _MISSING, _as_bool
from .exceptions import BoxKeyError, BoxValueError


def _list_value(value, delimiter=","):
    if not isinstance(value, str):
        return list(value)
    value = value.strip()
    if not value:
        return []
    if value.startswith("["):
        items = json.loads(value)
        if not isinstance(items, list):
            raise ValueError("expected a list")
        return items
    result = []
    for item in next(csv.reader([value], delimiter=delimiter, skipinitialspace=True)):
        item = item.strip()
        try:
            result.append(json.loads(item))
        except ValueError:
            result.append(item)
    return result


class ConfigBox(Box):
    """A Box with typed getters and optional namespaced environment overrides.

    A typed lookup for ``port`` in namespace ``('app', 'database')`` first
    checks ``APP_DATABASE_PORT``. Normal mapping access uses stored values.
    """

    def get_env(self, key, default=_MISSING, *, environ=None, separator="_"):
        """Read a namespaced variable, falling back to the stored setting."""
        environ = os.environ if environ is None else environ
        namespace = self._box_config["box_namespace"]
        environment_key = self._canonical_key(key)
        path = (environment_key.split(".") if isinstance(environment_key, str)
                and self._box_config["box_dots"] else (environment_key,))
        name = separator.join(str(self._canonical_key(part)) for part in (*namespace, *path)).upper()
        if name in environ:
            return environ[name]
        try:
            return self._path_get(key, _ignore_default=True)
        except KeyError:
            if default is _MISSING:
                raise BoxKeyError(key) from None
            return default

    def _typed(self, key, converter, default, fallback):
        if fallback is not _MISSING:
            if default is not _MISSING:
                raise TypeError("Use either default or fallback")
            default = fallback
        try:
            if self._box_config["box_namespace"]:
                value = self.get_env(key)
            else:
                value = self._path_get(key, _ignore_default=True)
        except KeyError:
            if default is _MISSING:
                raise
            return default
        try:
            return converter(value)
        except (TypeError, ValueError, OverflowError) as err:
            raise BoxValueError(f"Invalid configuration value for {key!r}: {err}") from err

    def bool(self, key, default=_MISSING, *, fallback=_MISSING):
        return self._typed(key, _as_bool, default, fallback)

    def int(self, key, default=_MISSING, *, fallback=_MISSING):
        return self._typed(key, int, default, fallback)

    def float(self, key, default=_MISSING, *, fallback=_MISSING):
        return self._typed(key, float, default, fallback)

    def list(self, key, default=_MISSING, *, fallback=_MISSING, delimiter=","):
        return self._typed(key, partial(_list_value, delimiter=delimiter), default, fallback)

    getbool = getboolean = bool
    getint = int
    getfloat = float
    getlist = list

    @classmethod
    def from_env(cls, prefix="", *, environ=None, separator="__", **box_options):
        """Create a config from prefixed variables split into nested sections."""
        box_options.setdefault("box_namespace", (prefix,) if prefix else ())
        return cls(cls._env_data(prefix, environ, separator), **box_options)

    def update_from_env(self, prefix=None, *, environ=None, separator="__"):
        """Overlay environment variables onto the existing configuration."""
        if prefix is None:
            prefix = separator.join(map(str, self._box_config["box_namespace"]))
        self.merge_update(self._env_data(prefix, environ, separator))

    @staticmethod
    def _env_data(prefix, environ, separator):
        if not separator:
            raise BoxValueError("Environment separator cannot be empty")
        environ = os.environ if environ is None else environ
        prefix = prefix.upper()
        if prefix and not prefix.endswith(separator):
            prefix += separator
        result = {}
        for name, value in environ.items():
            if not name.upper().startswith(prefix):
                continue
            parts = name[len(prefix):].lower().split(separator)
            if not all(parts):
                continue
            node = result
            for i, part in enumerate(parts[:-1]):
                node = node.setdefault(part, {})
                if not isinstance(node, dict):
                    path = separator.join(parts[:i + 1])
                    raise BoxValueError(f"Conflicting environment keys at {path!r}")
            if isinstance(node.get(parts[-1]), dict):
                raise BoxValueError(f"Conflicting environment keys at {name!r}")
            node[parts[-1]] = value
        return result

    def validate(self, schema):
        """Require the specified keys and check their types or predicates."""
        self._validate(self, schema)
        return self

    @staticmethod
    def _validate(config, schema, prefix=""):
        for key, rule in schema.items():
            path = f"{prefix}.{key}" if prefix else key
            try:
                value = config._path_get(key, True) if isinstance(config, Box) else config[key]
            except KeyError:
                raise BoxKeyError(path, f"Missing required configuration key {path!r}") from None
            if isinstance(rule, Mapping) and isinstance(value, Mapping):
                ConfigBox._validate(value, rule, path)
                continue
            try:
                valid = isinstance(value, rule) if isinstance(rule, (type, tuple)) else rule(value)
            except Exception as err:
                raise BoxValueError(f"Validation failed for configuration key {path!r}: {err}") from err
            if not valid:
                raise BoxValueError(f"Invalid configuration value for {path!r}")

    def update_validated(self, values, schema):
        """Apply a deep update only if the resulting configuration passes validation."""
        self._guard_mutation()
        candidate = self + values
        candidate.validate(schema)
        dict.clear(self)
        dict.update(self, candidate)
        object.__setattr__(self, "_aliases", candidate._aliases)
