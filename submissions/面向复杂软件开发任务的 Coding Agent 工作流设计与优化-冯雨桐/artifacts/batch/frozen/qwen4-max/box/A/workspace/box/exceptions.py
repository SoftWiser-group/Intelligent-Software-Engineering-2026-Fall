#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Exception and warning classes for the Box toolkit.

Every error raised by Box derives from :class:`BoxError`, while still being
catchable as the natural builtin exception type (``KeyError``, ``TypeError``,
``ValueError`` ...), so existing ``except`` blocks keep working.
"""


class BoxError(Exception):
    """Non standard dictionary exceptions raised by Box."""


class BoxKeyError(BoxError, KeyError, AttributeError):
    """
    A key does not exist (or is not accessible as an attribute).

    Inherits from both ``KeyError`` and ``AttributeError`` so that both
    ``box['missing']`` and ``box.missing`` style code can catch it naturally.
    """

    @property
    def key(self):
        """The key that was requested, when available."""
        return self.args[0] if self.args else None

    def __str__(self):
        # KeyError's __str__ repr-quotes the message; keep it readable.
        if len(self.args) == 1:
            return str(self.args[0])
        return super(KeyError, self).__str__()


class BoxTypeError(BoxError, TypeError):
    """Box cannot handle the type of object provided."""


class BoxValueError(BoxTypeError, ValueError):
    """
    A value is invalid for the requested operation (e.g. a failed recast).

    It is also a :class:`BoxTypeError` because value/type conversion failures
    are reported interchangeably by the conversion machinery.
    """


class BoxWarning(UserWarning):
    """Warning for issues that do not (yet) warrant an exception."""


def _exception_cause(err):
    """Return a proper `raise ... from` cause (suppress chained Box errors)."""
    if isinstance(err, BoxError):
        return None
    return err