"""Configuration-specific typed access, environment loading, and validation."""

import ast
import json
import os
from collections.abc import Mapping

from ._common import MISSING, as_bool, options
from .box import Box
from .exceptions import BoxKeyError, BoxTypeError, BoxValueError


def _literal(token):
    try:
        return ast.literal_eval(token)
    except (SyntaxError, ValueError):
        return token


def _env_value(value):
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


class ConfigBox(Box):
    """Box with typed getters and helpers for layered configuration."""

    def bool(self, item):
        return as_bool(self[item])

    def int(self, item, base=None):
        value = self[item]
        return int(value) if base is None else int(value, base)

    def float(self, item):
        return float(self[item])

    def list(self, item, sep=',', strip=True, *, splitter=None):
        value = self[item]
        if not isinstance(value, str):
            return list(value)
        if splitter is not None:
            sep = splitter
        if not value.strip():
            return []
        parsed = _literal(value.strip())
        if isinstance(parsed, (list, tuple)):
            return list(parsed)
        parts = value.split(sep)
        return [_literal(part.strip() if strip else part) for part in parts]

    def _get_typed(self, item, converter, default, fallback):
        try:
            return converter(self.__getitem__(item, _ignore_default=True))
        except BoxKeyError:
            if fallback is not MISSING:
                return fallback
            if default is not MISSING:
                return default
            raise

    def getint(self, item, default=MISSING, *, fallback=MISSING):
        return self._get_typed(item, int, default, fallback)

    def getfloat(self, item, default=MISSING, *, fallback=MISSING):
        return self._get_typed(item, float, default, fallback)

    def getboolean(self, item, default=MISSING, *, fallback=MISSING):
        return self._get_typed(item, as_bool, default, fallback)

    @staticmethod
    def _env_data(prefix, separator, environ, parse):
        if not separator:
            raise BoxValueError('Environment separator must be nonempty')
        result = {}
        values = os.environ if environ is None else environ
        for name in sorted(values):
            if not name.startswith(prefix):
                continue
            path = name[len(prefix):].lower().split(separator.lower())
            if any(not part for part in path):
                continue
            target = result
            for part in path[:-1]:
                if not isinstance(target.setdefault(part, {}), dict):
                    raise BoxValueError(f'Conflicting environment namespace for {name!r}')
                target = target[part]
            value = _env_value(values[name]) if parse else values[name]
            if isinstance(target.get(path[-1]), dict) and not isinstance(value, dict):
                raise BoxValueError(f'Conflicting environment namespace for {name!r}')
            target[path[-1]] = value
        return result

    @classmethod
    def from_env(cls, prefix='', *, separator='__', environ=None, parse=True, **kwargs):
        """Load prefixed environment names into nested configuration sections."""
        return cls(cls._env_data(prefix, separator, environ, parse), **kwargs)

    def update_from_env(self, prefix='', *, separator='__', environ=None, parse=True):
        """Overlay environment values onto existing configuration."""
        self.merge_update(self._env_data(prefix, separator, environ, parse))

    def with_defaults(self, defaults):
        """Return a configuration with the given lower-priority defaults."""
        return type(self)(defaults, **options(self._box_config)) + self

    def validate(self, schema):
        """Validate required keys against types, predicates, or nested schemas."""
        self._validate_mapping(self, schema, self._box_config['box_namespace'])
        return self

    @staticmethod
    def _validate_mapping(data, schema, namespace):
        for key, validator in schema.items():
            path = '.'.join(map(str, (*namespace, key)))
            if key not in data:
                raise BoxKeyError(path)
            value = data.get(key)
            if isinstance(validator, Mapping):
                if not isinstance(value, Mapping):
                    raise BoxTypeError(f'{path} must be a mapping')
                ConfigBox._validate_mapping(value, validator, (*namespace, key))
            elif isinstance(validator, (type, tuple)):
                if not isinstance(value, validator):
                    raise BoxTypeError(f'{path} must be an instance of {validator!r}')
            else:
                try:
                    valid = validator(value)
                except Exception as exc:
                    raise BoxValueError(f'Validation failed for {path}: {exc}') from exc
                if not valid:
                    raise BoxValueError(f'Validation failed for {path}')
