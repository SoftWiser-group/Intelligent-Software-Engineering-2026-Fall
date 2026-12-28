#!/usr/bin/env python
# -*- coding: UTF-8 -*-
"""Exceptions raised by Box."""


class BoxError(Exception):
    """Non standard dictionary exceptions"""


_UNSET = object()


class BoxKeyError(BoxError, KeyError, AttributeError):
    """Key does not exist.

    The missing key (when known) is available as the ``key`` attribute.
    """

    def __init__(self, *args, key=_UNSET):
        super().__init__(*args)
        if key is _UNSET:
            key = args[0] if args else None
        self.key = key

    def __str__(self):
        # KeyError.__str__ would repr() the message; show it as written.
        if len(self.args) == 1:
            return str(self.args[0])
        return super().__str__()


class BoxTypeError(BoxError, TypeError):
    """Cannot handle that instance's type"""


class BoxValueError(BoxError, ValueError):
    """Issue doing something with that value"""


class BoxConversionError(BoxValueError, BoxTypeError):
    """A value could not be converted by ``box_recast``.

    It is both a BoxValueError and a BoxTypeError, so callers can catch
    whichever of the two they consider natural for a failed conversion.
    """


class BoxWarning(UserWarning):
    """Here be dragons"""
