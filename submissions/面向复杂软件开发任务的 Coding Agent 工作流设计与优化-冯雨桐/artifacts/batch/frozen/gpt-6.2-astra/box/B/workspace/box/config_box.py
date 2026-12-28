"""Configuration mappings with typed reads and explicit environment overlays."""

import ast
import os

from ._core import NO_DEFAULT
from .box import Box
from .exceptions import BoxKeyError, BoxTypeError, BoxValueError


def _boolean(value):
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ('0', 'false', 'off', 'no', 'n', ''):
            return False
        if text in ('1', 'true', 'on', 'yes', 'y'):
            return True
        raise ValueError(f'Unknown boolean value {value!r}')
    return bool(value)


def _as_list(value, separator, strip):
    if not isinstance(value, str):
        return list(value)
    if not value.strip():
        return []
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        parsed = None
    if isinstance(parsed, (tuple, list)):
        return list(parsed)
    result = []
    for field in value.split(separator):
        field = field.strip() if strip else field
        try:
            result.append(ast.literal_eval(field))
        except (ValueError, SyntaxError):
            result.append(field)
    return result


class ConfigBox(Box):
    def _typed(self, key, cast, default):
        missing = object()
        value = self.get(key, missing)
        if value is missing:
            if default is NO_DEFAULT:
                raise BoxKeyError(key)
            return default
        try:
            return cast(value)
        except (ValueError, TypeError) as exc:
            raise BoxTypeError(f'Invalid configuration value for {key!r}: {value!r}') from exc

    def bool(self, key, default=NO_DEFAULT):
        return self._typed(key, _boolean, default)

    def int(self, key, default=NO_DEFAULT):
        return self._typed(key, int, default)

    def float(self, key, default=NO_DEFAULT):
        return self._typed(key, float, default)

    def list(self, key, default=NO_DEFAULT, split_char=',', strip=True):
        return self._typed(key, lambda value: _as_list(value, split_char, strip), default)

    getboolean = bool
    getint = int
    getfloat = float
    getlist = list

    def update_from_env(self, prefix='', *, namespace=None, environ=None, separator='__'):
        """Merge prefixed environment strings, using double underscores for nesting."""
        changes = {}
        namespace = self._box_config['box_namespace'] if namespace is None else namespace
        if isinstance(namespace, str):
            namespace = tuple(filter(None, namespace.split('.')))
        for name, value in (os.environ if environ is None else environ).items():
            if not name.startswith(prefix):
                continue
            suffix = name[len(prefix):].lstrip('_')
            if not suffix:
                continue
            path = (*namespace, *suffix.lower().split(separator))
            node = changes
            for part in path[:-1]:
                node = node.setdefault(part, {})
                if not isinstance(node, dict):
                    raise BoxValueError(f'Conflicting environment path {name!r}')
            if isinstance(node.get(path[-1]), dict):
                raise BoxValueError(f'Conflicting environment path {name!r}')
            node[path[-1]] = value
        self.merge_update(changes)
        return self

    @classmethod
    def from_env(cls, prefix='', *, namespace=None, environ=None, separator='__', **options):
        frozen = options.pop('frozen_box', False)
        result = cls(**options)
        result.update_from_env(prefix, namespace=namespace, environ=environ, separator=separator)
        return cls(result, frozen_box=True, **options) if frozen else result
