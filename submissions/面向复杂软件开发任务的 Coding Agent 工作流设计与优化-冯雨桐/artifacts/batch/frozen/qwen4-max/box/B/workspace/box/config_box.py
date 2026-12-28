"""ConfigBox: a Box specialized for configuration management."""

from box.box import Box
from box.exceptions import BoxError, BoxKeyError, _exception_cause

_TRUE_VALUES = ("yes", "true", "t", "y", "on", "1")
_FALSE_VALUES = ("no", "false", "f", "n", "off", "0")


def _convert_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in _TRUE_VALUES:
            return True
        if lowered in _FALSE_VALUES:
            return False
    raise BoxError(f"Cannot interpret {value!r} as a boolean")


def _convert_number(item):
    try:
        return int(item)
    except ValueError:
        return float(item)


class ConfigBox(Box):
    """Modified box to get string keys as an attr that can be cast to types."""

    def bool(self, item):
        """Get the value of item converted to a boolean."""
        return _convert_bool(self[item])

    def int(self, item):
        """Get the value of item converted to an integer."""
        try:
            return int(self[item])
        except (ValueError, TypeError) as err:
            raise BoxError(f"Cannot convert {self[item]!r} to int") from _exception_cause(err)

    def float(self, item):
        """Get the value of item converted to a float."""
        try:
            return float(self[item])
        except (ValueError, TypeError) as err:
            raise BoxError(f"Cannot convert {self[item]!r} to float") from _exception_cause(err)

    def list(self, item, modifier=","):
        """Get the value of item split into a list, auto converting numbers."""
        value = self[item]
        if isinstance(value, (list, tuple)):
            return list(value)
        return [_convert_number(part.strip()) for part in str(value).split(modifier)]

    def getboolean(self, item, default=None):
        try:
            return self.bool(item)
        except KeyError:
            return default

    def getint(self, item, default=None):
        try:
            return self.int(item)
        except KeyError:
            return default

    def getfloat(self, item, default=None):
        try:
            return self.float(item)
        except KeyError:
            return default

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default
