#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ConfigBox: a Box specialized for configuration management, with configparser
style typed getters (bool/int/float/list) and default value handling.
"""

from box.box import Box, NO_DEFAULT
from box.exceptions import BoxKeyError, BoxValueError, _exception_cause

_TRUE_VALUES = ("yes", "true", "t", "y", "on", "1")
_FALSE_VALUES = ("no", "false", "f", "n", "off", "0")


def _to_bool(value):
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in _TRUE_VALUES:
            return True
        if lowered in _FALSE_VALUES:
            return False
        raise BoxValueError(f"Cannot convert {value!r} to a boolean")
    return bool(value)


def _auto_number(value):
    try:
        return int(value)
    except (ValueError, TypeError):
        try:
            return float(value)
        except (ValueError, TypeError):
            return value


class ConfigBox(Box):
    """
    A Box tailored for configuration files: values stored as strings can be
    retrieved converted to bool, int, float or list, with optional defaults.

    Example::

        cns = ConfigBox(bb={"b1": "yes", "i0": "34", "l0": "4,5,6"})
        cns.bb.bool("b1")    # True
        cns.bb.int("i0")     # 34
        cns.bb.list("l0")    # [4, 5, 6]
        cns.bb.getint("nope", 5)  # 5
    """

    def _raw_get(self, item, default=NO_DEFAULT):
        """Look up a key without triggering default_box creation."""
        try:
            return dict.__getitem__(self, item)
        except KeyError as err:
            if self._box_config["camel_killer_box"] and isinstance(item, str):
                from box.box import _camel_killer

                try:
                    return dict.__getitem__(self, _camel_killer(item))
                except KeyError:
                    pass
            if default is not NO_DEFAULT:
                return default
            raise BoxKeyError(f"{item}: does not exist") from _exception_cause(err)

    def bool(self, item, default=NO_DEFAULT):
        """Return the value of *item* converted to a boolean."""
        return _to_bool(self._raw_get(item, default))

    def int(self, item, default=NO_DEFAULT):
        """Return the value of *item* converted to an integer."""
        value = self._raw_get(item, default)
        try:
            return int(value)
        except (ValueError, TypeError) as err:
            raise BoxValueError(f"Cannot convert {value!r} to an integer") from _exception_cause(err)

    def float(self, item, default=NO_DEFAULT):
        """Return the value of *item* converted to a float."""
        value = self._raw_get(item, default)
        try:
            return float(value)
        except (ValueError, TypeError) as err:
            raise BoxValueError(f"Cannot convert {value!r} to a float") from _exception_cause(err)

    def list(self, item, default=NO_DEFAULT, mod=None):
        """
        Return the value of *item* as a list.

        Strings are split on *mod* (default ``,``) and each element is auto
        converted to int/float when possible.
        """
        value = self._raw_get(item, default)
        if isinstance(value, str):
            value = [piece.strip() for piece in value.split(mod or ",")]
            value = [_auto_number(piece) for piece in value]
        try:
            return list(value)
        except TypeError as err:
            raise BoxValueError(f"Cannot convert {value!r} to a list") from _exception_cause(err)

    def getboolean(self, item, default=None):
        try:
            return self.bool(item)
        except BoxKeyError:
            return default

    def getint(self, item, default=None):
        try:
            return self.int(item)
        except BoxKeyError:
            return default

    def getfloat(self, item, default=None):
        try:
            return self.float(item)
        except BoxKeyError:
            return default

    def getlist(self, item, default=None, mod=None):
        try:
            return self.list(item, mod=mod)
        except BoxKeyError:
            return default