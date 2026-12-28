"""Typed configuration values and environment overlays."""
import ast
import os

from ._common import boolean
from .box import Box, NO_DEFAULT
from .exceptions import BoxKeyError, BoxValueError


class ConfigBox(Box):
    def _typed(self, key, converter, default):
        if key not in self:
            if default is NO_DEFAULT:
                raise BoxKeyError(key)
            return default
        try:
            return converter(self[key])
        except (TypeError, ValueError) as err:
            raise BoxValueError(f'Invalid value for {key!r}: {err}') from err

    def bool(self, item, default=NO_DEFAULT):
        return self._typed(item, boolean, default)

    def int(self, item, default=NO_DEFAULT):
        return self._typed(item, int, default)

    def float(self, item, default=NO_DEFAULT):
        return self._typed(item, float, default)

    def list(self, item, default=NO_DEFAULT, delimiter=',', strip=True):
        def parse(value):
            if not isinstance(value, str):
                return list(value)
            try:
                result = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                result = None
            if isinstance(result, (list, tuple)) and delimiter == ',':
                return list(result)
            parts = value.strip('[]').split(delimiter)
            return [part.strip() for part in parts] if strip else parts
        return self._typed(item, parse, default)

    getboolean = bool
    getint = int
    getfloat = float
    getlist = list

    @classmethod
    def from_env(cls, prefix='', *, separator='__', environ=None, **options):
        """Read prefixed variables into a lowercase hierarchy, e.g. APP_DB__PORT."""
        data = {}
        variables = os.environ if environ is None else environ
        for name, value in variables.items():
            if not name.startswith(prefix) or name == prefix:
                continue
            parts = name[len(prefix):].lower().split(separator)
            node = data
            for part in parts[:-1]:
                node = node.setdefault(part, {})
                if not isinstance(node, dict):
                    raise BoxValueError(f'Conflicting environment path {name!r}')
            if isinstance(node.get(parts[-1]), dict):
                raise BoxValueError(f'Conflicting environment path {name!r}')
            node[parts[-1]] = value
        return cls(data, **options)

    def update_from_env(self, prefix='', *, separator='__', environ=None):
        self.merge_update(type(self).from_env(prefix, separator=separator, environ=environ))
